"""Owner-run download and deterministic processing of approved English sources."""
from collections import Counter
import json
import re
import sqlite3
import time
import urllib.request
from pathlib import Path

from academy_io import HERE, ROOT, digest, jsonl, read, write

WORD = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?|-?\d+(?:\.\d+)?%?|[.,?!:;()\-/]")
SENTENCE = re.compile(r'(?<=[.!?])\s+')
BOOK = re.compile(r'^\*\*\*\s*(START|END) OF (?:THE|THIS) PROJECT GUTENBERG EBOOK.*$', re.M | re.I)


def download(source, raw):
    final = raw/source['file']
    if final.exists():
        return final
    part = final.with_suffix(final.suffix+'.part')
    offset = part.stat().st_size if part.exists() else 0
    headers = {'User-Agent':'TRIL-Nexus-English-Corpus/1.0', 'Accept-Encoding':'identity'}
    if offset:
        headers['Range'] = f'bytes={offset}-'
    request = urllib.request.Request(source['url'], headers=headers)
    with urllib.request.urlopen(request, timeout=60) as response:
        append = response.status == 206 and offset > 0
        if append and not response.headers.get('Content-Range','').startswith(f'bytes {offset}-'):
            raise IOError(f'Unexpected resume range for {source["url"]}')
        expected = response.headers.get('Content-Length')
        total = 0
        with part.open('ab' if append else 'wb') as f:
            while data := response.read(2**17):
                f.write(data)
                total += len(data)
        if expected is not None and total != int(expected):
            raise IOError(f'Truncated download for {source["url"]}')
    if part.stat().st_size < 4096:
        raise IOError(f'Download too small: {source["url"]}')
    part.rename(final)
    return final


def book_rows(text):
    markers = list(BOOK.finditer(text))
    if len(markers) < 2 or markers[0][1].upper() != 'START' or markers[-1][1].upper() != 'END':
        raise ValueError('Missing Gutenberg body delimiters')
    body = text[markers[0].end():markers[-1].start()]
    for paragraph in re.split(r'\n\s*\n', body):
        paragraph = ' '.join(paragraph.replace('’', "'").split())
        for sentence in SENTENCE.split(paragraph):
            tokens = WORD.findall(sentence)
            if len(tokens) < 6 or not any(c.isalpha() for c in sentence):
                continue
            for offset in range(0, len(tokens), 40):
                window = tokens[offset:offset+40]
                if len(window)>=6 and sum(t[0].isalpha() for t in window)*2 >= len(window):
                    yield dict(tokens=window)


def annotated(text):
    for block in text.strip().split('\n\n'):
        parts = [line.split('\t') for line in block.splitlines() if not line.startswith('#')]
        parts = [p for p in parts if len(p)==10 and p[0].isdigit()]
        if not parts or len(parts)>40 or any(WORD.findall(p[1]) != [p[1]] for p in parts):
            continue
        index={p[0]:i for i,p in enumerate(parts)}
        yield dict(tokens=[p[1] for p in parts], pos=[p[3] for p in parts],
                   morphology=[p[5] for p in parts],
                   dependencies=[(i,index[p[6]],p[7]) for i,p in enumerate(parts) if p[6] in index])


def prepare(folder):
    folder.mkdir(parents=True, exist_ok=True)
    raw=folder/'raw'
    raw.mkdir(exist_ok=True)
    manifest_path=folder/'prepared.json'
    if manifest_path.exists():
        result=read(manifest_path)
        for name, sha in result['partitions_sha256'].items():
            if digest(folder/name)!=sha:
                raise ValueError(f'Prepared corpus changed: {name}')
        return result
    pending=folder/'build'
    pending.mkdir(exist_ok=True)
    release=read(HERE/'CORPUS_MANIFEST.json')
    block=set()
    for location in ('NEXUS-083R2-D/runtime_inputs/exam.jsonl','NEXUS-083R2-C/exam_text.json'):
        file=ROOT/location
        rows=jsonl(file) if file.suffix=='.jsonl' else read(file)
        block.update(' '.join(t.casefold() for t in WORD.findall(row['text'])) for row in rows)
    counts=Counter()
    vocab=set()
    records=[]
    dependencies,morphology=Counter(),Counter()
    splits=('study','dev','exam','syntax')
    with sqlite3.connect(':memory:') as db:
        db.execute('create table seen(text text primary key)')
        streams={split:(pending/f'{split}.jsonl').open('w',encoding='utf-8') for split in splits}
        try:
            for item in release['sources']:
                file=download(item,raw)
                data=file.read_text(encoding='utf-8-sig')
                if '\ufffd' in data or '\x00' in data:
                    raise ValueError(f'Corrupt text in {file}')
                split=item['split']
                accepted=0
                rows=annotated(data) if split=='syntax' else book_rows(data)
                for row in rows:
                    tokens=row['tokens']
                    normalized=' '.join(t.casefold() for t in tokens)
                    if normalized in block or not db.execute('insert or ignore into seen values(?)',(normalized,)).rowcount:
                        continue
                    accepted+=1
                    counts[split+'_examples']+=1
                    counts[split+'_tokens']+=len(tokens)
                    if split=='study':
                        vocab.update(t.casefold() for t in tokens if t[0].isalpha())
                    dependencies.update(rel for _,_,rel in row.get('dependencies',[]))
                    morphology.update(tag for feat in row.get('morphology',[]) for tag in feat.split('|') if tag!='_')
                    streams[split].write(json.dumps({**row,'source':item['file']},ensure_ascii=False)+'\n')
                if not accepted:
                    raise ValueError(f'No usable rows from {item["url"]}')
                records.append(dict(**item,bytes=file.stat().st_size,sha256=digest(file),documents=1 if split!='syntax' else None,
                                    accepted_segments=accepted))
                print(item['file'],accepted,flush=True)
        finally:
            for stream in streams.values():
                stream.close()
    if counts['study_tokens']<200000 or any(not counts[s+'_examples'] for s in splits):
        raise ValueError('Required natural corpus coverage not met')
    files={f'{s}.jsonl':digest(pending/f'{s}.jsonl') for s in splits}
    for name in files:
        target=folder/name
        if target.exists():
            if digest(target)!=files[name]:
                raise ValueError(f'Inconsistent interrupted corpus preparation: {target}')
        else:
            (pending/name).rename(target)
    result=dict(status='CORPUS_PREPARED',counts=dict(counts),unique_study_words=len(vocab),sources=records,
                dependency_constructions=dict(dependencies),morphology=dict(morphology),partitions_sha256=files)
    write(manifest_path,result)
    return result


class Index:
    """Byte offsets provide deterministic bounded random access without loading the corpus."""
    def __init__(self,path):
        self.path=path
        self.offsets=[]
        with path.open('rb') as f:
            while True:
                start=f.tell()
                if not f.readline():
                    break
                self.offsets.append(start)

    def __len__(self):
        return len(self.offsets)

    def batch(self, indices):
        with self.path.open('rb') as f:
            rows=[]
            for i in indices:
                f.seek(self.offsets[i])
                rows.append(json.loads(f.readline()))
        return rows
