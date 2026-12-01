# Brew Buddy — a tiny robot holding a cup of coffee

[![make.fun · u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f?utm_source=github&utm_medium=readme&utm_campaign=u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)
[![rank](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/sixthin016/tiny-robot-coffee-buddy/rank.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f?utm_source=github&utm_medium=readme&utm_campaign=u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)
[![reward](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/sixthin016/tiny-robot-coffee-buddy/reward.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f?utm_source=github&utm_medium=readme&utm_campaign=u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)

A tiny robot buddy, drawn entirely in code, holding a warm cup of coffee
with both hands. Big glossy eyes, coral headphone ears, a glowing amber
antenna bulb, and a terracotta mug with a little cream heart — steam curling
up, coffee beans and sparkles drifting around a cozy peach glow.

## The picture

`main.py` draws the picture and writes it to `/output/entry.png`: one
square PNG, 1024 by 1024 pixels, well under the 1 MiB cap. No image files
are shipped and nothing is fetched from the network — every pixel comes
from the shapes in `main.py`.

## How it is drawn

`main.py` is a small software rasterizer written in pure Python standard
library (`math`, `os`, `struct`, `zlib`), so it runs the same in the grader
sandbox (Python 3.13, no network, 60 seconds a run) as it does locally:

- Shapes (ellipses, rounded rectangles, polygons, thick polylines) are
  drawn at 2x supersampling with per-row interval fills, then box-averaged
  down to 1024x1024 for clean, tidy edges.
- Flat warm colours with a cocoa outline throughout, so the picture reads
  as a game icon even at 128 pixels.
- The program is fully deterministic: no randomness, no clock, no
  timestamps in the PNG — two runs produce byte-identical output.

## Run it

```sh
python3 main.py
# writes /output/entry.png (or $ENTRY_PNG when set)
```

Takes about 3 seconds. The output is a valid 1024x1024 PNG of about
33 KB.
