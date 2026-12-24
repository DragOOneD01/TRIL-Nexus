# TRIL-Nexus -> OpenCode Execution Brief (`Trance VST`)

- **Project**: `F:\Trance VST` (`251/251` owner files indexed)
- **Task**: fix float equality in PhraseEditTransaction and verify MidiSequence harmony
- **CTest Suite**: `20` tests discovered (`matched`: MidiSequenceTests, HarmonyVoicingTests)

## 1. Relevant Files (Verified on Disk)
- `src\core\arrangement\ArrangementHarmonyPad.cpp` (2025 lines, score=6)
- `src\core\arrangement\ArrangementHarmonyPad.hpp` (197 lines, score=6)
- `src\core\arrangement\ArrangementHarmonyPadCycleInternal.hpp` (42 lines, score=6)
- `src\core\harmony\HarmonyEngine.cpp` (1661 lines, score=6)
- `src\core\harmony\HarmonyEngine.hpp` (183 lines, score=6)
- `src\core\harmony\HarmonyToMidi.cpp` (90 lines, score=6)
- `src\core\harmony\HarmonyToMidi.hpp` (22 lines, score=6)
- `src\core\harmony\HarmonyTypes.hpp` (309 lines, score=6)
- `src\core\MidiSequence.cpp` (46 lines, score=6)
- `src\core\MidiSequence.hpp` (43 lines, score=6)
- `src\core\PhraseEditTransaction.cpp` (616 lines, score=6)
- `src\core\PhraseEditTransaction.hpp` (104 lines, score=6)

## 2. Cross-File Symbol Impact Radius
- **`MidiSequence`** — Risk: **HIGH** (111 files: 80 src, 31 tests)

## 3. Existing Static/DSP Findings in Scope
- `src\core\harmony\HarmonyEngine.cpp`: [MED][DSP/MATH] Exact equality on non-zero float literal — prefer epsilon tolerance.

## 4. Mandatory Post-Edit TRIL Verification Commands
- `.\.venv-neural\Scripts\python.exe nexus064_chat.py --fast-audit "F:\Trance VST" --max-files 5000 --json`
- `.\.venv-neural\Scripts\python.exe nexus064_chat.py --symbol-impact "F:\Trance VST" PhraseEditTransaction --max-files 5000 --json`
- `.\.venv-neural\Scripts\python.exe nexus064_chat.py --run-ctest "F:\Trance VST" --ctest-filter "MidiSequenceTests|HarmonyVoicingTests" --ctest-jobs 4 --ctest-timeout 300 --json`
