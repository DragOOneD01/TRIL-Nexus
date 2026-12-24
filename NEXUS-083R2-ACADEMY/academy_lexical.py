"""Evaluator-authored cloze items. These strings are curriculum, not inference rules."""

from nexus071r3_grounder import tokenize_words

STUDY = {
    'inflection': ['Yesterday she <carried> the wooden crate home.',
                   'Every morning they <carry> the boxes up the stairs.',
                   'One leaf fell but many <leaves> remained on the tree.',
                   'The child found two <mice> in the old barn.'],
    'pronouns': ['Nora washed the cups and then dried <them>.',
                 'The door was open so I closed <it>.',
                 'Pavel fixed the lamp before <he> went outside.'],
    'synonym': ['It was a small room, almost <tiny>.',
                'His reply was quick, a remarkably <rapid> response.',
                'The class began when the lesson <started>.'],
    'antonym': ['One rail was straight while the other was <bent>.',
                'The empty cup was beside the <full> one.',
                'The surface was smooth on top and <rough> underneath.'],
    'word_sense': ['They sat on the river bank and watched the <water>.',
                   'At the bank she asked to <deposit> a check.',
                   'The fisherman tied the line with a <knot>.',
                   'Passengers waited in line to board the <bus>.'],
}
DEV = {
    'inflection': ['Last winter the lake <froze> completely.',
                   'We saw three <geese> beside a pond.'],
    'pronouns': ['Tara picked up the books and placed <them> on the shelf.',
                 'The kitten was hungry, so we fed <it>.'],
    'synonym': ['The result was odd, a particularly <strange> finding.',
                'We made a quiet, nearly <silent> entrance.'],
    'antonym': ['The upper shelf was wet but the lower one stayed <dry>.',
                'The gap was wide at the mouth and <narrow> inside.'],
    'word_sense': ['The crane lifted the steel <beam> over the wall.',
                   'The crane stood on one leg beside the <marsh>.'],
}


def examples(partition):
    rows=[]
    for domain, texts in (STUDY if partition=='study' else DEV).items():
        for text in texts:
            left,right=text.split('<')
            target,tail=right.split('>')
            words=tokenize_words(left+target+tail)
            index=len(tokenize_words(left))
            assert words[index]==target
            rows.append(dict(tokens=words,mask_index=index,competency=domain))
    return rows
