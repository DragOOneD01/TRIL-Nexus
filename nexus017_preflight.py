"""NEXUS-017 Phase A: read-only local Academy/HRL source inventory.
Does not import project code, load tensors, train, or modify checkpoints.
"""
from __future__ import annotations
import argparse, ast, hashlib, json, os, sys, time, zipfile
from pathlib import Path

SEEDS = ('nexus_academy_learn.py','nexus_academy_a1.py','nexus014a.py','nexus014b.py','nexus014br1.py','nexus016.py','nexus016r1.py')
CHECKPOINTS = ('runs/NEXUS-014-ACADEMY-LEARN/selected_structured.pt','runs/NEXUS-014-ACADEMY-A1/selected_available_a1.pt')
SKIP = {'.git','.venv','.venv-neural','venv','__pycache__','node_modules','runs','build','dist','.idea','.pytest_cache','.mypy_cache','reports','checkpoints','models','datasets','data'}
TOKENS = ('bind','frontier','premise','verif','recover','academy','replay','distill','plastic','cartograph','associat','encoder','hlr','hrl','epistem','evidence','compos','train','learn')

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def inside(p,root):
    try: p.resolve().relative_to(root); return True
    except (ValueError,OSError): return False

def scan(root):
    paths=[]
    for d, dirs, names in os.walk(root, followlinks=False):
        dirs[:]=sorted(x for x in dirs if x.lower() not in SKIP and not x.startswith('.') and not Path(d,x).is_symlink() and inside(Path(d,x),root))
        for name in sorted(names):
            p=Path(d,name)
            if p.suffix.lower()=='.py' and not p.is_symlink() and inside(p,root): paths.append(p)
    return paths

def parse(p):
    try:
        import tokenize
        with tokenize.open(p) as f: tree=ast.parse(f.read(),filename=p.name)
        imports=[]; defs=[]; dynamic=[]
        for n in ast.walk(tree):
            if isinstance(n,ast.Import): imports.extend({'module':a.name,'level':0,'names':[]} for a in n.names)
            elif isinstance(n,ast.ImportFrom): imports.append({'module':n.module or '', 'level':n.level,'names':[a.name for a in n.names]})
            elif isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
                defs.append({'name':n.name,'line':n.lineno,'kind':type(n).__name__})
            elif isinstance(n,ast.Call):
                f=n.func
                if (isinstance(f,ast.Name) and f.id in ('__import__','exec','eval')) or (isinstance(f,ast.Attribute) and f.attr in ('import_module','spec_from_file_location','run_path')): dynamic.append(n.lineno)
        return {'imports':imports,'definitions':defs,'dynamic_import_or_exec_lines':dynamic}
    except (OSError,SyntaxError,UnicodeError) as e: return {'error':str(e),'imports':[],'definitions':[]}

def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--root',type=Path,default=Path.cwd()); ap.add_argument('--out',type=Path,default=None); a=ap.parse_args()
    root=a.root.resolve(); assert root.is_dir(),root
    run=a.out.resolve() if a.out else root/'runs'/'NEXUS-017-PREFLIGHT'
    # Never overwrite any existing output or source file.
    run.mkdir(parents=True,exist_ok=True); archive=run/('NEXUS-017-PREFLIGHT_report_'+str(time.time_ns())+'.zip')
    paths=scan(root); byname={}; bymodule={};
    for p in paths:
        byname.setdefault(p.name.lower(),[]).append(p)
        m='.'.join(p.relative_to(root).with_suffix('').parts)
        bymodule.setdefault(m,[]).append(p)
        if m.endswith('.__init__'): bymodule.setdefault(m[:-9],[]).append(p)
    chosen=set(); todo=[]; seedmap={}
    for n in SEEDS:
        found=byname.get(n.lower(),[]); seedmap[n]=[p.relative_to(root).as_posix() for p in found]; todo.extend(found)
    # Additional likely local capability files are inventory-only unless imported.
    candidates=[p.relative_to(root).as_posix() for p in paths if any(t in p.stem.lower() for t in TOKENS)]
    entries={}; unresolved=set()
    while todo:
        p=todo.pop()
        if p in chosen: continue
        chosen.add(p); rel=p.relative_to(root).as_posix(); info=parse(p); info['sha256']=sha(p); info['bytes']=p.stat().st_size; entries[rel]=info
        for i in info['imports']:
            mod=i['module']; names=i['names']; level=i['level']; found=set()
            if level:
                base=p.parent
                for _ in range(level-1): base=base.parent
                parts=mod.split('.') if mod else []
                target=base.joinpath(*parts)
                for q in [target.with_suffix('.py'),target/'__init__.py']+[target/(n+'.py') for n in names]+[target/n/'__init__.py' for n in names]:
                    if q in paths: found.add(q)
            else:
                for name in [mod]+[mod+'.'+n for n in names if mod and n!='*']:
                    found.update(bymodule.get(name,[])); found.update(byname.get(name.split('.')[-1].lower()+'.py',[]))
                    # include package initializers for local imports
                    chunks=name.split('.')
                    for j in range(1,len(chunks)): found.update(bymodule.get('.'.join(chunks[:j]),[]))
            if not found: unresolved.add(('.'*level)+mod)
            todo.extend(found-chosen)
    ck=[]
    for s in CHECKPOINTS:
        p=root/s; row={'path':s,'present':p.is_file() and inside(p,root)}
        if row['present']: row.update(bytes=p.stat().st_size,sha256=sha(p))
        ck.append(row)
    # Only Python sources from the dependency closure, plus metadata; no weights,
    # credentials/config files, personal documents, or datasets are requested.
    summary={'experiment':'NEXUS-017','phase':'A_SOURCE_PREFLIGHT','status':'SOURCE_READY_FOR_REVIEW' if seedmap[SEEDS[0]] and seedmap[SEEDS[1]] and all(c['present'] for c in ck) else 'MISSING_REQUIRED_INPUTS','training_performed':False,'model_evaluated':False,'checkpoint_modified':False,'python':sys.version,'seeds':seedmap,'checkpoint_inventory':ck,'source_inventory':entries,'additional_capability_filename_candidates':candidates,'unresolved_imports_including_external_packages':sorted(unresolved),'limitations':['Static import closure may miss runtime imports and source files outside project root.','Checkpoint hashes only; no tensor loading or model compatibility claim.','This is Phase A, not semantic learning or an acceptance test.']}
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
        z.writestr('capability_inventory.json',json.dumps(summary,indent=2,ensure_ascii=False))
        for p in sorted(chosen): z.write(p,'source/'+p.relative_to(root).as_posix())
    print('NEXUS-017 PHASE A:',summary['status']); print('Python sources:',len(chosen)); print('Checkpoint candidates:',sum(c['present'] for c in ck),'/',len(ck)); print('No training or model evaluation performed.'); print('REPORT:',archive)
    return 0 if summary['status']=='SOURCE_READY_FOR_REVIEW' else 2

if __name__=='__main__': raise SystemExit(main())
