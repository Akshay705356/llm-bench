# Results

## Setup
| Item | Value |
|---|---|
| Hardware | Google Colab CPU (2 vCPU), no GPU |
| Server | Ollama (default, OLLAMA_NUM_PARALLEL=1) |
| Model | llama3.2:1b (Q4) |
| Output length | 128 tokens, temperature 0 |
| Date | 17 Dec 2026 |

## Single request
| Test | TTFT | TPOT | E2E | Notes |
|---|---|---|---|---|
| Cold (first call) | 5.2 s | 161 ms | 25.7 s | load 3.41 s + prefill 1.78 s |
| Warm, short prompt (34 tok) | 0.16 s | 171 ms | 21.9 s | |
| Warm, long prompt (578 tok) | 28.6 s | 173 ms | 35.0 s | prefill ≈ 20 tok/s on CPU |
| Warm, long answer (199 tok) | 0.73 s | 167 ms | 34.0 s | only E2E grows |

Check: E2E ≈ TTFT + TPOT × (N − 1) = 5.2 + 0.161 × 127 ≈ 25.7 s ✅

## Concurrency
| Concurrency | Wall | System tok/s | TTFT p50 / max | TPOT |
|---|---|---|---|---|
| 1 | 21 s | 6.1 | 0.2 s / 0.2 s | 165 ms |
| 2 | 42 s | 6.1 | 0.16 s / 21 s | 165 ms |
| 4 | 84 s | 6.1 | 21 s / 63 s | 163 ms |

**Goodput** (SLO: TTFT < 1 s): conc 1 = 1/1, conc 2 = 1/2, conc 4 = 1/4. Throughput flat, goodput falls.

## Laptop run (to fill)
{
  "setup": {
    "url": "http://localhost:11434",
    "api": "ollama",
    "model": "llama3.2:1b",
    "prompt_file": "prompts/long.txt",
    "max_tokens": 128,
    "concurrency": "4",
    "requests": 12,
    "warmup": 1,
    "unique_prompt": true,
    "hardware": "laptop 16GB CPU, NUM_PARALLEL=4"
  },
  "levels": [
    {
      "concurrency": 4,
      "requests": 12,
      "errors": 0,
      "wall_s": 48.16,
      "system_tok_s": 3.28,
      "ttft_p50_ms": 11658,
      "ttft_p95_ms": 20751,
      "tpot_p50_ms": 40.1,
      "tpot_p95_ms": 50.9,
      "raw": [
        {
          "ttft": 4.117147099983413,
          "tpot": 0.044999250007094815,
          "e2e": 4.4319785999832675,
          "tokens": 7,
          "error": null
        },
        {
          "ttft": 4.479273499979172,
          "tpot": 0.04363433157988383,
          "e2e": 5.354472799983341,
          "tokens": 20,
          "error": null
        },
        {
          "ttft": 5.39750829996774,
          "tpot": 0.0421010315798125,
          "e2e": 6.245351899997331,
          "tokens": 20,
          "error": null
        },
        {
          "ttft": 6.296779200027231,
          "tpot": 0.05093916315634392,
          "e2e": 7.304500300029758,
          "tokens": 20,
          "error": null
        },
        {
          "ttft": 7.657015499949921,
          "tpot": 0.039857866669384144,
          "e2e": 7.936730399960652,
          "tokens": 7,
          "error": null
        },
        {
          "ttft": 11.65764249995118,
          "tpot": 0.03931695000695375,
          "e2e": 11.932603999972343,
          "tokens": 7,
          "error": null
        },
        {
          "ttft": 15.382988299999852,
          "tpot": 0.03909598333605876,
          "e2e": 15.65799059998244,
          "tokens": 7,
          "error": null
        },
        {
          "ttft": 19.54356360004749,
          "tpot": 0.04394163332957154,
          "e2e": 19.84774410002865,
          "tokens": 7,
          "error": null
        },
        {
          "ttft": 19.334750200039707,
          "tpot": 0.0420616842089466,
          "e2e": 20.176543100038543,
          "tokens": 20,
          "error": null
        },
        {
          "ttft": 19.879481999960262,
          "tpot": 0.03762860000521565,
          "e2e": 20.145849299966358,
          "tokens": 7,
          "error": null
        },
        {
          "ttft": 20.042823900002986,
          "tpot": 0.04005673214435644,
          "e2e": 21.204775700054597,
          "tokens": 29,
          "error": null
        },
        {
          "ttft": 20.75079469999764,
          "tpot": 0.03620563333000367,
          "e2e": 21.00559760001488,
          "tokens": 7,
          "error": null
        }
      ]
    }
  ]
}

## Next
- Same tool against llama.cpp / vLLM / KServe (Weeks 3-8) with `--api openai`.
- `OLLAMA_NUM_PARALLEL=4`: does TTFT tail shrink and TPOT grow?
