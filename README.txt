NEXUS-027R3 — Contextual Semantic Assimilation
Extract nexus027r3.py into existing TRIL-Nexus beside unchanged nexus027.py
and nexus027r2.py. Uses the exact validated post-math IR3 checkpoints and
actual R2 partial run (language + concepts + epistemic journals).
No new learned weights, external LLM, operation-name dispatch table, training,
or change to R2 acquisition or native procedure memory.

PowerShell:
  & .\.venv-neural\Scripts\python.exe .\nexus027r3.py --device cuda --interactive

Default R2 source: runs\NEXUS-027R2-EPISTEMIC-LINGUISTIC\1797452036358849300
or runs\NEXUS-027R2-EPISTEMIC-LINGUISTIC_report_1797452036358849300.zip.
If archived elsewhere:
  --r2-parent "path to exact report zip or run directory"
Verifies R2 code/summary identity, all three journal hashes and the saved API
payload hashes. No old files overwritten. R2's validated 027 parent is also
required at its usual location; --parent accepts the same exact files elsewhere.

Default run reinterprets captured R2 source documents, with zero internet
requests for the math regression. To attempt fresh evidence for unresolved
math terms add --refresh-unresolved. Interactive acquisition is online unless
--offline is set. --network-budget 42, --term-budget 9, --docs-per-provider 1;
--no-formal disables the original formal catalogue branch.
No benchmark answer label enters the learner.

Context tests:
  A train is red, another train is blue, what is a train?
  An engine runs on diesel and another one on gas. What is an engine?
  Can an engine be a combustion engine?
  An engine cannot be a combustion engine?
  Can it be a combustion engine?
  square
  square(7)
  graph {"edges":[["A","B"],["B","C"]],"start":"A","goal":"C"}
  quit
Original native and graph commands remain independent of text interpretation.
Unknown grammar is not evidence against a native answer.

Assimilation:
 - Decompose sourced dictionary definitions into explicitly scoped alternative
   clauses. Original 027 verified wording memory and R2 grounding test the
   resulting hypotheses; original HLR/VM and 015E check numeric consequences
   when such evidence exists. No numerical teacher used for acquisition.
 - Academy ranks possible senses in conversational context, never treated as
   truth. Source-attested subtype hypotheses are generated from context
   complements by bounded compositional queries through unmodified R2.
 - Narrow nominal definition grammar proposes class relations with provenance.
   Original HLR graph engine verifies the attributed directed path (including
   expected distance); missing paths are UNKNOWN, not global negation.
 - A contextual sense hypothesis is separated from source-supported possible
   overlap/classification and from universal claims. Modal question polarity
   is not stored as a world fact. A constrained follow-up may refer to last
   concept. Related source titles are reported as hypotheses, not exact aliases.
 - Original JR2 Dialogue/010 journal keeps local context, not world truth.
   Persist separate language, attributed concepts, epistemic and dialogue
   journals. Resume an eligible R3 run using:
     --resume "runs\NEXUS-027R3-CONTEXTUAL-SEMANTIC\<run_id>"
   This verifies its journal hashes and unchanged R2 baseline; no auto-promotion.

Validation and limitations:
 - Structural authoring controls used original actual post-math formal memory
   and VM with structurally supplied branch masks, mock Academy and graph
   runner; they are not learned-model performance tests. All controls passed.
 - Replayed real R2 source bytes: 2/6 end-to-end (square newly attested,
   double retained; R2 1/6). This is development regression, not live learning
   or a fresh held-out exam. No live internet request was made in that replay.
 - Context from actual engine prompt is recovered, but the cached R2 sources
   alone do not establish its subtype. Interactive compound-source discovery
   plus actual trained HLR must be tested on user's system.
 - Scope remains bounded English grammar and attributed nominal class paths.
   General semantic entailment, free translation and factual verification are
   NOT demonstrated. Academy estimates and lexical overlaps are hypotheses.
 - Actual checkpoint evaluation, retention and source availability must pass
   on user GPU. Do not equate fixture PASS with overall success.
 - BOUNDED_ASSIMILATION_PASS requires all six end-to-end and integrity gates;
   PARTIAL_ASSIMILATION means gain over R2 with remaining unresolved cases.
   It does not certify general concept comprehension.
Output: runs\NEXUS-027R3-CONTEXTUAL-SEMANTIC_report_*.zip after quit.
