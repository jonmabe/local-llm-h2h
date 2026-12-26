# Results

`python3 report.py --write` makes this file. Do not edit it by hand.

## Qwen4-35B-A3B on Mac Studio M4 Max, Splash

| Workload | Completed runs | Average decode tok/s | Fastest request tok/s |
|---|---:|---:|---:|
| Prose · lighthouse stories | 3 | **117.5 tok/s** | 120.4 tok/s |
| Code · Python LRU cache | 3 | **293.5 tok/s** | 308.5 tok/s |
| Code · Python SQLite repository | 5 | **286.2 tok/s** | 301.5 tok/s |
| Everyday writing · 600-word essays | 5 | **110.2 tok/s** | 115.3 tok/s |
| Fact-check | 18 | **325.5 tok/s** | 341.6 tok/s |

Setup: UD-Q4_K_M GGUF, Splash 1.9.2, M4 Max 40-core GPU, 64 GB, macOS 27. The GPU was idle at the start. Speed tests only: the accuracy results are in the busy setup. Other programs held much of the RAM, so Splash ran the 8 streams one by one (see the slow first token); the four_at_once value in h2h.json has the same problem. The stream test used --max-context 32K --max-concurrent-requests 8.

## Qwen4-35B-A3B on Mac Studio M4 Max, Splash (busy)

| Workload | Completed runs | Average decode tok/s | Fastest request tok/s |
|---|---:|---:|---:|
| Prose · lighthouse stories | 3 | **77.1 tok/s** | 83.6 tok/s |
| Code · Python LRU cache | 3 | **203.0 tok/s** | 207.5 tok/s |
| Code · Python SQLite repository | 5 | **201.2 tok/s** | 222.1 tok/s |
| Everyday writing · 600-word essays | 5 | **74.4 tok/s** | 84.3 tok/s |
| Fact-check | 18 | **235.1 tok/s** | 259.8 tok/s |

Setup: UD-Q4_K_M GGUF, Splash 1.9.2, M4 Max 40-core GPU, 64 GB, macOS 27. Another job used about half of the GPU, so an idle Mac should be faster.

## Qwen4-35B-A3B on 1× RTX 5090, Basalt

| Workload | Completed runs | Average decode tok/s | Fastest request tok/s |
|---|---:|---:|---:|
| Prose · lighthouse stories | 3 | **432.9 tok/s** | 441.6 tok/s |
| Code · Python LRU cache | 3 | **1,045.7 tok/s** | 1,058.3 tok/s |
| Code · Python SQLite repository | 5 | **1,100.9 tok/s** | 1,110.3 tok/s |
| Everyday writing · 600-word essays | 5 | **425.3 tok/s** | 459.3 tok/s |
| Fact-check | 18 | **1,276.1 tok/s** | 1,396.1 tok/s |

Setup: NVFP4, Basalt 0.11.0, 1× RTX 5090 32 GB, Ryzen 7 9800X3D, WSL2 Ubuntu 24.04. The parallel stream test used --max-running 16 and --max-context 32768.

## Qwen3.6-35B-A3B on 1× RTX 5090, vLLM Qwen 3.6

| Workload | Completed runs | Average decode tok/s | Fastest request tok/s |
|---|---:|---:|---:|
| Prose · lighthouse stories | 3 | **227.9 tok/s** | 228.9 tok/s |
| Code · Python LRU cache | 3 | **248.0 tok/s** | 248.3 tok/s |
| Code · Python SQLite repository | 5 | **248.4 tok/s** | 248.9 tok/s |
| Everyday writing · 600-word essays | 5 | **226.3 tok/s** | 228.5 tok/s |
| Fact-check | 18 | **250.0 tok/s** | 251.5 tok/s |

Setup: NVFP4, vLLM 0.27.1, 1× RTX 5090 32 GB, Ryzen 7 9800X3D, WSL2 Ubuntu 24.04. Baseline from the previous model generation, without speculative decoding. Use --think-style template.

## Qwen4-35B-A3B on 2× RTX 5090, Basalt tensor

| Workload | Completed runs | Average decode tok/s | Fastest request tok/s |
|---|---:|---:|---:|
| Prose · lighthouse stories | 3 | **417.4 tok/s** | 427.7 tok/s |
| Code · Python LRU cache | 3 | **1,009.0 tok/s** | 1,022.5 tok/s |
| Code · Python SQLite repository | 5 | **1,028.4 tok/s** | 1,050.6 tok/s |
| Everyday writing · 600-word essays | 5 | **413.0 tok/s** | 428.9 tok/s |
| Fact-check | 18 | **1,191.8 tok/s** | 1,305.3 tok/s |

Setup: NVFP4, Basalt 0.11.0, 2× RTX 5090 32 GB, Ryzen 7 9800X3D, WSL2 Ubuntu 24.04. One model split across two GPUs.

## Qwen4-35B-A3B on 2× RTX 5090, vLLM FP8

| Workload | Completed runs | Average decode tok/s | Fastest request tok/s |
|---|---:|---:|---:|
| Prose · lighthouse stories | 3 | **115.0 tok/s** | 118.3 tok/s |
| Code · Python LRU cache | 3 | **221.9 tok/s** | 224.3 tok/s |
| Code · Python SQLite repository | 5 | **218.4 tok/s** | 221.8 tok/s |
| Everyday writing · 600-word essays | 5 | **118.1 tok/s** | 123.1 tok/s |
| Fact-check | 18 | **244.3 tok/s** | 261.1 tok/s |

