# llm-bench

Tiny toolkit to **(1) estimate GPU memory** for an LLM and **(2) benchmark TTFT / TPOT / throughput**
of any Ollama or OpenAI-compatible server (vLLM, llama.cpp, KServe). Python standard library only.

## Quick start
```bash
# 1. Will it fit? (weights + KV cache + overhead)
python3 vram_calc.py --model 8B --dtype fp16 --ctx 8192 --users 10 --gpu L4

# 2. How fast is it? (needs a running server, e.g. Ollama on :11434)
make bench MODEL=llama3.2:1b CONC=1,2,4 HW="my laptop, CPU only"
make bench API=openai URL=http://localhost:8000 MODEL=<name>   # vLLM / llama.cpp
```
Add `--unique-prompt` so the server's prefix cache can't hide prefill time (otherwise repeated identical prompts show a tiny TTFT).
Every run saves raw per-request data + setup to `results/run-<time>.json`.

## Results (Colab CPU, 2 vCPU, llama3.2:1b Q4, Ollama default)
| Concurrency | TTFT p50 | TTFT max | TPOT p50 | System tok/s |
|---|---|---|---|---|
| 1 | 0.2 s | 0.2 s | 165 ms | 6.1 |
| 2 | 0.16 s | 21 s | 165 ms | 6.1 |
| 4 | 21 s | 63 s | 163 ms | 6.1 |

Full tables and notes: [RESULTS.md](RESULTS.md)

## Learnings
- **Long prompt raises TTFT, not TPOT:** 34 ➜ 578 prompt tokens took TTFT 0.16 ➜ 28.6 s, TPOT stayed ~170 ms (prefill vs decode).
- **Cold start is a separate cost:** first call TTFT 5.2 s, of which 3.4 s was model load; warm TTFT 0.16 s.
- **More concurrency ≠ more throughput by default:** Ollama served one request at a time, so throughput stayed 6.1 tok/s and the extra requests just queued (TTFT tail 0.2 ➜ 63 s).
- **Decode is memory-bandwidth-bound:** same model, laptop ~30 tok/s vs Colab CPU ~6 tok/s.
- **Report percentiles, not averages:** ITL p99 was 2× p50.

## Limitations
CPU only, 1B model, 8 requests per level: patterns are general, absolute numbers are not production numbers.
