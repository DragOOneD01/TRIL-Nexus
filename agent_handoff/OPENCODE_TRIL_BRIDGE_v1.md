# OPENCODE ↔ TRIL-Nexus Collaboration Bridge (`NEXUS-064`)

Use **TRIL-Nexus** (`nexus064_chat.py`) as your fast, zero-GPU, zero-hallucination **local auditor, impact analyzer, sandbox patch prover, and multimodal verifier** before and after OpenCode writes multi-file C++ code on `Trance VST` or `Anvil Engine`.

> **Python Executable**: `"F:\Project Wall-E\components\TRIL-Nexus\.venv-neural\Scripts\python.exe"`  
> **Entry Point**: `"F:\Project Wall-E\components\TRIL-Nexus\nexus064_chat.py"`

---

## 1. Before Writing Code (Context, Impact & Plan)
1. **Generate a Verified OpenCode Execution Brief** (indexes up to `5000` owner files, maps symbol impact, finds matching CTest targets, writes MD+JSON brief):
   ```powershell
   & "F:\Project Wall-E\components\TRIL-Nexus\.venv-neural\Scripts\python.exe" "F:\Project Wall-E\components\TRIL-Nexus\nexus064_chat.py" --opencode-brief "F:\Trance VST" "<describe your task here>" --json
   ```
2. **Check Cross-File Symbol Impact** before changing any class/method signature:
   ```powershell
   & "F:\Project Wall-E\components\TRIL-Nexus\.venv-neural\Scripts\python.exe" "F:\Project Wall-E\components\TRIL-Nexus\nexus064_chat.py" --symbol-impact "F:\Trance VST" MidiSequence --json
   ```
3. **List Available CTest Targets** (`<0.2s`):
   ```powershell
   & "F:\Project Wall-E\components\TRIL-Nexus\.venv-neural\Scripts\python.exe" "F:\Project Wall-E\components\TRIL-Nexus\nexus064_chat.py" --list-ctest "F:\Trance VST"
   ```

---

## 2. During Editing (Hygiene Diffs & Multi-File Implementation)
- **OpenCode** authors the multi-file C++ feature or refactor guided by the TRIL Brief.
- For concrete static/DSP hygiene fixes (e.g., exact non-zero float equality, missing `#pragma once`), ask TRIL to **prove the diff in an isolated sandbox** first:
  ```powershell
  & "F:\Project Wall-E\components\TRIL-Nexus\.venv-neural\Scripts\python.exe" "F:\Project Wall-E\components\TRIL-Nexus\nexus064_chat.py" --sandbox-patch "F:\Trance VST\src\core\PhraseEditTransaction.cpp"
  ```

---

## 3. After Writing Code (Mandatory Verification Gate)
1. **Static, RT-Audio & Header-Cycle Audit** (`max-files 5000`):
   ```powershell
   & "F:\Project Wall-E\components\TRIL-Nexus\.venv-neural\Scripts\python.exe" "F:\Project Wall-E\components\TRIL-Nexus\nexus064_chat.py" --fast-audit "F:\Trance VST\src" --max-files 5000 --json
   ```
2. **Parallel Filtered CTest** (4 cores, regex filter `-R` to target only affected tests):
   ```powershell
   & "F:\Project Wall-E\components\TRIL-Nexus\.venv-neural\Scripts\python.exe" "F:\Project Wall-E\components\TRIL-Nexus\nexus064_chat.py" --run-ctest "F:\Trance VST" --ctest-filter "PatternEventTests" --ctest-jobs 4 --ctest-timeout 300
   ```
3. **MIDI / Audio / UI Regression Verification** (for `Trance VST` / `Anvil Engine`):
   ```powershell
   & "F:\Project Wall-E\components\TRIL-Nexus\.venv-neural\Scripts\python.exe" "F:\Project Wall-E\components\TRIL-Nexus\nexus064_chat.py" --compare-midi "before.mid" "after.mid" --json
   ```
   ```powershell
   & "F:\Project Wall-E\components\TRIL-Nexus\.venv-neural\Scripts\python.exe" "F:\Project Wall-E\components\TRIL-Nexus\nexus064_chat.py" --compare-images "before.png" "after.png" --json
   ```
