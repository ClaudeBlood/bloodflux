<img src="docs/icon.png" width="128" alt="">

# BloodFlux

Paints pictures from descriptions on your Mac, fast. A 1024 x 1024 picture takes about two seconds on an M5 Max. That is the
only Mac it has run on so far: others are untested, and most will be slower ([why](#speed)).

![The BloodFlux window with a finished picture](docs/app.webp)

- Two models: **FLUX.2 klein 4B** (the fastest) and **Z-Image Turbo** (photos, and writing in pictures).
- A Mac app and a command. Both download the models for you.
- Small: the command is one file of 2 MB. Written in [Blood](https://github.com/anomalyco/blood), with its GPU kernels in
  Metal. No Python, no MLX, no C.
- Nothing leaves your Mac. The only thing it ever fetches is a model, when you ask for it.

## Get it

Download the app or the command from the [latest release](https://github.com/CyrisXD/bloodflux/releases/latest) and unzip it.

You need a Mac with Apple Silicon and macOS 26. Painting takes 13 GB of memory with klein and 17 GB with Z-Image
([more](#memory)), so a Mac with 16 GB in all is tight for klein and likely too small for Z-Image. That has not been tried.

### Or build it

That takes seconds. You need:

- [Blood](https://github.com/anomalyco/blood#install) 0.0.26
- Apple's command line tools (`xcode-select --install`)

In a copy of this repository (the first build fetches a few of Blood's own packages):

```sh
app/bundle.sh                              # builds BloodFlux.app, for this Mac only
open BloodFlux.app

blood build bloodflux.main -o bloodflux    # builds the command
```

## The models

| | made by | license | steps | download | memory while painting |
|---|---|---|---|---|---|
| [FLUX.2 klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) | Black Forest Labs | Apache 2.0 | 4 | 16.0 GB | 13 GB |
| [Z-Image Turbo](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo) | Tongyi, Alibaba | Apache 2.0 | 8 | 32.8 GB | 17 GB |

Pick a model in the app and press Download, or add `--download` to the command. No account is needed. A download can be
stopped and goes on later from where it was, and every file is checked against the one that was published.

The files go where Hugging Face's own tools keep theirs (`~/.cache/huggingface/hub`), so what you already have is used, and
other tools can use what BloodFlux downloads. Both models read text with the same language model: with one of them there,
the other is 8 GB smaller. (Other tools still fetch a few small settings files that BloodFlux has no use for.)

The command follows `HF_HUB_CACHE`, `HF_HOME`, `XDG_CACHE_HOME` and `HF_ENDPOINT` as those tools do. The app does too, but
only if it is started from a terminal: macOS does not show a shell's variables to apps opened from the Finder.

## The app

Write a description, pick a model, a shape and a size, and press Command-Return. The picture shows roughly from the first
step on.

- Finished pictures stay in the strip on the right until you quit. Save the ones you want to keep.
- *Reuse Settings* brings back a picture's description, seed and size, to paint a variation.
- *New* starts over with an empty description and canvas.

## The command

```sh
./bloodflux --download                                    # get FLUX.2 klein
./bloodflux "a red fox in the snow" -o fox.png            # 1024 x 1024, 4 steps
./bloodflux "a red fox in the snow" -W 1360 -H 768 -s 7   # other sizes (multiples of 16) and seeds
./bloodflux "a red fox in the snow" -m z-image            # Z-Image Turbo, 8 steps
./bloodflux -o many.png < prompts.txt                     # one picture per line, the model is loaded once
./bloodflux --help
```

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
the times are in [check/m5-max.json](check/m5-max.json). To measure yours, with both models downloaded and `./bloodflux`
built, run `check/speed.py` with the Python that mflux is installed in.

One number needs a word: mflux's 16-bit Z-Image at 1024 waited 6 to 9 seconds before the first step of every picture but the
first, which took 19.1 s. That may be this Mac and not mflux, so compare with its 8-bit time. mflux can also use fewer bits;
that was not measured.

Most of the difference comes from 8-bit weights and inputs, which the GPU multiplies almost twice as fast as 16-bit
numbers. That changes small details: the same seed gives nearly mflux's picture, not exactly it. With Z-Image the
difference is larger (one more lamp, a gear moved), but no better or worse. BloodFlux also follows the noise schedule in
Z-Image's own settings; mflux's command uses another one.

It has only been run on an M5 Max so far. Other Macs with Apple Silicon and macOS 26 are untested, and will have a smaller
lead or none: the matrix hardware in the GPU that BloodFlux leans on came with the M5.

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

## Working on it

```sh
blood test       # needs a GPU, but no model
blood check && blood lint
```

- `main.blood` is the command.
- `engine/` turns a description into a picture. Start at `painter.blood`. `tokenizer.blood` and `reader.blood` are the
  language model, `transformer.blood` is klein, `zimage.blood` is Z-Image, `canvas.blood` is what those two share, and
  `decoder.blood` makes pixels. `kernels.blood` holds the Metal kernels, `metal.blood` calls Metal, `weights.blood` loads
  the model, `glimpse.blood` makes the rough preview. `model.blood` describes the models, `files.blood` says which files
  they are and where, `download.blood` gets them, and `unix.blood` calls curl for it and checks what came.
- `app/` is the window: `app.blood` runs it, `state.blood` is what it knows and how that changes, `look.blood` how it is
  drawn, `order.blood` the shapes and sizes, `studio.blood` the threads that paint and download, `mac.blood` the calls to
  macOS. `icon/` holds the icon as Icon Composer keeps it, and what Xcode made of it. `covers/` holds what the empty canvas
  shows, painted by the models themselves. `release.sh` makes the downloads of a release.
- `check/` compares every stage with mflux, number by number, and times the two.

  ```sh
  python check/mflux_dump.py /tmp/dump      # with mflux's Python; mflux_dump_z.py for Z-Image
  blood build bloodflux.check.main -o check-it
  ./check-it MODEL_FOLDER /tmp/dump net     # or text, or pic; with a z for Z-Image
  ```

## Support BloodFlux

BloodFlux is free and open source. If you like it, you can [sponsor me on GitHub](https://github.com/sponsors/CyrisXD).

## License

MIT, see [LICENSE](LICENSE). The layout and the running softmax of the attention kernel follow MLX, also MIT, see
[LICENSE-MLX](LICENSE-MLX). The app and the command contain parts of Blood, see [licenses/blood](licenses/blood). The models
have their own licenses, linked above.

This is an independent project. It is not made or endorsed by Black Forest Labs, Alibaba or Apple.
