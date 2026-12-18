#!/usr/bin/env python3
"""vram_calc.py : will this LLM fit on this GPU, and for how many users?

GPU memory = weights + KV cache (per user) + ~10% overhead.
  weights        = params x bytes_per_param
  KV per token   = 2 x layers x kv_heads x head_dim x kv_bytes   (2 = K and V)
  KV total       = KV per token x (users x context)
"""
import argparse

BYTES = {"fp32": 4, "fp16": 2, "bf16": 2, "int8": 1, "fp8": 1, "int4": 0.5}
GPUS = {"T4": 16, "L4": 24, "A10": 24, "A100-40": 40, "A100-80": 80, "H100": 80}
# params (billions), layers, kv_heads, head_dim
MODELS = {"1B": (1.2, 16, 8, 64), "3B": (3.2, 28, 8, 128), "7B": (6.7, 32, 32, 128),
          "8B": (8.0, 32, 8, 128), "13B": (13.0, 40, 40, 128), "70B": (70.6, 80, 8, 128)}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--model", default="8B", choices=MODELS)
    ap.add_argument("--dtype", default="fp16", choices=BYTES)
    ap.add_argument("--kv-dtype", default="fp16", choices=BYTES)
    ap.add_argument("--ctx", type=int, default=8192)
    ap.add_argument("--users", type=int, default=10)
    ap.add_argument("--gpu", default="L4", choices=GPUS)
    ap.add_argument("--util", type=float, default=0.9, help="usable fraction of GPU")
    a = ap.parse_args()

    p, layers, kvh, hd = MODELS[a.model]
    weights = p * BYTES[a.dtype] * 1.10                        # +10% overhead
    kv_tok = 2 * layers * kvh * hd * BYTES[a.kv_dtype]         # bytes
    kv_user = kv_tok * a.ctx / 1e9                             # GB per user
    need = weights + kv_user * a.users
    usable = GPUS[a.gpu] * a.util

    print(f"model {a.model} {a.dtype} | ctx {a.ctx} | users {a.users} | GPU {a.gpu} ({GPUS[a.gpu]} GB)")
    print(f"  weights (+10%) : {weights:6.1f} GB")
    print(f"  KV per token   : {kv_tok/1024:6.0f} KB   -> {kv_user:.2f} GB per user")
    print(f"  total needed   : {need:6.1f} GB   (usable {usable:.1f} GB)")
    if weights > usable:
        print("  RESULT: DOES NOT FIT (weights alone too big) -> quantize or more GPUs")
    else:
        max_users = int((usable - weights) // kv_user)
        verdict = "FITS" if need <= usable else "DOES NOT FIT"
        print(f"  RESULT: {verdict} | max users at this ctx = {max_users}")


if __name__ == "__main__":
    main()
