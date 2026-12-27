# The Cat Who Definitely Didn't Touch the Sofa

![Python](https://img.shields.io/badge/python-3.13-blue)
![Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)
![Output](https://img.shields.io/badge/output-1024%C3%971024%20PNG-orange)

One image, one joke: an orange cat sits primly beside a wrecked teal
sofa — paws together, huge innocent eyes aimed at the ceiling, a
crooked halo over its head — while the evidence tells the other
story. Stuffing bursts from the torn seat cushion, pale claw slashes
run down both armrests, a cat-shaped dent is pressed into the other
cushion with orange fur still in it, a mustard cushion lies toppled
and leaking on the rug, fur tufts drift through the air, the wall
picture hangs crooked with claw marks across it, and one tell-tale
puff of stuffing is stuck to the cat's ear.

## How it works

`main.py` is a pure Python standard-library program (no Pillow, no
third-party packages). It contains a small span-fill rasterizer —
ellipses, rounded rectangles, scanline polygons, thick polylines,
arcs and rings — that draws the whole scene procedurally at 2x
supersampling, box-downscales to 1024x1024 for clean anti-aliased
edges, and encodes the PNG by hand with `zlib` and `struct`.
Everything is deterministic: the fur scatter and stuffing clouds use
seeded randomness, so every run produces the identical image
(about 60 KB, well under the 1 MiB cap).

## Run

```bash
python3 main.py                        # writes /output/entry.png
MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py   # or choose a directory
```

The output directory comes from the `MAKEFUN_OUTPUT_DIR` environment
variable and defaults to `/output`.

## License

MIT — see [LICENSE](LICENSE).
