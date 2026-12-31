"""Times bloodflux against mflux: seconds from a description to a finished picture, with the model loaded.

Run it from the project's folder with mflux's own Python, after `blood build bloodflux.main -o bloodflux`:

    ~/.local/share/uv/tools/mflux/bin/python check/speed.py [results.json]

Every program paints the same four descriptions at each size. The first is a warm-up; the middle one of the others counts.
A hot Mac is a slow Mac, and the slower program heats it more, so there is a rest before every single picture. Plug the Mac
in, and close what uses the GPU or much memory: a model that was moved out to disk takes seconds to come back.
"""
import json, re, statistics, subprocess, sys, tempfile, time

PROMPTS = [
    "A red fox sitting in a snowy forest at sunrise",
    "Lighthouse in a storm, oil painting with thick brush strokes",
    "Night train on a stone viaduct under two moons, gouache",
    "A bakery window on a rainy evening, warm light, film photo",
]
STEPS = {"klein": 4, "z-image": 8}
SIZES = (512, 1024)
PROGRAMS = {"bloodflux": None, "mflux, 16-bit": 16, "mflux, 8-bit": 8}
REST = 30


def bloodflux(model, size):
    """Seconds per picture, as bloodflux itself reports them; saving the file is not in them."""
    times = []
    with tempfile.TemporaryDirectory() as folder:
        args = ["./bloodflux", "-m", model, "-W", str(size), "-H", str(size), "-s", "7", "-o", folder + "/picture.png"]
        with subprocess.Popen(args, stdin=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as painter:
            for prompt in PROMPTS:
                time.sleep(REST)
                painter.stdin.write(prompt + "\n")
                painter.stdin.flush()
                # It says a few things while it works; the line that ends in the time is the one.
                for line in painter.stderr:
                    if said := re.search(r"png: ([\d.]+) s", line): break
                else: raise SystemExit("bloodflux stopped early; run ./bloodflux by hand to see why")
                times.append(float(said[1]))
            painter.stdin.close()
    return times


def mflux(model, size, bits):
    """Seconds per picture, through the call that mflux's own commands make."""
    if model == "klein":
        from mflux.models.flux2.variants.txt2img.flux2_klein import Flux2Klein as Painter
    else:
        from mflux.models.z_image.variants.z_image import ZImage as Painter
    painter = Painter(quantize=bits if bits < 16 else None)
    times = []
    for prompt in PROMPTS:
        time.sleep(REST)
        start = time.perf_counter()
        painter.generate_image(seed=7, prompt=prompt, num_inference_steps=STEPS[model], width=size, height=size)
        times.append(time.perf_counter() - start)
    return times


def run(model, size, program):
    """Each program gets a process of its own."""
    bits = PROGRAMS[program]
    if bits is None: return bloodflux(model, size)
    args = [sys.executable, __file__, "--mflux", model, str(size), str(bits)]
    return json.loads(subprocess.run(args, stdout=subprocess.PIPE, text=True, check=True).stdout.strip().split("\n")[-1])


if sys.argv[1:2] == ["--mflux"]:
    print("\n" + json.dumps(mflux(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))))
else:
    results = []
    for model in STEPS:
        for size in SIZES:
            for program in PROGRAMS:
                times = [round(t, 2) for t in run(model, size, program)]
                results.append({"model": model, "size": size, "program": program, "seconds": statistics.median(times[1:]), "all": times})
                print(f"{model} {size} x {size}, {program}: {results[-1]['seconds']} s {times}", flush=True)
    if len(sys.argv) > 1: json.dump(results, open(sys.argv[1], "w"), indent=1)
