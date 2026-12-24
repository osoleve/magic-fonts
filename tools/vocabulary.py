"""Compile Inkling's printable vocabulary into ordered ligature passes."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "vendor/AnonymousPro-Regular.ttf"
TOKENIZER = ROOT / "vendor/tokenizer.json"
DIST = ROOT / "dist"
TOKENIZER_SHA = "7f332727f9a3f093dd452a39cc978e6757627e5dad1b0673aa4e75174f236dd6"


def read_vocabulary(cmap, path=TOKENIZER):
    data = path.read_bytes()
    if sha256(data).hexdigest() != TOKENIZER_SHA:
        raise ValueError("Expected Inkling-2-Mini tokenizer.json " + TOKENIZER_SHA)
    model = json.loads(data)["model"]
    # Inverse ByteLevel alphabet, including the printable stand-ins for whitespace.
    direct = [*range(33, 127), *range(161, 173), *range(174, 256)]
    decoder = {chr(i): i for i in direct}
    for i in range(256):
        if chr(i) not in decoder:
            decoder[chr(256 + len(decoder) - len(direct))] = i
    allowed = {chr(cp) for cp in cmap if chr(cp).isprintable()}
    result, controls = {}, {}
    for token, number in model["vocab"].items():
        try:
            piece = bytes(map(decoder.__getitem__, token)).decode("utf-8")
        except UnicodeDecodeError:
            continue
        if allowed.issuperset(piece):
            result[piece] = number
        elif set(piece) <= set(" \t\r\n"):
            controls[piece] = number
    assert len(result) == 130955
    assert len(controls) == 48
    assert all(c in result for word in result for c in word)
    return result, controls


class Passes:
    """A compact interpreter for the already compiled left-to-right lookups.

    Only visit passes that could match a current pair. Each new word is
    compiled against the exact spelling that survives the earlier passes.
    """

    def __init__(self):
        self.stages = []
        self.index = defaultdict(list)

    def add(self, words):
        rules = {self.apply(word): word for word in words}
        assert len(rules) == len(words) and all(len(k) >= 2 for k in rules)
        groups = defaultdict(list)
        for key in sorted(rules, key=len, reverse=True):
            groups[key[:2]].append((key, rules[key]))
        for pair, options in groups.items():
            self.index[pair].append((len(self.stages), options))
        self.stages.append(rules)

    def apply(self, text):
        seq = tuple(text)
        done = -1
        while len(seq) >= 2:
            best = len(self.stages)
            start = len(seq)
            for i in range(len(seq) - 1):
                for stage, choices in self.index.get(seq[i:i+2], ()):
                    if stage <= done:
                        continue
                    if stage >= best:
                        break
                    for key, word in choices:
                        if seq[i:i+len(key)] == key:
                            best, start, match = stage, i, (key, word)
                            break
                    if start == i:
                        break
            if start == len(seq):
                return seq
            # Matches created by this pass become available only at the next pass.
            i = start
            out = list(seq[:start])
            while i < len(seq):
                if i == start:
                    found = match
                else:
                    found = next(((k, w) for stage, opts in self.index.get(seq[i:i+2], ())
                                  if stage == best for k, w in opts if seq[i:i+len(k)] == k), None)
                if found:
                    out.append(found[1])
                    i += len(found[0])
                else:
                    out.append(seq[i])
                    i += 1
            seq, done = tuple(out), best
        return seq


def compile_passes(vocab):
    # The merge list is ordered by output ID. Early ranks compete heavily
    # (e.g. in vs. ng). Use finer passes there. Within a pass take the
    # longest matching recipe at the leftmost position.
    plain = []
    numbers = []
    prefixed = []
    for word in sorted(vocab, key=vocab.get):
        if len(word) == 1:
            continue
        if word.isspace():
            continue
        elif word.startswith(" "):
            prefixed.append(word)
        elif word.isdecimal():
            numbers.append(word)
        else:
            plain.append(word)
    program = Passes()
    offset = 0
    while offset < len(plain):
        size = min(880, 1 + offset // 16)
        program.add(plain[offset:offset+size])
        offset += size
    # Inkling splits digit runs into groups of up to three from the left.
    program.add(numbers)
    # Group by the token just after a space. Keep all competing continuations
    # together, including when the first piece lacks a space-prefixed form.
    groups = defaultdict(dict)
    for word in prefixed:
        key = program.apply(word)
        groups[key[1]][key] = word
    batches = []
    for group in sorted(groups.values(), key=len, reverse=True):
        if not batches or len(batches[-1]) + len(group) > 4096:
            batches.append({})
        batches[-1].update(group)
    # Run-length merges, in rank order. A seven-space run becomes 4+3.
    whitespace = [{(" " * a, " " * b): " " * (a+b)}
                  for a, b in [(1, 1), (2, 2), (4, 4), (2, 1), (8, 4), (4, 2)]]
    return program.stages, batches, whitespace
