# NEXUS-080-C-R1 — Independent exam path validation

The original command contained a path placeholder. Passed verbatim on Windows, the angle brackets caused an invalid-path error before the evaluator could publish the exam.

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-080-C-R1\run_independent.py --device cuda
```

Paste the path to your existing JSONL file at the prompt. The launcher checks the path and file size before it starts 080-C. It preserves the original 080-C implementation, checkpoints and evaluator protocol. A JSONL line contains one question and an integer grade. For example, the already published task example can be used to see the file format. It should not be counted as independent acceptance.

```json
{"question":"I have five red apples and five yellow apples. I eat two red apples and then give away one yellow apple. How many apples do I have left?","expected_integer":7}
```

The pilot and full synthetic runs do not need an independent file. The owner runs all examinations and any training. No evaluation was run during this fix.
