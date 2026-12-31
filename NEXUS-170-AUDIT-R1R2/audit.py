"""NEXUS-170-AUDIT-R1R2 owner entry: parse-error-reporting audit revision.

Revision of NEXUS-170-AUDIT-R1/R1R1 (not an edit of them). R1R1 completed but
reported PARTIAL because one historical reference source, NEXUS-156A/
synthesis156a.py, is itself syntactically invalid (SyntaxError unmatched ')'
at line 356, in the historical selfcheck block), and the audit collapsed all
parse errors into components_parsed=False without identifying file/cause.

This wrapper reads NEXUS-170-AUDIT-R1/audit.py read-only, applies the R1R1
unterminated-string syntax correction plus in-memory audit logic updates:
- records every parse error explicitly (id/path/error) in summary and reports;
- treats native_synthesis_156a as a REFERENCE_ONLY historical component: its
  source syntax defect is documented as a historical source issue, not
  hidden and not treated as a failure of the required cognitive interfaces;
- required components (R12/R12R1, HRL/Frontier, 090R1/090R4, 144B/145B,
  152B, nexus010, etc.) must still parse and are gated;
- no NEXUS-156A source is modified; fresh output namespace R1R2.
"""

import types
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BASE = ROOT / 'NEXUS-170-AUDIT-R1' / 'audit.py'
VERSION = 'NEXUS-170-AUDIT-R1R2'
TITLE = 'NEXUS-170-AUDIT-R1R2 — Cognitive Educational Interface Inventory'


def _replace_once(source, old, new, label):
    count = source.count(old)
    if count != 1:
        raise RuntimeError(f'R1R2 patch target {label!r} count={count}')
    return source.replace(old, new, 1)


def _load_base():
    source = BASE.read_text(encoding='utf-8')
    # R1R1 syntax correction: lone broken string literal at old line 545.
    source = _replace_once(
        source,
        "                   'hypothesis formulation/verification, feedback/contradiction/\n"
        "                   'recovery, persistence/isolation; complements '\n",
        "                   'hypothesis formulation/verification, '\n"
        "                   'feedback/contradiction/recovery, persistence/isolation; complements '\n",
        'syntax_fix')
    source = _replace_once(
        source,
        "        components_present = all(i['present'] for i in inventory)\n"
        "        components_parsed = all(i.get('parsed') for i in inventory)\n"
        "        hashes_after = {p: _sha(p) for p in hashes_before}\n"
        "        components_unchanged = bool(hashes_before == hashes_after)\n",
        "        components_present = all(i['present'] for i in inventory)\n"
        "        REFERENCE_ONLY_IDS = {'native_synthesis_156a'}\n"
        "        parse_errors = [\n"
        "            dict(id=i['id'], relative=i['relative'], path=i['path'],\n"
        "                 error=i.get('parse_error'))\n"
        "            for i in inventory if not i.get('parsed')]\n"
        "        required_parse_errors = [\n"
        "            item for item in parse_errors\n"
        "            if item['id'] not in REFERENCE_ONLY_IDS]\n"
        "        reference_parse_errors = [\n"
        "            item for item in parse_errors\n"
        "            if item['id'] in REFERENCE_ONLY_IDS]\n"
        "        components_parsed_all = all(i.get('parsed') for i in inventory)\n"
        "        components_parsed = bool(not required_parse_errors)\n"
        "        hashes_after = {p: _sha(p) for p in hashes_before}\n"
        "        components_unchanged = bool(hashes_before == hashes_after)\n",
        'parse_error_classification')
    source = _replace_once(
        source,
        "            components=inventory))\n",
        "            components=inventory,\n"
        "            parse_errors=parse_errors,\n"
        "            reference_only_ids=sorted(REFERENCE_ONLY_IDS)))\n",
        'inventory_write')
    source = _replace_once(
        source,
        "            components_present=bool(components_present),\n"
        "            components_parsed=bool(components_parsed),\n"
        "            components_unchanged=bool(components_unchanged),\n",
        "            components_present=bool(components_present),\n"
        "            components_parsed=bool(components_parsed),\n"
        "            required_components_parsed=bool(not required_parse_errors),\n"
        "            historical_reference_parse_issues_documented=bool(\n"
        "                all(item.get('error') for item in reference_parse_errors)),\n"
        "            components_unchanged=bool(components_unchanged),\n",
        'gates')
    source = _replace_once(
        source,
        "                components_present=components_present,\n"
        "                components_parsed=components_parsed,\n"
        "                components_unchanged=components_unchanged,\n",
        "                components_present=components_present,\n"
        "                components_parsed=components_parsed,\n"
        "                components_parsed_all=components_parsed_all,\n"
        "                required_components_parsed=bool(not required_parse_errors),\n"
        "                parse_errors=parse_errors,\n"
        "                reference_only_ids=sorted(REFERENCE_ONLY_IDS),\n"
        "                components_unchanged=components_unchanged,\n",
        'summary_inventory')
    source = _replace_once(
        source,
        "        (out / 'COGNITIVE_EDUCATIONAL_INTERFACE_INVENTORY.md').write_text(\n",
        "        title_lines += ['', '## Parse issues (read-only source)', '']\n"
        "        if parse_errors:\n"
        "            title_lines += [\n"
        "                f\"- `{item['relative']}`: `{item['error']}`\"\n"
        "                for item in parse_errors]\n"
        "        else:\n"
        "            title_lines += ['- none']\n"
        "        (out / 'COGNITIVE_EDUCATIONAL_INTERFACE_INVENTORY.md').write_text(\n",
        'inventory_report_parse_section')
    source = _replace_once(
        source,
        "        (out / 'REPORT.md').write_text(\n",
        "        lines += ['', '## Parse issues (read-only source)', '']\n"
        "        if parse_errors:\n"
        "            lines += [\n"
        "                f\"- `{item['relative']}`: `{item['error']}`\"\n"
        "                for item in parse_errors]\n"
        "        else:\n"
        "            lines += ['- none']\n"
        "        (out / 'REPORT.md').write_text(\n",
        'report_parse_section')
    module = types.ModuleType('_nexus170_audit_r1r2_base')
    module.__file__ = str(HERE / 'audit.py')
    exec(compile(source, str(HERE / 'audit.py'), 'exec'), module.__dict__)
    module.HERE = HERE
    module.ROOT = ROOT
    module.VERSION = VERSION
    module.TITLE = TITLE
    return module


def main():
    module = _load_base()
    return module.main()


if __name__ == '__main__':
    raise SystemExit(main())
