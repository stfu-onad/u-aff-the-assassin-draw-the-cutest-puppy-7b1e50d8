[![make.fun](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8.svg)](https://make.fun/c/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![rank](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/stfu-onad/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/rank.svg)](https://make.fun/c/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![reward](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/stfu-onad/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/reward.svg)](https://make.fun/c/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)

# Draw the Cutest Puppy

A warm cartoon puppy drawn entirely in code: big floppy ears, oversized
round eyes with sparkles, a tiny pink nose, a peeking tongue, blush cheeks,
tiny paws and a red polka-dot bandana, sitting in a sunny meadow with
floating hearts.

## Run it

```sh
MAKEFUN_OUTPUT_DIR=out python3 main.py   # writes out/entry.png (1024x1024)
```

`main.py` is pure Python 3.13 standard library only (`math`, `os`, `struct`,
`zlib`) — no Pillow, no third-party packages, no network. It ships its own
span-fill rasterizer (ellipses, rotated ellipses, polygons, thick lines) and
its own PNG encoder, and is fully deterministic: two runs produce
byte-identical output.
