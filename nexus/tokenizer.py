"""Lossless UTF-8 byte codec; no external tokenizer or pretrained assets."""
class ByteTokenizer:
    PAD, BOS, EOS, SEP = 256,257,258,259
    vocab_size = 260
    def encode(self,text): return list(text.encode('utf-8',errors='strict'))
    def decode(self,ids):
        if any(not 0 <= i < 256 for i in ids): raise ValueError('Non-byte in text')
        return bytes(ids).decode('utf-8',errors='strict')
    def prompt(self,text): return [self.BOS,*self.encode(text),self.SEP]
    def sequence(self,prompt,answer): return [*self.prompt(prompt),*self.encode(answer),self.EOS]
