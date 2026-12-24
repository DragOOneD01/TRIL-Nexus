# NEXUS-115 design notes

## Defect targeted

NEXUS-112 found unseen predicate probes 0/8 with the frozen parser. The cause
was explicit in `encode_parse`: every OOV token was replaced by a generic
`@ent` placeholder with shape 1 and `@ent` n-grams. Unseen entities, types and
colors needed masking, but unseen predicates were destroyed too.

## Controlled isolation

NEXUS-115 keeps the role/constraint vocabularies equal to the study
vocabularies in dev/exam. This isolates predicate generalization while
preserving exact argument masking by the known vocabulary set. It also keeps
the factor split shifted (all `@which_entity` combinations in study; held out
`there_in` negative).

Predicate split:

- study third-person forms: `has/owns/possesses`, `contains/holds`;
- study base stems: `have/own/possess/keep`, `contain/hold/store/house`;
- dev/exam third-person forms: `keeps`, `stores`, `houses` (unseen word
  forms whose stems were seen only in base forms);
- dev/exam base forms remain the study base forms;
- separate `open_lexeme` probes use `retain/enclose`, stems never seen in study.

`Factor115.parse_parts` masks only words in `model.entity_words`; other tokens
keep their raw word id if known, otherwise `@unk`, and keep raw shape and
character n-grams. Thus `keeps` can share `keep` n-grams while argument values
`alice`, `box`, `red`, `3`, `apples` remain generic placeholders.

## Evaluation

Cold exam reports parse by `predicate_class` (`seen_form`, `unseen_inflection`,
`no_verb`), constraints, contract probes, layered realization with
`beam_faithful` (semantic reparse + frame mismatch <= 1), and separate
`open_lexeme` diagnostics for `retain/enclose`. Promotion remains `NONE`.
