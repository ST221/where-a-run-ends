"""Run-length encoding by arithmetic on whole blocks of the line at once.

A block of the line is one big integer, a letter a byte. A few shifts and sums
mark the letters that end a run and stamp them with their place in the line,
modulo a small window. The other bytes are deleted, and the stamps of two run
ends in a row give the length between them. README.md explains the steps.

There are two encoders: FEW for up to three neighbouring letters (abc, xyz) and
MANY for all others. Compiling takes a good part of a short run, so they stand
here as text and each run compiles only the one it needs.
"""
from os import environ, listdir, _exit
from _codecs import charmap_decode, utf_16_le_decode, utf_16_le_encode

# The encoder for up to three letters that differ in their low two bits only.
#
# One shift brings the next letter beside each letter, so one byte can hold both
# and a place modulo 23: 11 values for the letters, 23 * 11 = 253 in all.
FEW = r'''
BLOCK = 16376                                   # a multiple of 23


def few(f, g, spare):
    """Write the encoding; False if a letter turns up that does not fit."""
    size = BLOCK + 1
    from_bytes = int.from_bytes
    ones = from_bytes(b"\1" * size, "little")
    base = spare ^ 3                            # x ^ base: 0, 1 or 2 for our letters
    bases = ones * base
    strange = ones * 252
    most = ones * 31
    fresh = ones << 5
    # A byte of y: 11 * place + 4 * next letter + letter. No run ends where the
    # two letters are the same; 3 is free for long.py's mark.
    places = bytes(range(0, 253, 11))
    stamp = from_bytes((places * (size // 23 + 1))[:size], "little")
    junk = places + bytes(range(5, 253, 11)) + bytes(range(10, 253, 11))
    turn = b"".join([bytes([p, p | 64, p | 128, p | 192, p, p, p | 128, p, p, p | 64, p]) for p in range(23)]) + b"___"
    # A byte of z: 64 * letter + 31 + this place - the place before.
    digits = b"123456789" + bytes(range(128, 151))
    pairs = bytearray(512)
    pairs[::2] = b"%c" % base * 64 + b"%c" % (base ^ 1) * 64 + b"%c" % (base ^ 2) * 64 + b"{" * 64
    pairs[1::2] = (b"_________" + digits[:23] + digits) * 4
    pairs = utf_16_le_decode(pairs)[0]

    read = f.read
    write = g.write
    end = -1                                    # place of the last run end
    last = b"\26"                               # and its code
    at = 0
    block = read(BLOCK)
    while block:
        after = read(BLOCK)
        if len(block) == BLOCK and after[:1] > b"`":
            w = block + after[:1]
        else:
            w = block.rstrip(b"\r\n")
            if not w:
                break
            c = {0, 1, 2} - {w[-1] ^ base}
            w = w.ljust(size, b"%c" % (c.pop() ^ base))
            after = b""
        x = from_bytes(w, "little") ^ bases
        if x & strange or spare in w:
            return False
        y = bytearray(((x ^ x >> 6) + stamp).to_bytes(size, "little"))
        del y[BLOCK]
        fixes = None
        lost = 0
        while True:
            codes = y.translate(turn, junk)
            k = len(codes)
            if not k:
                break
            q = from_bytes(last + codes, "little")
            z = (q >> 8) + (most >> 8 * (BLOCK - k)) - (q & most)
            now = at + len(y.rstrip(junk)) - 1
            if k - (z & fresh).bit_count() + lost == now // 23 - end // 23:
                break
            if "deep" not in globals():
                exec(LONG, globals())
            fixes, lost = deep(w, y, at, end, None, 23, 11, 3)
        if k:
            text = utf_16_le_encode(charmap_decode(z.to_bytes(k + 1, "little")[:k], "strict", pairs)[0])[0]
            if fixes:
                text = mend(text, fixes)
            i = 10
            while not text.isascii():
                text = text.replace(b"%c" % (118 + i), b"%d" % i)
                i += 1
            write(text)
            end = now
            last = codes[-1:]
        at += BLOCK
        block = after
    return True
'''

