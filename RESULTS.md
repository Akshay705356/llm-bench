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
| Run (long prompt ~600 tok) | TTFT p50 / p95 | TPOT p50 | Req/s |
|---|---|---|---|
| conc 1, same prompt (prefix cache) | 61 / 89 ms | 44 ms | - |
| conc 1, --unique-prompt | 4.43 / 4.44 s | 40 ms | 0.20 |
| conc 4, same prompt, NUM_PARALLEL=1 | 2.9 / 3.4 s | 42 ms | - |
| conc 4, --unique-prompt, NUM_PARALLEL=4 | 11.7 / 20.8 s | 40 ms | 0.25 |

- Prefix cache hides prefill: 61 ms vs 4.4 s (~73x).
- CPU prefill is compute-bound: NUM_PARALLEL=4 gave ~20% more req/s but p95 TTFT 4.4 ➜ 20.8 s.
## Next
- Same tool against llama.cpp / vLLM / KServe (Weeks 3-8) with `--api openai`.
- `OLLAMA_NUM_PARALLEL=4`: does TTFT tail shrink and TPOT grow?