Setup: FP8 weights, NVFP4 KV cache, vLLM 0.36.0, 2× RTX 5090 32 GB, Ryzen 7 9800X3D, WSL2 Ubuntu 24.04. Published results for similar hardware reach about 250 tok/s for one request, so this setup is probably not fully tuned.

## Speed across all setups

| Workload | Mac Studio M4 Max, Splash | Mac Studio M4 Max, Splash (busy) | Basalt PC (reported) | Mac Studio (reported) | 1× RTX 5090, Basalt | 1× RTX 5090, vLLM Qwen 3.6 | 2× RTX 5090, Basalt pool | 2× RTX 5090, Basalt tensor | 2× RTX 5090, vLLM FP8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Prose · lighthouse stories | 117.5 tok/s | 77.1 tok/s | – | 189.4 tok/s | **432.9 tok/s** | 227.9 tok/s | – | 417.4 tok/s | 115.0 tok/s |
| Code · Python LRU cache | 293.5 tok/s | 203.0 tok/s | – | 412.1 tok/s | **1,045.7 tok/s** | 248.0 tok/s | – | 1,009.0 tok/s | 221.9 tok/s |
| Code · Python SQLite repository | 286.2 tok/s | 201.2 tok/s | – | 489.4 tok/s | **1,100.9 tok/s** | 248.4 tok/s | – | 1,028.4 tok/s | 218.4 tok/s |
| Everyday writing · 600-word essays | 110.2 tok/s | 74.4 tok/s | 200 tok/s | – | **425.3 tok/s** | 226.3 tok/s | – | 413.0 tok/s | 118.1 tok/s |
| Fact-check (median) | 325.2 tok/s | 233.4 tok/s | 314 tok/s | – | **1,257.3 tok/s** | 249.9 tok/s | – | 1,194.3 tok/s | 245.2 tok/s |

## Parallel streams

Each cell: combined speed · speed of one stream · slowest first token.

| Streams | Mac Studio M4 Max, Splash | Mac Studio (reported) | 1× RTX 5090, Basalt | 1× RTX 5090, vLLM Qwen 3.6 | 2× RTX 5090, Basalt pool | 2× RTX 5090, vLLM FP8 |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 114.1 tok/s · 114.8 tok/s · 55 ms | – | **423.6 tok/s** · 437.0 tok/s · 68 ms | 226.2 tok/s | 386.7 tok/s | 118.1 tok/s |
| 2 | 181.9 tok/s · 97.2 tok/s · 177 ms | 279.8 tok/s · 144.2 tok/s · 50 ms | **676.2 tok/s** · 354.4 tok/s · 107 ms | – | – | – |
| 4 | 275.7 tok/s · 71.5 tok/s · 192 ms | 503.0 tok/s · 129.6 tok/s · 60 ms | **1,070.6 tok/s** · 280.2 tok/s · 98 ms | 642.7 tok/s | 995.8 tok/s | 369.0 tok/s |
| 8 | 117.7 tok/s · 117.8 tok/s · 47,884 ms | 728.4 tok/s · 95.4 tok/s · 80 ms | 1,496.9 tok/s · 201.8 tok/s · 146 ms | 733.4 tok/s | **1,616.4 tok/s** | 656.0 tok/s |
| 16 | – | – | 2,167.0 tok/s · 144.6 tok/s · 195 ms | 1,968.5 tok/s | **2,342.4 tok/s** | 1,007.2 tok/s |

## Accuracy across all setups

| Test | Mac Studio M4 Max, Splash | Mac Studio M4 Max, Splash (busy) | Basalt PC (reported) | Mac Studio (reported) | 1× RTX 5090, Basalt | 1× RTX 5090, vLLM Qwen 3.6 | 2× RTX 5090, Basalt pool | 2× RTX 5090, Basalt tensor | 2× RTX 5090, vLLM FP8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Vendor log, no thinking | – | 48/50 | 44/50 | – | 47/50 | 38/50 | – | 47/50 | 50/50 |
| Vendor log, thinking | – | 30/30 | 30/30 | – | 29/30 | 30/30 | – | 30/30 | 30/30 |
| Email sorting | – | 160/160 | 160/160 | – | 160/160 | 160/160 | – | 160/160 | 160/160 |
| Long document | – | 36/36 | 36/36 | – | 36/36 | 36/36 | – | 36/36 | 36/36 |
| Exact instructions | – | 8/10 | 9/10 | – | 10/10 | 8/10 | – | 9/10 | 9/10 |
| Math, thinking | – | 12/12 | 12/12 | – | 12/12 | 11/12 | – | 12/12 | 12/12 |
| Quality · tool calls | – | – | – | – | 98/100 | – | – | – | 98/100 |
| Quality · code | – | – | – | – | 49/60 | – | – | – | 54/60 |
| Quality · long logs | – | – | – | – | 87/100 | – | – | – | 89/100 |
| Quality · 50k docs | – | – | – | – | 40/40 | – | – | – | 39/40 |

A dash means that nobody ran or reported that test. Setups marked "reported" used their own prompts, so they are only a rough comparison. Small score differences can be chance: use `quality.py --compare`.
