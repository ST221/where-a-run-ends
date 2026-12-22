# Where a run ends

[![make.fun · u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/ST221/where-a-run-ends/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/ST221/where-a-run-ends/reward.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

A run-length encoder in plain Python 3.13: `aaabbc` becomes `a3b2c1`. It never loops over letters or over runs.
It reads `/input/<id>.in` and writes `/output/<id>.out`.

    MAKEFUN_INPUT_DIR=in MAKEFUN_OUTPUT_DIR=out python3.13 -P -s main.py

## How it works

The line is taken in blocks of 16 K letters, and each block becomes one big integer, a letter a byte.

1. Shift the integer by one letter and combine it with itself. A letter that equals the next one is inside a run; any other ends one.
2. Stamp every letter with its place in the line, modulo a small window. Letter, stamp and "a run ends here" share one byte.
3. Delete the bytes where no run ends, with `bytearray.translate`. One byte a run is left.
4. As one integer again, subtract each stamp from the next: that is the length of the run, all runs of the block at once.
5. A 256-entry character map turns each byte into two: the letter and its digit.

Lengths are known modulo the window only (8 for any letters, 23 for up to three neighbouring ones). Counting how often the
stamps wrap around, against the place of the last run end, shows exactly whether a block holds a longer run. Only then
the block is searched for long runs, which get their true length.

## Tested

Against `itertools.groupby` on random and edge lines at several block sizes: runs around every window, block and power of ten,
all alphabets, line ends LF, CR LF and none.
