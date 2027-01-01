"""Explicit mechanical migration of historical NEXUS-170-DESIGN-B-R1R1 fixtures.

Test/reference helper only; not a production compatibility adapter. The
original 26 valid + 37 negative R1R1 fixtures are retained unchanged under
`legacy/r1r1/fixtures/` and are separately validated against the frozen R1R1
schemas under `legacy/r1r1/schemas/`. This helper creates *migrated
counterparts* for the R2 0.4-proposed-joint-m1 / m1-candidate-r2 wire:

- envelope version/schema_version updated;
- required `m1_profile: "m1-candidate-r2"` added to request/response envelopes;
- reset response payload receives the required synthetic capability
  declaration (declaring M1 scope; not a native execution claim);
- state hash algorithm name updated from R1R1 legacy
  `sha256-canonical-json-proposed` to `tril-cj1-sha256-v1`;
- all other fields and every original defect are preserved verbatim.

Payload-only fixtures have no envelope and are unchanged by this helper.
This is an explicit, loss-aware mechanical profile migration: no semantic
translation or adapter behavior is implied.
"""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path

R2_VERSION = '0.4-proposed-joint-m1'
R2_SCHEMA_VERSION = 'tril-educational-interface/0.4-proposed-joint-m1'
R2_PROFILE = 'm1-candidate-r2'
LEGACY_ALGORITHM = 'sha256-canonical-json-proposed'
R2_ALGORITHM = 'tril-cj1-sha256-v1'

CAPABILITY_DECLARATION = {
    'profile': R2_PROFILE,
    'operations': {
        'reset': 'supported',
        'teach': 'supported',
        'observe': 'supported',
        'feedback': 'partial',
        'query': 'partial',
        'save': 'supported',
        'reload': 'supported',
        'inspect': 'supported',
    },
    'raw_language_exam': 'unsupported',
    'autonomous_reconsideration': 'unsupported',
}


def _replace_algorithm(value):
    if isinstance(value, dict):
        return {key: _replace_algorithm(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_replace_algorithm(item) for item in value]
    if value == LEGACY_ALGORITHM:
        return R2_ALGORITHM
    return value


def migrate_r1r1_message(data):
    """Return a deep-copied R2 wire counterpart of an R1R1 fixture object."""
    if not isinstance(data, dict):
        return copy.deepcopy(data)
    migrated = _replace_algorithm(copy.deepcopy(data))
    if 'protocol' not in migrated or 'op' not in migrated:
        return migrated  # empty/unknown-shape negative fixtures stay invalid
    migrated['version'] = R2_VERSION
    migrated['schema_version'] = R2_SCHEMA_VERSION
    migrated['m1_profile'] = R2_PROFILE
    if migrated.get('op') == 'reset' and 'response_id' in migrated:
        payload = migrated.get('payload')
        if isinstance(payload, dict):
            payload.setdefault('capability_declaration',
                               copy.deepcopy(CAPABILITY_DECLARATION))
    return migrated


def materialize(source_root, out_root):
    """Write migrated counterparts for valid/ and negative/ message fixtures."""
    source_root = Path(source_root)
    out_root = Path(out_root)
    written = []
    for folder in ('valid', 'negative'):
        src_dir = source_root / folder
        dst_dir = out_root / folder
        dst_dir.mkdir(parents=True, exist_ok=True)
        if not src_dir.is_dir():
            continue
        for path in sorted(src_dir.glob('*.json')):
            data = json.loads(path.read_text(encoding='utf-8'))
            migrated = migrate_r1r1_message(data)
            destination = dst_dir / path.name
            with destination.open('x', encoding='utf-8', newline='\n') as stream:
                json.dump(migrated, stream, indent=2, ensure_ascii=False,
                          allow_nan=False)
                stream.write('\n')
            written.append({'folder': folder, 'name': path.name,
                            'source': str(path), 'output': str(destination)})
    return written


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f'output directory already exists: {args.out}')
    written = materialize(args.source, args.out)
    print(json.dumps({'written': len(written), 'out': str(args.out)},
                     ensure_ascii=True))


if __name__ == '__main__':
    main()
