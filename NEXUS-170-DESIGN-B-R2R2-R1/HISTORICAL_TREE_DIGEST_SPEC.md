# NEXUS-170-DESIGN-B-R2R2-R1 — Historical Tree Digest Specification

**Status:** `PROPOSED_RESOLUTION` / `REQUIRES_JOINT_APPROVAL`; DESIGN ONLY;
`joint_approval=PENDING`; `native_adapter_implementation=NOT_STARTED`;
`native_adapter_authorization=NOT_GRANTED`; `capability_promotion=NONE`.

This document freezes the exact deterministic preimage and identities for the
historical R1R1 tree digest and separates checkout-byte identity from pinned Git
source provenance. Reference implementation: `tests/historical_tree_digest.py`.
Public synthetic/historical vectors: `HISTORICAL_TREE_DIGEST_VECTORS.json`.
No historical file or repository-wide line-ending configuration was modified.

## 1. Historical algorithm identity and source revision

- **Algorithm ID:** `tril-tree-digest-checkout-v1` (historical aggregate).
- **Historical source package:** `NEXUS-170-DESIGN-B-R1R1`.
- **Historical source revision:** native baseline commit
  `5334647cba1ce42146328754347ecf628b49901b` (R1R1 is tracked at that commit;
  exact Git subtree object id `d3e2ca1d69de53f967d3498a53c1ddfe3910a4bf`).
- **Recorded historical digest:**
  `1daf5235afb2c76f02890db4a0afd66dfbfbdedeee834758197dde7363193e01`
  (96 included files). This value is preserved; it is **not** replaced by a
  newly invented algorithm. The Algorithm ID above names the existing R2/R2R1
  `_tree_digest` preimage that reproduces it exactly.
- **R2R1 published revision resolved by Git:**
  `30bd65984748d0dbd0ba7994a14a82b016361689`
  (`NEXUS-170-DESIGN-B-R2R1: M1 contract integrity and current learner baseline`,
  2027-01-01 20:21:17 +0200; commit tree
  `82e5d3d30e25750e882ae0a401c633b601b2ebb2`, package subtree
  `02fc36e4c54343d5feee548165f3c0939a48dee2`). The R2R1 checkout tree digest
  (164 non-runs files) is
  `7d4ec305795ba78ee5ab27006285f6dd8adddd6335ee4fec554ef7d2a0dc5c15`.

## 2. Exact preimage definition (`tril-tree-digest-checkout-v1`)

1. **Included artifact inventory:** every regular file under the package root
   (recursively) on the local filesystem **except** any path whose normalized
   relative POSIX path starts with `runs/` or contains `/runs/` (i.e., any file
   under a directory named `runs` at any depth). Directory entries are not
   included. **Exclusion rationale:** `runs/` holds generated validation output
   that differs per run and is not part of the candidate design package; the
   excluded count is reported (R1R1: 3 tracked run files excluded -> 96
   included). No other exclusions are implicit: hidden files, `legacy/`,
   fixtures, schemas, tests and generated non-runs files are included if
   present.
2. **Relative path representation:** relative to the package root; POSIX
   separators `/`; no leading `./` or `/`; no trailing `/`; path is UTF-8 text;
   **no Unicode normalization, case-folding or symlink resolution**.
