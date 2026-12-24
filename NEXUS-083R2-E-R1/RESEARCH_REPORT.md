# NEXUS-083R2-E-R1 · Assessment import correction

The original assessment used a generic import named run after historical runtime initialization. Python resolved it to NEXUS-078/run.py, which lacks the Phase E assessment helpers. R1 loads the Phase E entry point and the revised assessor by absolute file path. The assessor uses the explicitly loaded Phase E object for input seals, result serialization and the custodian interface.

The Phase E fit and prediction files are reused through their original receipts. The scoring implementation is unchanged apart from dependency resolution. The assessor records results in a new directory. No fit or prediction needs to be repeated for the completed development run.

From TRIL-Nexus:

~~~powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-083R2-E-R1\run.py --device cuda --mode assess --split dev --fit-dir .\NEXUS-083R2-E\runs\study-v1 --pred-dir .\NEXUS-083R2-E\runs\dev-pred-v1 --out .\NEXUS-083R2-E-R1\runs\dev-score-v1
~~~

After examination predictions have been saved by the original Phase E prediction command:

~~~powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-083R2-E-R1\run.py --device cuda --mode assess --split exam --fit-dir .\NEXUS-083R2-E\runs\study-v1 --pred-dir .\NEXUS-083R2-E\runs\exam-pred-v1 --out .\NEXUS-083R2-E-R1\runs\exam-score-v1
~~~

Development testing reuses the saved predictions with simulated native results. Integrated CUDA assessment belongs to the owner.
