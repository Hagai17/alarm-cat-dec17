[![make.fun bounty](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3) [![rank](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/Hagai17/alarm-cat-dec17/rank.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3) [![reward](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/Hagai17/alarm-cat-dec17/reward.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)

# The Megaphone Is Not Working

A caption-free cartoon of the world's most useless alarm clock doing
everything at once — bells rattling, cymbal clanging, megaphone blasting
straight into the paw the orange cat has draped over its ear, sweat flying,
legs running on the spot — while the cat sleeps on in total bliss, dreaming
of fish under a sunny morning window.

## Run

```sh
python3 main.py
```

Writes one 1000×1000 PNG to `/output/entry.png` (override the destination
with the `ENTRY_OUTPUT` environment variable). Pure Python standard library:
the scene is drawn into its own raster buffer with 2× supersampling and
encoded as PNG with `zlib` — no image libraries needed.