3. **Path validation / duplicate / traversal rejection:** reject empty path,
   absolute path, drive-letter path (`C:`), backslash (`\`), empty path
   segments, `.` and `..` segments, NUL/CR/LF/control characters (04x00–0x1F,
   DEL 0x7F), invalid UTF-8/lone surrogates, and duplicate normalized relative
   paths. Paths are compared as exact byte sequences; duplicate paths fail.
4. **Deterministic path ordering:** ascending Unicode **casefold** order of
   the full relative POSIX path string, with **exact UTF-8 bytes of the original
   path** as deterministic tie-break when two paths compare equal under
   casefold. This is a deliberate explicit rule: the recorded historical R1R1
   digest `1daf5235…` (and R2/R2R1 digests) were computed by sorting
   `pathlib.Path` objects on Windows (`WindowsPath` compares case-insensitively),
   so e.g. `field_reconciliation_matrix.json` precedes
   `FIELD_RECONCILIATION_MATRIX.md`. Plain UTF-8 byte order would place
   uppercase names first and would **not** reproduce the historical digest;
   the spec freezes the casefold+tie-break rule to reproduce the historical
   identity deterministically on every host without locale dependence.
5. **File-byte source:** exact bytes stored in the regular file on the local
   checkout, read in binary mode; no text decoding, no newline conversion, no
   CRLF/LF normalization, no Unicode normalization, no Git clean/smudge filter
   applied by the algorithm. For a Git LFS-managed path, the local checkout is
   normally the materialized LFS content; the algorithm hashes those exact
   checkout bytes.
6. **Per-file hash:** SHA-256 over exact file bytes; output is **lowercase
   hexadecimal ASCII** (64 characters; not raw binary digest).
7. **Record framing:** for each included file in sorted order, one record:
   `UTF-8(relative_path) || 0x0A (LF) || ASCII(lowercase_hex_sha256_file) ||
   0x0A (LF)`. There is no length prefix and no separator other than the fixed
   LF delimiters; ambiguity is prevented because paths reject LF/CR/control
   bytes and the per-file hash is always fixed 64 ASCII hex characters.
8. **Final digest preimage:** concatenation of all ordered records with no
   additional header, footer, count, newline, BOM or separator. Exact byte
   representation is preserved in vectors as `ordered_records_utf8` and
   `preimage_hex`.
9. **Final digest algorithm:** `hex(SHA-256(final_preimage_bytes))`, lowercase
   64 hex. **Expected historical R1R1 digest:**
   `1daf5235afb2c76f02890db4a0afd66dfbfbdedeee834758197dde7363193e01`
   (96 files).
10. **Symlink handling:** reject any symlink encountered under the package root
    (fail closed; never follow symlinks or junctions); the historical tree has
    no symlinks.
11. **Git LFS handling:** the historical algorithm does **not** interpret LFS
    pointers; it hashes checkout bytes. If LFS content is unmaterialized, the
    checkout contains pointer bytes and the checkout digest will differ; that
    difference must be reported/classified, not silently accepted as historical
    equivalence. In this repository `.gitattributes` declares `*.json`,
    `*.jsonl`, `*.pt` as LFS (`filter=lfs diff=lfs merge=lfs -text`); R1R1 has
    76 LFS-managed JSON files, R2R1 has 136 LFS-managed JSON files.

## 3. Five distinct identities (must not be conflated)

| Identity | Definition | R1R1 observed value |
|---|---|---|
| 1. Git blob content bytes | Exact raw bytes of the Git blob at `<commit>:<path>` as returned by `git cat-file`/`git show` (for LFS-managed files this is the 129/130-byte LFS pointer object; for ordinary files it is the file content bytes) | 76 R1R1 paths are LFS pointer blobs; 20 non-LFS blobs equal checkout bytes |
| 2. Git object identity | Git object id (`git rev-parse <commit>:<path>`) = Git object framing hash, for this SHA-1 repository `SHA-1("blob " + decimal_byte_length + NUL + blob_content_bytes)` as 40 lowercase hex; not a SHA-256 and not checkout bytes for LFS files | Object-id aggregate `tril-git-object-id-v1` = `6e4907376831303954f2f52b8b4af7765521f0f1e887230ac300b86f7a938398` |
| 3. SHA-256 of exact Git blob content | `hex(SHA-256(blob_content_bytes))` per path; for LFS paths this hashes pointer bytes, not materialized JSON; source-provenance aggregate `tril-tree-digest-git-blob-v1` uses the same framing as §2 over blob content bytes | `8f214cd7b853c8f1e3cd26f7c138aaa52f084de5a5894ee56019c635b044aee8` |
| 4. SHA-256 of local checkout bytes | `hex(SHA-256(checkout_file_bytes))` per path, used by the historical aggregate §2; exact materialized checkout bytes including LFS-smudged JSON | Per-file values are the middle fields of §4 records |
| 5. Aggregate historical tree digest | `tril-tree-digest-checkout-v1` final SHA-256 over ordered records of identity 4; **the only value called the historical R1R1 tree digest** | `1daf5235afb2c76f02890db4a0afd66dfbfbdedeee834758197dde7363193e01` |

The separate source-provenance aggregates (`tril-tree-digest-git-blob-v1`,
`tril-git-object-id-v1`) are versioned provenance identities only; they are
**not** substitutes for the historical checkout tree digest. Git LFS pointer
files also contain their own `oid sha256:<hex>` field identifying materialized
LFS content; verification checks that it matches the checkout SHA-256 when
LFS is materialized.

## 4. Windows CRLF / checkout transformation handling

Required reporting/verification procedure:

1. Read the frozen source revision from Git and the local checkout bytes
   independently; compute both identity sets (Git blob content vs checkout
   bytes) and preserve both (never overwrite one with the other).
2. Classify each path difference:
   - **match:** checkout bytes == Git blob content bytes;
   - **LFS smudge difference:** Git blob content is a valid Git LFS pointer
     (`version https://git-lfs.github.com/spec/v1`, `oid sha256:<hex>`,
     `size <n>`) and checkout bytes match the declared LFS pointer oid/size
     (or are the normal LFS-materialized object); record as LFS checkout
     transformation, not CRLF/content change;
   - **CRLF checkout difference:** non-LFS Git blob and checkout differ only by
     LF↔CRLF bytes consistent with explicitly declared Git attributes
     (`text`, `eol`, `core.autocrlf`/checkout conversion) and the LF-normalized
     forms match; record both identities and the declared transformation;
   - **unexplained difference:** any other difference is a genuine integrity
     discrepancy (fail; never normalize arbitrary differences and never
     classify genuine content modification as harmless CRLF conversion).
