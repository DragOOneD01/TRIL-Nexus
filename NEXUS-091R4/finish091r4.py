"""Owner-run cold examination and combined deliverable archive."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


HERE=Path(__file__).resolve().parent
ROOT=HERE.parent


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fit-dir',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--device',choices=('cuda','cpu'),default='cuda')
    args=parser.parse_args()
    fit=args.fit_dir.resolve()
    out=args.out.resolve()
    audit=HERE/'runs/phase-a-v1/phase-a.json'
    for path in (fit,out):
        if not path.is_relative_to(HERE/'runs') or path==HERE/'runs':
            parser.error('Inputs and outputs must be inside NEXUS-091R4/runs')
    if out.exists():
        parser.error('Use a new --out directory')
    for required in (fit/'training.json',fit/'results.zip',audit):
        if not required.is_file():
            parser.error(f'Missing artifact: {required}')
    command=[sys.executable,'-u','-B',str(HERE/'run.py'),'--mode','exam','--device',args.device,
             '--fit-dir',str(fit),'--out',str(out)]
    process=subprocess.run(command,cwd=ROOT)
    summary=out/'summary.json'
    if not summary.is_file():
        return process.returncode or 1
    result=json.loads(summary.read_bytes())
    archive_path=out/'NEXUS-091R4_source_results.zip'
    with ZipFile(archive_path,'x',ZIP_DEFLATED,compresslevel=5) as archive:
        archive.write(audit,'diagnosis/phase-a.json')
        archive.write(summary,'cold/summary.json')
        archive.write(fit/'training.json','training/training.json')
        for path in (fit/'design.json',fit/'exposure.json',fit/'diagnostics.jsonl'):
            if path.is_file():
                archive.write(path,'training/'+path.name)
        for path in sorted(HERE.iterdir()):
            if path.is_file():
                archive.write(path,'source/NEXUS-091R4/'+path.name)
        archive.write(fit/'results.zip','training/full-training-with-checkpoints.zip',compress_type=ZIP_STORED)
        cold=out/'results.zip'
        if cold.is_file():
            archive.write(cold,'cold/full-exam.zip',compress_type=ZIP_STORED)
        for path in sorted(out.glob('*.json')):
            if path!=summary:
                archive.write(path,'cold/'+path.name)
        archive.writestr('COMMANDS.json',json.dumps(dict(cold_exam=command),indent=2))
    with ZipFile(archive_path) as archive:
        if archive.testzip() is not None:
            raise RuntimeError(f'Archive verification failed: {archive_path}')
    print(result['status'],archive_path,flush=True)
    return process.returncode


if __name__=='__main__':
    raise SystemExit(main())
