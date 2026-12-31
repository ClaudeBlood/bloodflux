"""Saves the numbers of every stage of mflux's Z-Image Turbo, for check.blood to compare with.

Run it with mflux's own Python:  python mflux_dump_z.py FOLDER [exact]
With "exact", mflux counts in 32 bits instead of 16, and only the small sizes are saved.
"""
import glob, json, os, sys, time
import mlx.core as mx, numpy as np
from mlx import nn
from transformers import AutoTokenizer
from mflux.models.common.config import ModelConfig
exact = sys.argv[2:] == ["exact"]
if exact: ModelConfig.precision = mx.float32
from mflux.models.z_image.variants.z_image import ZImage
from mflux.models.z_image.latent_creator import ZImageLatentCreator
from mflux.models.z_image.model.z_image_text_encoder.prompt_encoder import PromptEncoder

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
PROMPT = "A red fox sitting in a snowy forest at sunrise, holding a wooden sign that says HELLO BLOOD"

def save(name, a):
    np.array(a.astype(mx.float32)).tofile(f"{out}/{name}.bin")

# Layers whose results are kept while `prefix` is set, and the largest number each matrix makes.
prefix, seen, tops = None, [], {}
def watch(layer, name, top=False):
    kind = type(layer)
    if not hasattr(kind, "_plain"):
        kind._plain = kind.__call__
        def call(self, *a, **k):
            result = kind._plain(self, *a, **k)
            if getattr(self, "_top", None): tops[self._top] = max(tops.get(self._top, 0), mx.max(mx.abs(result.astype(mx.float32))).item())
            elif prefix and getattr(self, "_name", None): seen.append((prefix + self._name, result))
            return result
        kind.__call__ = call
    object.__setattr__(layer, "_top" if top else "_name", name)

def save_seen():
    for name, r in seen: save(name, r)
    seen.clear()

m = ZImage()
net, vae = m.transformer, m.vae
text = PromptEncoder.encode_prompt(PROMPT, m.tokenizers["z_image"], m.text_encoder)
mx.eval(text)
save("pe", text)
print("text", text.shape, text.dtype)
watch(net.t_embedder, "temb")
for i in (0, 1): watch(net.noise_refiner[i], f"r{i}"); watch(net.context_refiner[i], f"c{i}")
for i in (0, 1, 15, 29): watch(net.layers[i], f"l{i}")
for group in ("noise_refiner", "context_refiner", "layers"):
    for i, b in enumerate(getattr(net, group)):
        for part in ("to_q", "to_k", "to_v"): watch(getattr(b.attention, part), f"{group}.{i}.{part}", True)
        watch(b.attention.to_out[0], f"{group}.{i}.to_out", True)
        watch(b.feed_forward, f"{group}.{i}.ff", True)
        for part in ("w1", "w3"): watch(getattr(b.feed_forward, part), f"{group}.{i}.{part}", True)
watch(vae.decoder.conv_in, "cin")
watch(vae.decoder.mid_block, "mid")
for i, block in enumerate(vae.decoder.up_blocks): watch(block, f"up{i}")

# The model's own schedule: evenly spaced, then shifted by 3.
levels = [3 * s / (1 + 2 * s) for s in (1 - i / 8 for i in range(8))] + [0.0]
np.array(levels, dtype=np.float32).tofile(f"{out}/sig.bin")
for name, w, h, steps in (("odd", 496, 400, 1), ("512", 512, 512, 8), ("1024", 1024, 1024, 8)):
    if exact and name == "1024": break
    x = ZImageLatentCreator.create_noise(7, h, w)
    save(f"{name}.noise", x)
    for step in range(steps):
        if step == 0 and name != "1024": prefix = name + "."
        flow = net(x=x, timestep=mx.array([1 - levels[step]], dtype=mx.float32), sigmas=None, cap_feats=text)
        mx.eval(flow)
        prefix = None
        save_seen()
        save(f"{name}.n{step}", flow)
        x = x + flow * mx.array(levels[step + 1] - levels[step]).astype(x.dtype)
        mx.eval(x)
    if steps == 1: continue
    save(f"{name}.lat", x)
    if name == "512": prefix = "v."
    picture = vae.decode(ZImageLatentCreator.unpack_latents(x, h, w))
    mx.eval(picture)
    prefix = None
    save_seen()
    save(f"{name}.img", picture)
json.dump(tops, open(f"{out}/tops.json", "w"), indent=1)

# Prompts that are awkward to split, in many scripts.
TEXTS = ["A red fox", "I'll go, you'RE late; it's 2026!", "  two  spaces\n\n and\tlines \r\n end  ", "日本語のテスト、猫が座る。", "emoji 🦊👩‍👩‍👧 sign", "<think>hi</think> <|im_end|> done", "word" * 60]
folder = glob.glob(os.path.expanduser("~/.cache/huggingface/hub/models--Tongyi-MAI--Z-Image-Turbo/snapshots/*/tokenizer"))[0]
t = AutoTokenizer.from_pretrained(folder)
cases = []
for s in TEXTS:
    chat = t.apply_chat_template([{"role": "user", "content": s}], tokenize=False, add_generation_prompt=True, enable_thinking=True)
    cases.append({"text": s, "ids": t(chat)["input_ids"]})
json.dump(cases, open(f"{out}/tokens.json", "w"))
