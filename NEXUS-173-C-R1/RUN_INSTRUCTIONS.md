# NEXUS-173-C-R1 — Run Instructions (Owner-Only)

The author did not execute any command. This revision only fixes the test
assertion for `remove_record_isolated`; it imports the preserved NEXUS-173-C
implementation and base test suite from `D:\TRIL-Storage\Staging\NEXUS-173-C`
(or `NEXUS_173C_ROOT` if set). All original implementation/CLI commands in
`D:\TRIL-Storage\Staging\NEXUS-173-C\RUN_INSTRUCTIONS.md` remain valid and
unchanged.

## Rerun development tests

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-C-R1\test_dev_r1.py'
```

Expected audit status after owner run: report actual results; author does not
claim PASS before the owner's rerun. Runtime validation after reported failure:
`OWNER_REPORTED_ONE_TEST_FAILURE_FIX_PENDING_RERUN`; experimental PASS:
`NOT_CLAIMED`; cognitive capability promotion: `NONE`.
