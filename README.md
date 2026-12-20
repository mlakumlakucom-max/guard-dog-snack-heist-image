# World's Worst Guard Dog: The Snack Heist

[![make.fun](https://make.fun/badge/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a.svg)](https://make.fun/bounty/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a)
[![rank](https://make.fun/badge/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a/mlakumlakucom-max/guard-dog-snack-heist-image/rank.svg)](https://make.fun/bounty/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a)
[![reward](https://make.fun/badge/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a/mlakumlakucom-max/guard-dog-snack-heist-image/reward.svg)](https://make.fun/bounty/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a)

A wordless original cartoon: the world's worst guard dog — cap, badge,
tongue out, eyes blissfully shut — proudly boosts a masked raccoon onto
the kitchen counter so it can raid the cookie jar, shines a flashlight
down the getaway route, and lets a squirrel scamper off with a stack of
stolen cookies. No text, no captions, just dopey pride and a very
successful snack heist.

Rendered with a tiny pure-stdlib Python rasterizer (scanline-filled
shapes, 2x supersampling, PNG encoded via `zlib` + `struct`). No Pillow,
no external assets, fully deterministic.

## Run

```sh
python3 main.py
```

Writes a 1024x1024 PNG to `$MAKEFUN_OUTPUT_DIR/entry.png` when that
environment variable is set, otherwise to `./out/entry.png`.
