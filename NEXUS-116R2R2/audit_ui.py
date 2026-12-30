"""NEXUS-116R2R2 local HTML human-audit interface.

Reads and updates only human_label/human_notes in the existing
NEXUS-116R2R1/runs/audit-v1/human-audit.csv. Automated evaluator scores are
never sent to the browser. All 57 rows, original columns and row order are
preserved; no label is filled automatically.
"""

import argparse
import csv
import json
import os
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CSV = ROOT / 'NEXUS-116R2R1/runs/audit-v1/human-audit.csv'
HTML_FILE = Path(__file__).resolve().parent / 'audit.html'
EXPECTED_FIELDS = [
    'audit_id', 'group', 'gold_text', 'candidate_text',
    'strict_faithful', 'schema_faithful', 'frame_mismatch',
    'human_label', 'human_notes',
]
SAFE_FIELDS = ('audit_id', 'gold_text', 'candidate_text', 'human_label', 'human_notes')
EXPECTED_ROWS = 57
LOCK = threading.Lock()
STORE = None


class AuditStore:
    """Thread-safe, fail-closed CSV store for the human audit."""

    def __init__(self, path):
        self.path = Path(path).resolve()
        if not self.path.is_file():
            raise FileNotFoundError(f'CSV audit file not found: {self.path}')
        fieldnames, rows = self._read()
        self._validate(fieldnames, rows)

    def _read(self):
        with self.path.open('r', encoding='utf-8-sig', newline='') as stream:
            reader = csv.DictReader(stream)
            fieldnames = list(reader.fieldnames or [])
            rows = [dict(row) for row in reader]
        return fieldnames, rows

    @staticmethod
    def _validate(fieldnames, rows):
        if fieldnames != EXPECTED_FIELDS:
            raise ValueError(
                f'Unexpected CSV columns: expected {EXPECTED_FIELDS}, found {fieldnames}')
        if len(rows) != EXPECTED_ROWS:
            raise ValueError(
                f'Unexpected audit row count: expected {EXPECTED_ROWS}, found {len(rows)}')
        ids = [row.get('audit_id', '') for row in rows]
        if len(set(ids)) != EXPECTED_ROWS or any(not item for item in ids):
            raise ValueError('Audit IDs are missing or duplicated')
        for row in rows:
            if set(row) != set(EXPECTED_FIELDS):
                raise ValueError('CSV row has missing or extra columns')

    @staticmethod
    def _public(row):
        return {key: (row.get(key) if row.get(key) is not None else '')
                for key in SAFE_FIELDS}

    def list_items(self):
        with LOCK:
            fieldnames, rows = self._read()
            self._validate(fieldnames, rows)
            return [self._public(row) for row in rows]

    def update(self, audit_id, human_label, human_notes):
        if not isinstance(audit_id, str) or not audit_id:
            raise ValueError('audit_id is required')
        if human_label not in ('', 'ACCEPT', 'REJECT'):
            raise ValueError('human_label must be ACCEPT, REJECT or empty')
        if not isinstance(human_notes, str):
            raise ValueError('human_notes must be a string')
        if len(human_notes) > 4000:
            raise ValueError('human_notes is too long')
        with LOCK:
            fieldnames, rows = self._read()
            self._validate(fieldnames, rows)
            target = next((row for row in rows if row.get('audit_id') == audit_id), None)
            if target is None:
                raise ValueError(f'Unknown audit_id: {audit_id}')
            target['human_label'] = human_label
            target['human_notes'] = human_notes
            temporary = self.path.with_name(self.path.name + '.tmp')
            with temporary.open('w', encoding='utf-8-sig', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=fieldnames, extrasaction='raise')
                writer.writeheader()
                writer.writerows(rows)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
            return self._public(target)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def _send_bytes(self, body, content_type, status=200):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        self._send_bytes(body, 'application/json; charset=utf-8', status)

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ('/', '/index.html'):
            try:
                self._send_bytes(HTML_FILE.read_bytes(), 'text/html; charset=utf-8')
            except OSError as exc:
                self._send_json({'error': f'Cannot read HTML: {exc}'}, 500)
            return
        if path == '/api/items':
            try:
                items = STORE.list_items()
                self._send_json({'items': items, 'total': len(items)})
            except Exception as exc:
                self._send_json({'error': str(exc)}, 500)
            return
        self._send_json({'error': 'Not found'}, 404)

    def do_POST(self):
        if urlparse(self.path).path != '/api/item':
            self._send_json({'error': 'Not found'}, 404)
            return
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if length < 0 or length > 100000:
                raise ValueError('Invalid request body size')
            payload = json.loads(self.rfile.read(length).decode('utf-8'))
            if not isinstance(payload, dict):
                raise ValueError('JSON object required')
            item = STORE.update(
                payload.get('audit_id'),
                payload.get('human_label', ''),
                payload.get('human_notes', ''),
            )
            self._send_json({'item': item})
        except ValueError as exc:
            self._send_json({'error': str(exc)}, 400)
        except Exception as exc:
            self._send_json({'error': str(exc)}, 500)


def main():
    global STORE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--csv', type=Path, default=DEFAULT_CSV,
                        help='Path to human-audit.csv (default: NEXUS-116R2R1 audit-v1)')
    parser.add_argument('--port', type=int, default=8138,
                        help='Local HTTP port (default: 8138)')
    parser.add_argument('--no-open', action='store_true',
                        help='Do not open the browser automatically')
    args = parser.parse_args()

    if not HTML_FILE.is_file():
        raise FileNotFoundError(f'HTML interface not found: {HTML_FILE}')
    STORE = AuditStore(args.csv)

    server = None
    for port in range(args.port, args.port + 20):
        try:
            server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
            break
        except OSError:
            continue
    if server is None:
        raise RuntimeError(f'No free local port in range {args.port}-{args.port + 19}')

    url = f'http://127.0.0.1:{server.server_port}/'
    print(f'Audit UI: {url}')
    print(f'CSV: {STORE.path}')
    print('Ctrl+C pentru oprire.', flush=True)
    if not args.no_open:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nOprit.')
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
