"""NEXUS-147B-2R1 allowlisted public internet evidence gateway.

R1 fix for NEXUS-147B-2 `t1_provider_coverage` failure: HTTP 429 rate limits
from Wikimedia hosts after burst requests caused valid providers per term to
drop below 2 for some terms (bridge/owl/desk). R1 keeps the same security
boundary but adds bounded per-host pacing and retry on HTTP 429/503 honoring
Retry-After (bounded attempts/wait). No metric was changed.
"""

from datetime import datetime, timezone
import hashlib
import http.client
import ipaddress
import json
from pathlib import Path
import re
import socket
import ssl
import time
import urllib.parse


MAX_BYTES = 2 * 1024 * 1024
TERM_RE = re.compile(r'^[a-z0-9][a-z0-9 _-]{0,39}$')
HOST_INTERVAL = {
    'en.wikipedia.org': 1.2,
    'en.wiktionary.org': 1.2,
    'www.wikidata.org': 1.2,
    'api.datamuse.com': 0.25,
}
HOST_LAST = {}


class RateLimitError(Exception):
    def __init__(self, status, retry_after=None):
        super().__init__(f'HTTP {status}; redirects not followed')
        self.status = status
        self.retry_after = retry_after


class PinnedHTTPS(http.client.HTTPSConnection):
    def __init__(self, host, timeout=8, context=None):
        super().__init__(host, 443, timeout=timeout, context=context)
        self.host = host

    def connect(self):
        deadline = time.monotonic() + self.timeout
        infos = socket.getaddrinfo(self.host, 443, type=socket.SOCK_STREAM)
        if not infos or any(
                not ipaddress.ip_address(info[4][0]).is_global
                for info in infos):
            raise ValueError('nonpublic DNS address')
        last = None
        for family, typ, proto, _, addr in infos:
            sock = socket.socket(family, typ, proto)
            try:
                sock.settimeout(max(0.1, deadline - time.monotonic()))
                sock.connect(addr)
                self.sock = self._context.wrap_socket(
                    sock, server_hostname=self.host)
                return
            except OSError as exc:
                last = exc
                sock.close()
            if time.monotonic() >= deadline:
                break
        raise OSError('public TLS connection failed') from last


def _clean_term(term):
    value = str(term).strip().casefold()
    if not TERM_RE.fullmatch(value):
        raise ValueError(f'invalid query term: {term!r}')
    return value


def provider_paths(term):
    term = _clean_term(term)
    quoted = urllib.parse.quote(term, safe='')
    return {
        'wikipedia': ('en.wikipedia.org',
                      '/api/rest_v1/page/summary/' + quoted),
        'wiktionary': ('en.wiktionary.org',
                       '/api/rest_v1/page/definition/' + quoted),
        'wikidata': ('www.wikidata.org',
                     '/w/api.php?action=wbsearchentities&format=json'
                     '&language=en&limit=5&search=' + quoted),
        'datamuse': ('api.datamuse.com',
                     '/words?max=5&rel_syn=' + quoted),
    }


def _extract(provider, term, payload):
    label, description = '', ''
    if provider == 'wikipedia' and isinstance(payload, dict):
        label = str(payload.get('title') or '')
        description = str(payload.get('extract') or
                          payload.get('description') or '')
    elif provider == 'wiktionary' and isinstance(payload, dict):
        texts = []
        for _lang, entries in payload.items():
            if not isinstance(entries, list):
                continue
            for entry in entries:
                if not isinstance(entry, dict):
                    continue
                for item in entry.get('definitions') or []:
                    if isinstance(item, dict) and item.get('definition'):
                        texts.append(str(item['definition']))
        label = term
        description = ' '.join(texts[:2])
    elif provider == 'wikidata' and isinstance(payload, dict):
        hits = payload.get('search') or []
        if hits and isinstance(hits[0], dict):
            label = str(hits[0].get('label') or term)
            description = str(hits[0].get('description') or '')
    elif provider == 'datamuse' and isinstance(payload, list):
        words = [str(item.get('word')) for item in payload
                 if isinstance(item, dict) and item.get('word')]
        label = term
        description = ' '.join(words[:5])
    return label[:200], description[:1200]


def _pace(host):
    interval = HOST_INTERVAL.get(host, 1.0)
    last = HOST_LAST.get(host)
    if last is not None:
        wait = interval - (time.monotonic() - last)
        if wait > 0:
            time.sleep(wait)
    HOST_LAST[host] = time.monotonic()


