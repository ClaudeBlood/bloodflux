"""Saves the numbers of every stage of mflux's FLUX.2 klein 4B, for check.blood to compare with.

Run it with mflux's own Python:  python mflux_dump.py FOLDER
"""
import glob, json, os, sys
import mlx.core as mx, numpy as np
from transformers import AutoTokenizer
from mflux.models.common.config.config import Config
from mflux.models.flux2.variants.txt2img.flux2_klein import Flux2Klein

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
PROMPT = "A red fox sitting in a snowy forest at sunrise, holding a wooden sign that says HELLO BLOOD"

def save(name, a):
    np.array(a.astype(mx.float32)).tofile(f"{out}/{name}.bin")

# Layers whose results are kept while `prefix` is set.
prefix, seen = None, []
def watch(layer, name):
    kind = type(layer)
    if not hasattr(kind, "_plain"):
        kind._plain = kind.__call__
        def call(self, *a, **k):
            result = kind._plain(self, *a, **k)
            if prefix and getattr(self, "_name", None): seen.append((prefix + self._name, result))
            return result
        kind.__call__ = call
    object.__setattr__(layer, "_name", name)

def save_seen():
    for name, r in seen:
        if isinstance(r, (tuple, list)):
            for i, x in enumerate(r):
                if isinstance(x, mx.array): save(f"{name}.{i}", x)
        else: save(name, r)
    seen.clear()

m = Flux2Klein()
net, vae = m.transformer, m.vae
text, text_ids, _, _ = m._encode_prompt_pair(prompt=PROMPT, negative_prompt=" ", guidance=1.0)
save("pe", text)
for i in (0, 1, 4): watch(net.transformer_blocks[i], f"d{i}")
for i in (0, 1, 10, 19): watch(net.single_transformer_blocks[i], f"s{i}")
watch(net.time_guidance_embed, "temb")
watch(vae.decoder.conv_in, "cin")
watch(vae.decoder.mid_block, "mid")
for i, block in enumerate(vae.decoder.up_blocks): watch(block, f"up{i}")

for size in (512, 1024):
    c = Config(model_config=m.model_config, num_inference_steps=4, height=size, width=size, guidance=1.0, scheduler="flow_match_euler_discrete")
    save(f"{size}.sig", c.scheduler.sigmas)
    x, ids, h, w = m._prepare_generation_latents(seed=7, config=c)
    save(f"{size}.noise", x)
    for step in range(4):
        # Compiled layers cannot be watched.
        if size == 512 and step == 0:
            prefix = "512."
            mx.disable_compile()
        flow = m._predict(net)(latents=x, latent_ids=ids, prompt_embeds=text, text_ids=text_ids, negative_prompt_embeds=None, negative_text_ids=None, guidance=1.0, timestep=c.scheduler.timesteps[step])
        mx.eval(flow)
        prefix = None
        mx.enable_compile()
        save_seen()
        save(f"{size}.n{step}", flow)
        x = c.scheduler.step(noise=flow, timestep=step, latents=x, sigmas=c.scheduler.sigmas)
    save(f"{size}.lat", x)
    if size == 512: prefix = "v."
    picture = vae.decode_packed_latents(x.reshape(1, h, w, x.shape[-1]).transpose(0, 3, 1, 2))
    mx.eval(picture)
    prefix = None
    save_seen()
    save(f"{size}.img", picture)

# Prompts that are awkward to split, in many scripts.
TEXTS = ["A red fox", "I'll go, you'RE late; it's 2026!", "  two  spaces\n\n and\tlines \r\n end  ", "Ünïcödé café naïve cafe\u0301", "日本語のテスト、猫が座る。", "हिन्दी में लिखा हुआ संकेत", "ภาษาไทย ทดสอบ", "emoji 🦊👩‍👩‍👧 sign", "x=1.5e-3 && y!=2 // \"quoted\" (parens) [a_b]", "Ⅳ ½ ² ١٢٣ 𝔘𝔫𝔦", "a photo   of    a cat   ", "<think>hi</think> <|im_end|> done", "العربية مرحبا بالعالم", "word" * 60, "한국어 간판 — “quotes” … ok", "\u00a0nbsp\u2003em\u3000wide", "new\nline\n\n\nmany\n", "don't DON'T 'tis 's"]
folder = glob.glob(os.path.expanduser("~/.cache/huggingface/hub/models--black-forest-labs--FLUX.2-klein-4B/snapshots/*/tokenizer"))[0]
t = AutoTokenizer.from_pretrained(folder)
cases = []
for s in TEXTS:
    chat = t.apply_chat_template([{"role": "user", "content": s}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
    cases.append({"text": s, "ids": t(chat)["input_ids"]})
json.dump(cases, open(f"{out}/tokens.json", "w"))
