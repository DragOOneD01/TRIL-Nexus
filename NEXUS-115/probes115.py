"""NEXUS-115 diagnostic probes with completely unseen predicate lexemes."""


def _row(text, intent, relation, structure, polarity, owner, item, quantity,
         constraints=None):
    return dict(text=text, intent=intent, relation=relation, structure=structure,
                polarity=polarity, owner=owner, item=item, quantity=quantity,
                constraints=dict(constraints or {}))


def open_lexeme_probes():
    """Stems retain/enclose never occur in study; diagnostic ceiling probes."""
    return [
        dict(id='retain_statement_pos',
             gold=_row('alice retains 3 apples.', '@statement', '@possession',
                       '@subject_verb_object', '@positive', 'alice', 'apples', '3')),
        dict(id='retain_statement_neg',
             gold=_row('alice does not retain 3 apples.', '@statement', '@possession',
                       '@subject_verb_object', '@negative', 'alice', 'apples', '3')),
        dict(id='enclose_statement_pos',
             gold=_row('the box encloses 3 apples.', '@statement', '@containment',
                       '@subject_verb_object', '@positive', 'box', 'apples', '3')),
        dict(id='enclose_statement_neg',
             gold=_row('the box does not enclose 3 apples.', '@statement', '@containment',
                       '@subject_verb_object', '@negative', 'box', 'apples', '3')),
        dict(id='retain_ask_count',
             gold=_row('how many apples does alice retain?', '@ask_count', '@possession',
                       '@how_many_do', '@positive', 'alice', 'apples', '@none')),
        dict(id='retain_who_has',
             gold=_row('who retains 3 apples?', '@ask_owner', '@possession',
                       '@who_has', '@positive', '@none', 'apples', '3')),
        dict(id='enclose_which',
             gold=_row('which box encloses 3 apples?', '@ask_owner', '@containment',
                       '@which_entity', '@positive', '@none', 'apples', '3',
                       {'@type': 'box'})),
        dict(id='enclose_which_neg',
             gold=_row('which box does not enclose 3 apples?', '@ask_owner', '@containment',
                       '@which_entity', '@negative', '@none', 'apples', '3',
                       {'@type': 'box'})),
    ]
