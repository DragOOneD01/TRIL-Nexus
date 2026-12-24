"""NEXUS-099 compact 4-layer seq2seq transformer transducer (word + char-ngram + copy)."""

from torch import nn

from language094 import Translator094
from nexus028r9_model import TransducerR9


class Translator099(Translator094):
    def __init__(self, vocabulary, academy):
        nn.Module.__init__(self)
        self.vocab = vocabulary
        self.ids = {word: i for i, word in enumerate(vocabulary)}
        object.__setattr__(self, 'academy', academy)
        width = academy.model.norm2.normalized_shape[0]
        self.net = TransducerR9(len(vocabulary), dim=192, nhead=4, num_layers=4,
                                ff_dim=384, academy_dim=width, dropout=.10)
        self.revision = nn.Linear(6, 64, bias=False)
