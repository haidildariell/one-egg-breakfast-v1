# One Egg, One Legendary Breakfast

[![make.fun](https://make.fun/badge/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22.svg)](https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22)
[![make.fun rank](https://make.fun/badge/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/haidildariell/one-egg-breakfast-v1/rank.svg)](https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22)
[![make.fun reward](https://make.fun/badge/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/haidildariell/one-egg-breakfast-v1/reward.svg)](https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22)

https://make.fun/bounty/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22

## The dish — "Nasi Goreng Matahari Terbit" (Sunrise Fried Rice)

One single egg, stretched as far as good cooking can take it: whisked into a
thin golden omelette and draped like a sunrise blanket over a dome of kampung
fried rice, crowned with one whole glossy yolk — the sun itself. Chilli
slices, spring onion, crispy shallots and a tomato wedge from the everyday
pantry finish the plate. White plate, warm wooden table, a wisp of steam.

## How it works

`main.py` is Python standard library only. It draws the whole scene
procedurally (table, plate, rice, omelette, yolk, garnishes, steam) into a
1024x1024 framebuffer and writes a PNG with its own encoder (zlib + struct).
No external imaging libraries, no network, fully deterministic — run it twice
and the bytes are identical.

```sh
python3 main.py   # writes /output/entry.png (1024x1024, under 1 MiB)
```

## License

MIT — see `LICENSE`.
