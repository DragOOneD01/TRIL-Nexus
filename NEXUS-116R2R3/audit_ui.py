"""NEXUS-116R2R3 local two-axis human-audit interface.

Separates semantic fidelity (EQUIVALENT / PARTIAL / AMBIGUOUS / INCORRECT)
from linguistic correctness (GRAMMATICAL / MALFORMED). Reads the 57 original
entries from NEXUS-116R2R1 read-only and persists a separate new audit CSV
under NEXUS-116R2R3/runs/. Automated evaluator scores are never sent to the
browser, no equivalence is hardcoded, and no label is filled automatically.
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
SOURCE_CSV = ROOT / 'NEXUS-116R2R1/runs/audit-v1/human-audit.csv'
OUTPUT_CSV = ROOT / 'NEXUS-116R2R3/runs/human-audit-v1.csv'
HTML_FILE = Path(__file__).resolve().parent / 'audit.html'
SOURCE_FIELDS = [
    'audit_id', 'group', 'gold_text', 'candidate_text',
    'strict_faithful', 'schema_faithful', 'frame_mismatch',
    'human_label', 'human_notes',
]
AUDIT_FIELDS = [
    'audit_id', 'group', 'gold_text', 'candidate_text',
    'semantic_label', 'grammar_label', 'human_notes',
]
SAFE_FIELDS = (
    'audit_id', 'gold_text', 'candidate_text',
    'semantic_label', 'grammar_label', 'human_notes',
)
SEMANTIC_LABELS = ('EQUIVALENT', 'PARTIAL', 'AMBIGUOUS', 'INCORRECT')
GRAMMAR_LABELS = ('GRAMMATICAL', 'MALFORMED')
EXPECTED_ROWS = 57
LOCK = threading.Lock()
STORE = None


def read_source_rows():
    if not SOURCE_CSV.is_file():
        raise FileNotFoundError(f'Original audit source not found: {SOURCE_CSV}')
    with SOURCE_CSV.open('r', encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        fieldnames = list(reader.fieldnames or [])
        rows = [dict(row) for row in reader]
    if fieldnames != SOURCE_FIELDS:
        raise ValueError(f'Unexpected source columns: {fieldnames}')
    if len(rows) != EXPECTED_ROWS:
        raise ValueError(f'Expected {EXPECTED_ROWS} source rows, found {len(rows)}')
    ids = [row.get('audit_id', '') for row in rows]
    if len(set(ids)) != EXPECTED_ROWS or any(not value for value in ids):
        raise ValueError('Source audit IDs are missing or duplicated')
    return rows


def initialise_output():
    if OUTPUT_CSV.is_file():
        return
    rows = read_source_rows()
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    temporary = OUTPUT_CSV.with_name(OUTPUT_CSV.name + '.tmp')
    with temporary.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=AUDIT_FIELDS, extrasaction='raise')
        writer.writeheader()
        for row in rows:
            writer.writerow({
                'audit_id': row.get('audit_id', ''),
                'group': row.get('group', ''),
                'gold_text': row.get('gold_text', ''),
                'candidate_text': row.get('candidate_text', ''),
                'semantic_label': '',
                'grammar_label': '',
                'human_notes': '',
            })
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, OUTPUT_CSV)


class AuditStore:
    """Thread-safe CSV store preserving all 57 rows and the new schema."""

    def __init__(self, path):
        self.path = Path(path).resolve()
        with LOCK:
            initialise_output()
            if self.path != OUTPUT_CSV.resolve():
                raise ValueError(
                    f'This release writes only to {OUTPUT_CSV}; got {self.path}')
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
        if fieldnames != AUDIT_FIELDS:
            raise ValueError(f'Unexpected audit columns: expected {AUDIT_FIELDS}, found {fieldnames}')
        if len(rows) != EXPECTED_ROWS:
            raise ValueError(f'Expected {EXPECTED_ROWS} audit rows, found {len(rows)}')
        ids = [row.get('audit_id', '') for row in rows]
        if len(set(ids)) != EXPECTED_ROWS or any(not value for value in ids):
            raise ValueError('Audit IDs are missing or duplicated')
        for row in rows:
            if set(row) != set(AUDIT_FIELDS):
                raise ValueError('Audit row has missing or extra columns')
            if row.get('semantic_label', '') not in ('', *SEMANTIC_LABELS):
                raise ValueError(f"Invalid semantic_label for {row.get('audit_id')}")
            if row.get('grammar_label', '') not in ('', *GRAMMAR_LABELS):
                raise ValueError(f"Invalid grammar_label for {row.get('audit_id')}")

    @staticmethod
    def _public(row):
        return {key: (row.get(key) if row.get(key) is not None else '')
                for key in SAFE_FIELDS}

    def list_items(self):
        with LOCK:
            fieldnames, rows = self._read()
            self._validate(fieldnames, rows)
            return [self._public(row) for row in rows]

    def update(self, audit_id, semantic_label, grammar_label, human_notes):
        if not isinstance(audit_id, str) or not audit_id:
            raise ValueError('audit_id is required')
        if semantic_label not in ('', *SEMANTIC_LABELS):
            raise ValueError('semantic_label must be empty or one of EQUIVALENT/PARTIAL/AMBIGUOUS/INCORRECT')
        if grammar_label not in ('', *GRAMMAR_LABELS):
            raise ValueError('grammar_label must be empty or one of GRAMMATICAL/MALFORMED')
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
            target['semantic_label'] = semantic_label
            target['grammar_label'] = grammar_label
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
                payload.get('semantic_label', ''),
                payload.get('grammar_label', ''),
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
    parser.add_argument('--port', type=int, default=8139,
                        help='Local HTTP port (default: 8139)')
    parser.add_argument('--no-open', action='store_true',
                        help='Do not open the browser automatically')
    args = parser.parse_args()
    if not HTML_FILE.is_file():
        raise FileNotFoundError(f'HTML interface not found: {HTML_FILE}')
    STORE = AuditStore(OUTPUT_CSV)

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
    print(f'Audit CSV: {STORE.path}')
    print(f'Source (read-only): {SOURCE_CSV}')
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