3. Report local checkout-byte verification, pinned Git source verification,
   historical artifact verification and CRLF/LFS discrepancy classification
   separately. Do **not** modify historical files or repository-wide Git
   configuration to force equality.
4. **Local R2R2/R2R2-R1 environment findings (read-only inspection):** local
   `core.autocrlf=false`; R1R1 local checkout has 0 CRLF files; R1R1 has 76
   JSON LFS pointer-vs-materialized differences, 0 CRLF differences, 0
   unexplained differences; Git blob aggregate `8f214cd7…` and object-id
   aggregate `6e490737…` are recorded separately from historical checkout
   digest `1daf5235…`. René's externally reported Windows CRLF mismatch is
   treated as **externally reported, not locally reproduced**; his Tier 3
   validation is not claimed to have passed completely. The local mismatch
   classification is LFS smudge, while the CRLF classification path remains
   specified for environments where declared checkout conversion applies.
   **Ordering finding:** reproducing `1daf5235…` requires the casefold ordering
   in §2.4; UTF-8 byte order alone is a different (new) algorithm and is not
   presented as the historical identity.

## 5. Test vectors and reproduction status

`HISTORICAL_TREE_DIGEST_VECTORS.json` includes:

- small synthetic multi-file trees with exact paths, exact file bytes,
  ordered records, preimage hex and expected SHA-256 (`T01`, `T02`–`T06`);
  T01 uses casefold ordering (`bin/raw.bin`, `data/a.json`, `README.md`);
- file-order permutation control (`T02`);
- LF vs CRLF control (`T03`/`T04`);
- changed-content negative control (`T05`);
- exclusion-rule control including `runs/` and nested `/runs/` (`T06`);
- duplicate path (`T07`), path traversal (`T08`), absolute path (`T09`),
  backslash path (`T10`) and symlink (`T11`) rejection controls;
- actual historical R1R1 reproduction (`1daf5235…`, 96 files) and separate R2R1
  published checkout/Git identities (`7d4ec305…` / `c2ab3f0c…`).

**Historical digest reproduction / historical reproduction expected status:**
`PASS` when `tests/historical_tree_digest.py` reproduces `1daf5235…` from
R1R1 checkout bytes; **Git source provenance verification** expected `PASS`
when pinned
subtree/commit and Git blob aggregate match; **checkout-byte verification**
expected `PASS` when checkout digest and classification match. If Git or source
availability prevents verification, report `NOT_RUN`/`UNAVAILABLE` with exact
blocker; do not manufacture equivalence. R2R2-R1 authoring did not execute the
validator; owner-run validator records the actual statuses. The owner-run R2R2
validator reproduced the historical checkout digest (`PASS`) but its Git
provenance/checkout classification failed due to the preserved R2R2 LFS pointer
parser defect; R2R2-R1 fixes that parser without changing this algorithm.
