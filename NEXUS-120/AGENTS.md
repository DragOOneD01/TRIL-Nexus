# NEXUS-120

Bounded typed synthesis + procedure library learning on the native 015G formal
VM. Root TRIL-Nexus instructions apply; all earlier artifacts remain read-only.

- No frozen neural model and no neural training: this version learns only
  procedures in isolated native VM memory; historical source/checkpoints are
  untouched.
- Candidate programs are enumerated from a bounded typed grammar over the
  native VM primitives (`S`, supplied native `add` prelude, small constants and
  the input variable `a`).
- Candidate execution and acceptance use the native `nexus015g.VM`/`Selector`;
  no Python answer oracle and no external LLM are used in synthesis.
- Task oracle/holdout values stay in `tasks120.py`; solver functions receive
  visible examples only. Holdout is scored after a candidate is selected.
- Two matched arms: `no_library` (base grammar only) and `library` (reuses
  verified procedures learned on earlier tasks as library entries).
- New outputs go under fresh `NEXUS-120/runs` folders. Promotion remains `NONE`.
