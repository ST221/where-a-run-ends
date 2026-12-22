"""Run-length encoding by arithmetic on whole blocks of the line at once.

Every byte of a big integer is one letter of the line. A few shifts and masks
mark the letters that end a run and stamp them with their place in the line,
modulo a small window. The other bytes are deleted, and the stamps of two run
ends in a row give the length between them. README.md explains the steps.
"""
from os import environ, listdir, _exit
from _codecs import charmap_decode, utf_16_le_encode

BLOCK = 16384


def encode(line, n, bits, base):
    """The encoding of line[:n], or None if this alphabet does not fit.

    A run end becomes one byte: the letter in the low `bits` bits (all ones is
    kept for "no run ends here"), the place modulo `window` above them.
    """
    window = 256 >> bits
    size = BLOCK + 1
    from_bytes = int.from_bytes
    ones = from_bytes(b"\1" * size, "little")
    low = ones * ((1 << bits) - 1)
    high = low ^ ones * 255
    flag = (ones >> 8) << bits
    strange = high >> 8                         # differences no pair of our letters has
    top = flag | 127 << 8 * BLOCK
    stamp = from_bytes(bytes(range(0, 256, 1 << bits)) * (size // window + 1), "little") & ones * 255 ^ ones * base
    span = ones * (window - 1)
    carry = ones * window
    junk = bytes(range((1 << bits) - 1, 256, 1 << bits))

    # pairs[code] holds two bytes: the letter, then the digit of the length.
    pairs = bytearray(512)
    pairs[::2] = bytes([base ^ i for i in range(1 << bits)]) * window
    digits = b"123456789" + bytes(range(128, 183))
    for i in range(1, 2 << bits, 2):
        pairs[i::2 << bits] = digits[:window]
    pairs = pairs.decode("utf-16-le")

    out = []
    end = -1                                    # place of the last run end
    last = bytes([window - 1 << bits])          # and its code
    stop = bytes([line[n - 1] ^ 1])             # differs from the last letter
    long = False
    at = 0
    while at < n:
        block = line[at:at + size]
        if at + size > n:
            block = line[at:n].ljust(size, stop)
        elif block[0] == block[-1] and block == block[:1] * size:
            at += BLOCK
            continue
        x = from_bytes(block, "little")
        d = x ^ x >> 8
        if bits < 5 and d & strange:
            return
        same = top - d & flag
        if not same and end == at - 1:
            codes = block[:BLOCK]
            out.append(utf_16_le_encode(charmap_decode(codes, "strict", ALONE)[0])[0])
            end += BLOCK
            last = bytes([window - 1 << bits | codes[-1] ^ base])
            at += BLOCK
            continue
        y = (x ^ stamp | same - (same >> bits)).to_bytes(size, "little")[:BLOCK]
        fixes = []
        if long:
            y = bytearray(y)
            s = same.to_bytes(size, "little")
            shift = 8
            deep = same
            while shift < 8 * window:
                deep &= deep >> shift
                shift *= 2
            deep = deep.to_bytes(size, "little")
            i = 0
            before = end
            while True:
                j = s.find(0, i)
                if at + j - before <= window:
                    i = deep.find(32, i)
                    if i < 0:
                        break
                    j = s.find(0, i)
                    before = at + i - 1
                if j >= BLOCK:
                    break
                fixes.append(b"%c%d" % (block[j], at + j - before))
                y[j] = y[j] & 224 | 27
                before = at + j
                i = j + 1
        codes = y.translate(None, junk)
        k = len(codes)
        if k:
            q = from_bytes(last + codes, "little")
            a = q & high
            diff = (a >> 8 + bits) + (span >> 8 * (BLOCK - k)) - (a >> bits)
            now = at + len(y.rstrip(junk)) - 1
            if not long and k - (diff & carry).bit_count() != now // window - end // window:
                if bits < 5:
                    return
                long = True
                continue
            z = ((diff & span) << bits | (q ^ a) >> 8).to_bytes(k + 1, "little")[:k]
            text = utf_16_le_encode(charmap_decode(z, "strict", pairs)[0])[0]
            for fix in fixes:
                i = text.index(b"{")
                out.append(text[:i])
                out.append(fix)
                text = text[i + 2:]
            i = 10
            while not text.isascii():
                text = text.replace(bytes([118 + i]), b"%d" % i)
                i += 1
            out.append(text)
            end = now
            last = codes[-1:]
        at += BLOCK
    return b"".join(out)


ALONE = "".join([chr(i | 49 << 8) for i in range(256)])
source = environ.get("MAKEFUN_INPUT_DIR", "/input")
target = environ.get("MAKEFUN_OUTPUT_DIR", "/output")
for name in listdir(source):
    if name.endswith(".in"):
        with open(f"{source}/{name}", "rb") as f:
            line = f.read()
        n = len(line)
        while n and line[n - 1] < 97:
            n -= 1
        answer = None
        if n and line[0] == line[n - 1] and line[:n] == line[:1] * n:
            answer = b"%c%d" % (line[0], n)
        elif n:
            some = {*line[:min(n, 64)]}
            free = {0, 1, 2, 3} - {c & 3 for c in some}
            if free and len({c >> 2 for c in some}) == 1:
                spare = free.pop() | line[0] & 252
                if spare not in line:
                    answer = encode(line, n, 2, spare ^ 3)
            if answer is None:
                answer = encode(line, n, 5, 96)
        with open(f"{target}/{name[:-3]}.out", "wb") as f:
            f.write((answer or b"") + b"\n")
_exit(0)
