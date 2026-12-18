#!/usr/bin/env python3
"""bench.py : streaming LLM benchmark (TTFT, TPOT, throughput, p50/p95).

Works with Ollama (/api/generate) and any OpenAI-compatible server
(/v1/chat/completions: vLLM, llama.cpp server, KServe, ...).
Standard library only, no pip install needed.
"""
import argparse, json, math, os, threading, time, urllib.request
from datetime import datetime


def pct(xs, p):
    """Nearest-rank percentile: p95 = value below which 95% of samples fall."""
    xs = sorted(x for x in xs if not math.isnan(x))
    if not xs:
        return float("nan")
    return xs[max(0, math.ceil(p / 100 * len(xs)) - 1)]


def build_request(args, prompt):
    if args.api == "ollama":
        url = args.url.rstrip("/") + "/api/generate"
        body = {"model": args.model, "prompt": prompt, "stream": True,
                "options": {"num_predict": args.max_tokens, "temperature": 0}}
    else:  # openai-compatible
        url = args.url.rstrip("/") + "/v1/chat/completions"
        body = {"model": args.model, "stream": True, "temperature": 0,
                "max_tokens": args.max_tokens,
                "messages": [{"role": "user", "content": prompt}]}
    return urllib.request.Request(url, data=json.dumps(body).encode(),
                                  headers={"Content-Type": "application/json"})


def got_token(args, line):
    """Return True if this streamed line carries a new token."""
    line = line.decode().strip()
    if not line:
        return False
    if args.api == "openai":
        if not line.startswith("data:") or line.endswith("[DONE]"):
            return False
        chunk = json.loads(line[5:])
        choices = chunk.get("choices") or [{}]
        return bool(choices[0].get("delta", {}).get("content"))
    return bool(json.loads(line).get("response"))


def one_request(args, prompt, out):
    if args.unique_prompt:   # new prefix every request ➜ server's prefix/KV cache can't reuse old work
        prompt = f"[request {time.time_ns()}]\n" + prompt
    t0 = time.perf_counter()
    stamps = []
    try:
        with urllib.request.urlopen(build_request(args, prompt), timeout=600) as resp:
            for line in resp:
                if got_token(args, line):
                    stamps.append(time.perf_counter())
        err = None
    except Exception as e:  # keep going, record the failure
        err = str(e)
    t_end = time.perf_counter()
    n = len(stamps)
    out.append({
        "ttft": stamps[0] - t0 if n else float("nan"),
        "tpot": (stamps[-1] - stamps[0]) / (n - 1) if n > 1 else float("nan"),
        "e2e": t_end - t0, "tokens": n, "error": err,
    })


def run_level(args, prompt, conc):
    """Send args.requests requests, at most `conc` in flight at once."""
    rows, lock, todo = [], threading.Lock(), [args.requests]

    def worker():
        while True:
            with lock:
                if todo[0] == 0:
                    return
                todo[0] -= 1
            one_request(args, prompt, rows)

    t0 = time.perf_counter()
    threads = [threading.Thread(target=worker) for _ in range(conc)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    wall = time.perf_counter() - t0
    ok = [r for r in rows if not r["error"]]
    if len(ok) < len(rows):
        first_err = next(r["error"] for r in rows if r["error"])
        print(f"  ! {len(rows) - len(ok)} request(s) failed, first error: {first_err}")

    def ms(key, p, nd=0):
        v = pct([r[key] * 1000 for r in ok], p)
        return None if math.isnan(v) else round(v, nd or None)
    return {
        "concurrency": conc, "requests": len(rows), "errors": len(rows) - len(ok),
        "wall_s": round(wall, 2),
        "system_tok_s": round(sum(r["tokens"] for r in ok) / wall, 2),
        "ttft_p50_ms": ms("ttft", 50), "ttft_p95_ms": ms("ttft", 95),
        "tpot_p50_ms": ms("tpot", 50, 1), "tpot_p95_ms": ms("tpot", 95, 1),
        "raw": rows,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", default="http://localhost:11434")
    ap.add_argument("--api", choices=["ollama", "openai"], default="ollama")
    ap.add_argument("--model", default="llama3.2:1b")
    ap.add_argument("--prompt-file", default="prompts/short.txt")
    ap.add_argument("--max-tokens", type=int, default=128)
    ap.add_argument("--concurrency", default="1",
                    help="one level or a list, e.g. 1,2,4")
    ap.add_argument("--requests", type=int, default=8, help="requests per level")
    ap.add_argument("--warmup", type=int, default=1, help="requests not counted")
    ap.add_argument("--unique-prompt", action="store_true",
                    help="add a unique prefix to each prompt so prefix caching can't hide prefill")
    ap.add_argument("--hardware", default="unknown", help="e.g. 'laptop i5 16GB CPU'")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    prompt = open(args.prompt_file).read()
    print(f"warm-up: {args.warmup} request(s), not counted")
    for _ in range(args.warmup):
        w = []
        one_request(args, prompt, w)
        if w[0]["error"]:
            print(f"  ! warm-up failed: {w[0]['error']}")
            print(f"    Is the server running at {args.url} and is model '{args.model}' pulled?")

    levels = []
    print(f"\n{'conc':>4} | {'TTFT p50':>9} | {'TTFT p95':>9} | {'TPOT p50':>9} | {'tok/s':>6} | err")
    for c in [int(x) for x in args.concurrency.split(",")]:
        r = run_level(args, prompt, c)
        levels.append(r)
        f = lambda v: "-" if v is None else v
        print(f"{c:>4} | {f(r['ttft_p50_ms']):>7} ms | {f(r['ttft_p95_ms']):>7} ms | "
              f"{f(r['tpot_p50_ms']):>6} ms | {r['system_tok_s']:>6} | {r['errors']}")

    out = args.out or f"results/run-{datetime.now():%Y%m%d-%H%M%S}.json"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    setup = {k: v for k, v in vars(args).items() if k != "out"}
    with open(out, "w") as f:
        json.dump({"setup": setup, "levels": levels}, f, indent=2)
    print(f"\nraw data saved: {out}")


if __name__ == "__main__":
    main()