# The encoder for any letters: places modulo 8, so a run end fits one byte.
MANY = r'''
BLOCK = 16384


def many(f, g):
    size = BLOCK + 1
    from_bytes = int.from_bytes
    ones = from_bytes(b"\1" * size, "little")
    flag = (ones >> 8) << 5
    top = flag | 127 << 8 * BLOCK
    seven = ones * 7
    eight = ones << 3
    # A byte of y: the letter (1 to 26) and its place modulo 8 above it. 31 in
    # place of the letter: no run ends here.
    stamp = from_bytes((bytes([96 ^ p << 5 for p in range(8)]) * (size // 8 + 1))[:size], "little")
    junk = bytes(range(31, 256, 32))
    turn = b"".join([bytes(range(p, 256, 8)) for p in range(8)])    # letter << 3 | place
    pairs = bytearray(b"_1_2_3_4_5_6_7_8" * 32)                     # letter, digit
    letters = bytes(range(96, 128))
    for i in range(0, 16, 2):
        pairs[i::16] = letters
    pairs = utf_16_le_decode(pairs)[0]
    alone = bytearray(b"_1" * BLOCK)

    read = f.read
    write = g.write
    end = -1                                    # place of the last run end
    last = b"\7"                                # and its code
    levels = ()
    at = 0
    block = read(BLOCK)
    while block:
        after = read(BLOCK)
        if len(block) == BLOCK and after[:1] > b"`":
            w = block + after[:1]
            if w[0] == w[-1] and w == w[:1] * size:
                at += BLOCK
                block = after
                continue
        else:
            w = block.rstrip(b"\r\n")
            if not w:
                break
            w = w.ljust(size, bytes([w[-1] ^ 1]))
            after = b""
        x = from_bytes(w, "little")
        same = top - (x ^ x >> 8) & flag
        if not same and end == at - 1:
            alone[::2] = w[:BLOCK]
            write(alone)
            end += BLOCK
            last = bytes([w[-2] << 3 & 255 | 7])
            at += BLOCK
            block = after
            continue
        y = bytearray((x ^ stamp | same - (same >> 5)).to_bytes(size, "little"))
        del y[BLOCK]
        fixes = ()
        lost = 0
        level = 0
        if levels:
            fixes, lost = big(w, y, at, end, same)
            level = 1
        while True:
            codes = y.translate(turn, junk)
            k = len(codes)
            if not k:
                break
            q = from_bytes(last + codes, "little")
            a = q & seven
            gap = (a >> 8) + (seven >> 8 * (BLOCK - k)) - a
            now = at + len(y.rstrip(junk)) - 1
            if k - (gap & eight).bit_count() + lost == (now >> 3) - (end >> 3):
                break
            if not levels:
                exec(LONG, globals())
                levels = big, deep
            fixes, lost = levels[level](w, y, at, end, same)
            level = 1
        if k:
            z = (gap & seven | (q ^ a) >> 8).to_bytes(k + 1, "little")[:k]
            text = utf_16_le_encode(charmap_decode(z, "strict", pairs)[0])[0]
            if fixes:
                text = mend(text, fixes)
            write(text)
            end = now
            last = codes[-1:]
        at += BLOCK
        block = after
'''

# Runs longer than the window: the encoders see only their length modulo it.
#
# big and deep find such runs in a block, mark their ends in y with a letter code
# nothing else uses (it is written as "{"), and return the right texts in order,
# with the number of whole windows the encoder cannot see. big looks for runs of
# 72 letters or more by a few samples; deep finds every run over the window.
LONG = r'''
def note(fixes, w, y, j, length, step, mark):
    fixes.append(b"%c%d" % (w[j], length))
    y[j] += mark - y[j] % step


def big(w, y, at, end, same, window=8, step=32, mark=27):
    fixes = []
    lost = 0
    limit = len(y)
    # The first run may have begun in an earlier block.
    j = limit - len(w.lstrip(w[:1]))
    if j < limit and at + j - end > window:
        note(fixes, w, y, j, at + j - end, step, mark)
        lost = (at + j - end - 1) // window
    some = w[::24]
    s = int.from_bytes(some, "little")
    s = ((s ^ s >> 8) | (s ^ s >> 16)).to_bytes(len(some), "little")
    i = s.find(0, j // 24 + 1)
    while i >= 0:
        c = some[i:i + 1]
        start = len(w[:24 * i].rstrip(c))
        rest = w[24 * i:]
        j = limit - len(rest.lstrip(c))
        if j >= limit:
            break
        if j - start >= window:
            note(fixes, w, y, j, j - start + 1, step, mark)
            lost += (j - start) // window
        i = s.find(0, max(i, j // 24) + 1)
    return fixes, lost


def deep(w, y, at, end, same, window=8, step=32, mark=27):
    fixes = []
    lost = 0
    limit = len(y)
    size = limit + 1
    if same is None:
        flag = int.from_bytes(b" " * limit, "little")
        x = int.from_bytes(w, "little")
        same = (flag | 127 << 8 * limit) - (x ^ x >> 8) & flag
    ends = same.to_bytes(size, "little")        # 0 where a run ends
    shift = 8
    while shift <= 4 * window:
        same &= same >> shift
        shift *= 2
    same = same.to_bytes(size, "little")        # 32 where the letter goes on for 8 or 16 more
    j = ends.find(0)
    before = end - at
    while j < limit:
        if j - before > window:
            note(fixes, w, y, j, j - before, step, mark)
            lost += (j - before - 1) // window
        i = same.find(32, j)
        if i < 0:
            break
        before = i - 1
        j = ends.find(0, i)
    return fixes, lost


def mend(text, fixes):
    parts = []
    at = 0
    for fix in fixes:
        i = text.index(b"{", at)
        parts += text[at:i], fix
        at = i + 2
    parts.append(text[at:])
    return b"".join(parts)
'''


def encode(f, g):
    some = {*f.read(64)} - {10, 13}
    f.seek(0)
    if len(some) == 1:
        full = bytes(some) * 16384
        n = 0
        while (part := f.read(16384)) == full:
            n += 16384
        part = part.rstrip(b"\r\n")
        if part == full[:len(part)] and not f.read(1):
            g.write(b"%c%d" % (full[0], n + len(part)))
            return
        f.seek(0)
    else:
        free = {0, 1, 2, 3} - {c & 3 for c in some}
        if free and len({c >> 2 for c in some}) == 1:
            exec(FEW, globals())
            if few(f, g, min(some) & 252 | free.pop()):
                return
            f.seek(0)
            g.seek(0)
            g.truncate()
    exec(MANY, globals())
    many(f, g)


source = environ.get("MAKEFUN_INPUT_DIR", "/input")
target = environ.get("MAKEFUN_OUTPUT_DIR", "/output")
for name in listdir(source):
    if name.endswith(".in"):
        with open(f"{source}/{name}", "rb", 65536) as f, open(f"{target}/{name[:-3]}.out", "wb", 65536) as g:
            encode(f, g)
_exit(0)
