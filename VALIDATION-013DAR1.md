# Validation: NEXUS-013D-A-R1

CPU, PyTorch 2.10.0, deterministic setup. All 70 tests matching `test_nexus013*.py` passed (14 new). Audit allocated 606,931 parameters. No CUDA or real WordNet execution in the build environment. Historical checkpoint paths were absent locally; no inference with the cognitive core and no assertion of historical competence retention.

Final synthetic run:

```
python nexus013dar1.py --device cpu --smoke --foundation-steps 256 --natural-steps 128 --run /tmp/tril013dar1-smoke3
```

Synthetic fixture only (four fresh artificial definitions/class in Exam; reduced pair counts). Progressive hierarchy promoted all four lessons, 224 updates. Independent synthetic exam: anchors 160/160, relations 270/270, composition 450/450, gloss 40/40, counterfactual 40/40. Direct hierarchy 37/40 gloss, 36/40 counterfactual. Progressive flat blocked on relations, 135/270 at selected checkpoint; its later exams are diagnostics, not trained competencies. PASS False because no real WordNet or historical exclusion validation in smoke. An earlier larger pilot timed out on CPU during the hierarchical relations stage; a prior pilot exposed weak coverage of anchor paraphrase connective vocabulary on Dev, remedied with two additional training templates. Final smoke uses smaller fixtures, not a reduced real exam. No evidence yet that the synthetic benefit transfers to natural definitions.
