# Benchmarks

## Speed

Seconds from a description to a finished picture on an M5 Max (40 GPU cores, 128 GB), with the model loaded:

| | BloodFlux | mflux, 16-bit | mflux, 8-bit |
|---|---|---|---|
| FLUX.2 klein, 512 x 512 | **0.6** | 1.1 | 1.3 |
| FLUX.2 klein, 1024 x 1024 | **2.0** | 3.5 | 3.8 |
| Z-Image Turbo, 512 x 512 | **1.3** | 4.6 | 4.5 |
| Z-Image Turbo, 1024 x 1024 | **5.3** | 26.7 | 17.6 |

Each number is the middle of three pictures after a warm-up, with half a minute's rest before every picture (a hot Mac is a
slower Mac), partly on battery, with [mflux](https://github.com/filipstrand/mflux) 0.19.0 and the same steps and sizes. All of
the times are in [check/m5-max.json](../check/m5-max.json). To measure yours, with both models downloaded and `./bloodflux`
built, run `check/speed.py` with the Python that mflux is installed in.

One number needs a word: mflux's 16-bit Z-Image at 1024 waited 6 to 9 seconds before the first step of every picture but the
first, which took 19.1 s. That may be this Mac and not mflux, so compare with its 8-bit time. mflux can also use fewer bits;
that was not measured.

Most of the difference comes from 8-bit weights and inputs, which the GPU multiplies almost twice as fast as 16-bit
numbers. That changes small details: the same seed gives nearly mflux's picture, not exactly it. With Z-Image the
difference is larger (one more lamp, a gear moved), but no better or worse. BloodFlux also follows the noise schedule in
Z-Image's own settings; mflux's command uses another one.

BloodFlux leans on the matrix hardware that came with the GPU of the M5, so the numbers depend on the chip.

## Memory

The most memory each program held while painting one 1024 x 1024 picture, on the same Mac:

| | BloodFlux | mflux, 16-bit | mflux, 8-bit | mflux, 8-bit, `--low-ram` |
|---|---|---|---|---|
| FLUX.2 klein | **12.9 GB** | 29.6 GB | 29.5 GB | 14.8 GB |
| Z-Image Turbo | **16.8 GB** | 42.7 GB | 42.7 GB | 27.8 GB |

This is the *peak memory footprint* that macOS's own `/usr/bin/time -l` reports, GPU memory included, with one program
running at a time. More pictures in one run change nothing for BloodFlux. mflux without `--low-ram` then grows to 38 to 40 GB
with klein and 54 to 57 GB with Z-Image.

Both load the same model files, and what stays loaded is no smaller in BloodFlux: about 10 GB for klein, against 9 GB in
mflux's 8-bit mode. The difference is in what comes on top:

- MLX, which mflux is built on, keeps memory it is done with, to use it again. That is most of the gap with klein and almost
  half of it with Z-Image. This Mac has 128 GB; on one with less, MLX should keep less. BloodFlux sets aside what a picture
  needs once, and uses the same memory for every step.
- Turning the finished numbers into pixels takes mflux about 10 GB for a moment, and BloodFlux 2 GB. `--low-ram` does it in
  tiles.
- With Z-Image, mflux 0.19.0 also seems to hold on to the 32-bit originals of the weights while it paints. With its weights
  settled in memory first (`mx.eval(model.parameters())`), the most it used at once fell from 36 to 18 GB, not counting what
  MLX keeps, at about the same speed.

For a single picture, mflux also drops the text model once it has read the description. BloodFlux keeps everything loaded for
the next one.