def _recv(c, path, start, deadline):
    headers = {
        'User-Agent': 'TRIL-Nexus/0.147B2R1 (bounded public evidence research)',
        'Accept': 'application/json',
        'Accept-Encoding': 'identity',
        'Connection': 'close',
    }
    c.request('GET', path, headers=headers)
    with c.getresponse() as response:
        if response.status in (429, 503):
            raise RateLimitError(
                response.status, response.getheader('Retry-After'))
        if response.status != 200:
            raise ValueError(
                f'HTTP {response.status}; redirects not followed')
        if response.getheader('Content-Encoding', 'identity').lower() != 'identity':
            raise ValueError('unexpected compression')
        ctype = (response.getheader('Content-Type', '')
                 .split(';')[0].strip().lower())
        if ctype not in ('application/json', 'application/problem+json',
                         'application/vnd.api+json', 'text/javascript'):
            raise ValueError('unexpected content type ' + ctype)
        length = response.getheader('Content-Length')
        if length is not None and not 0 <= int(length) <= MAX_BYTES:
            raise ValueError('body too large')
        chunks = []
        total = 0
        while True:
            if time.monotonic() - start > deadline:
                raise TimeoutError('download deadline')
            chunk = response.read1(65536)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_BYTES:
                raise ValueError('body too large')
            chunks.append(chunk)
        data = b''.join(chunks)
        if length is not None and len(data) != int(length):
            raise ValueError('truncated body')
        return data, ctype, response.getheader('ETag')


def fetch_provider(provider, term, max_attempts=5):
    paths = provider_paths(term)
    host, path = paths[provider]
    url = f'https://{host}{path}'
    started = time.monotonic()
    record = dict(
        provider=provider, term=_clean_term(term), url=url,
        fetched_at=datetime.now(timezone.utc).isoformat(),
        mode='live_https', ok=False, status_code=None, sha256=None,
        bytes=None, content_type=None, etag=None, label='',
        description='', error=None, seconds=None, attempts=0)
    last_error = None
    for attempt in range(1, max_attempts + 1):
        record['attempts'] = attempt
        _pace(host)
        conn = None
        try:
            conn = PinnedHTTPS(host, timeout=8,
                               context=ssl.create_default_context())
            data, ctype, etag = _recv(conn, path, started, 20.0)
            digest = hashlib.sha256(data).hexdigest()
            payload = json.loads(data.decode('utf-8'))
            label, description = _extract(provider, _clean_term(term), payload)
            record.update(
                ok=bool(label or description), status_code=200,
                sha256=digest, bytes=len(data), content_type=ctype,
                etag=etag, label=label, description=description,
                error=None)
            return record, data
        except RateLimitError as exc:
            last_error = exc
            record['status_code'] = exc.status
            if attempt >= max_attempts:
                break
            wait = 2.0 ** attempt
            if exc.retry_after:
                try:
                    wait = max(wait, float(exc.retry_after))
                except ValueError:
                    pass
            time.sleep(min(wait, 10.0))
        except Exception as exc:
            last_error = exc
            break
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
    record['error'] = f'{type(last_error).__name__}: {last_error}'
    record['seconds'] = round(time.monotonic() - started, 3)
    return record, None


def acquire_terms(terms, cache_dir, live=False, snapshot_dir=None):
    if live and snapshot_dir:
        raise ValueError('choose live or snapshot, not both')
    if not live and snapshot_dir is None:
        raise ValueError('live network or snapshot_dir is required')
    cache = Path(cache_dir)
    snapshot = Path(snapshot_dir).resolve() if snapshot_dir else None
    if live:
        cache.mkdir(parents=True, exist_ok=False)
    records = {}
    manifest_rows = []
    for term in terms:
        clean = _clean_term(term)
        records[clean] = {}
        for provider in ('wikipedia', 'wiktionary', 'wikidata', 'datamuse'):
            if live:
                row, data = fetch_provider(provider, clean)
                target = cache / provider
                target.mkdir(parents=True, exist_ok=True)
                if data is not None:
                    raw_path = target / (clean + '.json')
                    with raw_path.open('xb') as stream:
                        stream.write(data)
                    row['raw_file'] = raw_path.relative_to(cache).as_posix()
                manifest_rows.append(row)
            else:
                raw_path = snapshot / provider / (clean + '.json')
                row = dict(
                    provider=provider, term=clean,
                    url=f"https://{provider_paths(clean)[provider][0]}"
                        f"{provider_paths(clean)[provider][1]}",
                    fetched_at=None, mode='local_snapshot_unverified_origin',
                    ok=False, status_code=None, sha256=None, bytes=None,
                    content_type=None, etag=None, label='', description='',
                    error=None, seconds=None, attempts=0)
                if not raw_path.is_file():
                    row['error'] = 'snapshot_missing'
                else:
                    try:
                        data = raw_path.read_bytes()
                        digest = hashlib.sha256(data).hexdigest()
                        payload = json.loads(data.decode('utf-8'))
                        label, description = _extract(provider, clean, payload)
                        row.update(
                            ok=bool(label or description), status_code=200,
                            sha256=digest, bytes=len(data),
                            content_type='application/json', label=label,
                            description=description)
                    except Exception as exc:
                        row['error'] = f'{type(exc).__name__}: {exc}'
                manifest_rows.append(row)
            records[clean][provider] = row
    if live:
        with (cache / 'manifest.jsonl').open('x', encoding='utf-8') as stream:
            for row in manifest_rows:
                stream.write(json.dumps(row, ensure_ascii=True,
                                        sort_keys=True) + '\n')
    return dict(
        mode='live_https' if live else 'local_snapshot_unverified_origin',
        cache_dir=str(cache if live else snapshot),
        records=records,
        manifest=manifest_rows,
        requests=sum(int(row.get('attempts', 0)) for row in manifest_rows),
    )
