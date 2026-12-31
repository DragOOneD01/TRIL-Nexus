"""NEXUS-155A deterministic word/char hybrid tokenizer for math questions.

Numbers and number words are mapped to one transparent <num> token (matching
quantities151.extract_quantities occurrence order) so the model learns the
program/role mapping instead of digit copying. Frequent words/punctuation are
word tokens; out-of-vocabulary words fall back to character tokens. Vocab is
built from train split only; no dev/sealed/eval text is used to build it.
"""

from collections import Counter
import re

import quantities151 as q151
import charmodel149fr1 as charbase

SPECIAL_TOKENS = ['<pad>', '<start>', '<end>', '<unk>', '<num>']
NUM_TOKEN = '<num>'
TOKEN_RE = re.compile(r'\d+(?:\.\d+)?|[a-z]+|[^\s\w]')
COMMA_RE = re.compile(r'(?<=\d),(?=\d{3}(?:\D|$))')


def _normalize(text):
    return COMMA_RE.sub('', str(text).casefold())


def raw_tokens(text):
    return TOKEN_RE.findall(_normalize(text))


def token_keys(text):
    keys = []
    for tok in raw_tokens(text):
        if tok[0].isdigit() or tok in q151.NUMBER_WORDS:
            keys.append(NUM_TOKEN)
        else:
            keys.append('w:' + tok)
    return keys


def build_vocab(questions, min_freq=2):
    counts = Counter()
    for question in questions:
        for key in token_keys(question):
            if key != NUM_TOKEN:
                counts[key] += 1
    vocab = list(SPECIAL_TOKENS)
    for key in sorted(counts):
        if counts[key] >= min_freq:
            vocab.append(key)
    for char in sorted(charbase.CHAR_SET):
        key = 'c:' + char
        if key not in vocab:
            vocab.append(key)
    index = {token: i for i, token in enumerate(vocab)}
    return vocab, index


def encode_tokens(question, token_index, max_src=160):
    ids = []
    for tok in raw_tokens(question):
        if tok[0].isdigit() or tok in q151.NUMBER_WORDS:
            ids.append(token_index[NUM_TOKEN])
        else:
            key = 'w:' + tok
            if key in token_index:
                ids.append(token_index[key])
            else:
                for char in tok:
                    ids.append(token_index.get('c:' + char, charbase.UNK))
        if len(ids) >= max_src:
            break
    ids = ids[:max_src]
    return ids or [charbase.PAD]


def selfcheck():
    question = ('Milo has 5 pencils and receives three more pencils. '
                'How many pencils does Milo have now?')
    vocab, index = build_vocab(
        [question, 'Nora has 12 apples and gives away 4 apples.'],
        min_freq=1)
    ids = encode_tokens(question, index)
    num_ids = [i for i in ids if vocab[i] == NUM_TOKEN]
    extracted = q151.extract_quantities(question)
    unseen_ids = encode_tokens('Zyxwvut owns 7 quuxes.', index)
    checks = dict(
        specials_fixed=bool(
            vocab[:5] == SPECIAL_TOKENS
            and charbase.PAD == 0 and charbase.BOS == 1
            and charbase.EOS == 2 and charbase.UNK == 3),
        number_token_count_matches_extraction=bool(
            len(num_ids) == len(extracted) == 2),
        all_ids_in_vocab=bool(all(0 <= i < len(vocab)
                                  for i in ids + unseen_ids)),
        char_fallback_works=bool(len(unseen_ids) > 0),
        deterministic=bool(encode_tokens(question, index) == ids),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
