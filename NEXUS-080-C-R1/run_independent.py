"""Validate the independent file path before launching the original C evaluator."""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--accept-file', help='Path to your independent JSONL exam')
    args = parser.parse_args()
    try:
        supplied = (args.accept_file if args.accept_file is not None
                    else input('Calea către fișierul JSONL al examenului: ')).strip()
    except (EOFError, KeyboardInterrupt):
        parser.exit(2, 'Nu a fost furnizat un fișier. Examenul nu a pornit.\n')
    if len(supplied) >= 2 and supplied[0] == supplied[-1] and supplied[0] in ('"', "'"):
        supplied = supplied[1:-1]
    if not supplied or '<' in supplied or '>' in supplied:
        parser.error('Introdu calea unui fișier JSONL existent. Textul dintre < și > este un exemplu de completat.')
    try:
        exam = Path(supplied).expanduser().resolve(strict=True)
        if not exam.is_file():
            parser.error(f'Calea trebuie să indice un fișier: {exam}')
        if exam.stat().st_size == 0:
            parser.error(f'Fișierul este gol: {exam}')
        with exam.open('rb'):
            pass
    except (OSError, ValueError) as exc:
        parser.error(f'Fișierul de examen nu poate fi deschis: {exc}')
    return subprocess.run(
        [sys.executable, '-B', str(ROOT/'NEXUS-080-C'/'run.py'),
         '--device', args.device, '--mode', 'independent', '--accept-file', str(exam)],
        cwd=ROOT, check=False,
    ).returncode


if __name__ == '__main__':
    raise SystemExit(main())
