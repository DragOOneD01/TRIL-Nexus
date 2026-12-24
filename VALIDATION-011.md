# Technical validation — 011

Environment: CPU PyTorch 2.10.0, no CUDA or trained 007/008/R7/006 checkpoints. Existing files are retained unchanged. No independent reproduction of trained cognitive performance.

- 010 report manifest verified by `history()` against 010 source hashes and prior checkpoint pins. Reconstructed historical exclusions: 25,602.
- `python -m unittest discover -s tests -p test_nexus011.py -v`: 8/8 PASS (compile exact across regimes, holdout combinations, bag order invariance, lexical guards, reject/duplicates, factorized syntax invariance, no gold labels at inference, unsupported guards).
- `python -m unittest discover -s tests -p 'test_nexus0[01][089].py' -v`: 24/24 PASS, 3.981 seconds (008–010). Full historical regression not run.
- `python nexus011.py --device cpu --audit-only`: PASS, width 1024, random weights (model loading and language interface, not trained reasoning).
- Pilot seed 141201, 512 updates on CPU: bag 649/1040, ordered 920/1040, first factorized variant 960/1040, final factorized parser 1040/1040 on Dev. This Dev informed architecture; not independent evidence. Final evaluation seed changed to 141301. Final factorization separates predicate identity from frame and order; explicit POS lexicon is required.
- Technical smoke `--device cpu --small --steps 4 --groups 1` completed both replicas and completed-run resume; manifest and hashes verified. Small random cognitive core did not pass the cognitive gate.
- Separate educated smoke `--device cpu --small --seed 141401 --steps 128 --groups 1`: factorized 1040/1040 Dev; clause predictions 2208/2208 in each replica (including unsupported probes). All 32 inputs per regime per replica decoded exactly for factorized (192 distinct regime/presentation pairs; not independent language patterns). All parsed tasks reached the random cognitive core; cognitive answers failed as expected. 13,248 clause records + 1,536 pipeline records. These results validate integration and restricted grammar on a technical seed, not final CUDA accuracy. No further architecture adjustments made after this run.
- Final trained-checkpoint CUDA experiment and interrupted in-training resume not tested here. Resume only promises completed parser/exam boundaries.
