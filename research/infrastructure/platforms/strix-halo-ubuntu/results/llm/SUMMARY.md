| Model file | Method | Size GiB | pp512 t/s | tg128 t/s | pp @4k ctx t/s | tg @4k ctx t/s | Peak GPU mem Δ GiB | Avg / max W | Max °C |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| gemma-4-26B-A4B-it-qat-UD-Q4_K_XL.gguf | bench | 13.3 | 442.5 ± 7.5 | 52.3 ± 3.2 | 438.0 ± 8.4 | 45.3 ± 2.1 | 14.4 | 103.8 / 129.0 | 85.0 |
| gemma-4-31B-it-Q4_K_M.gguf | bench | 17.1 | 275.0 ± 1.9 | 9.8 ± 0.0 | 239.8 ± 0.7 | 9.0 ± 0.0 | 19.54 | 107.3 / 129.1 | 91.0 |
| GLM-4.7-Flash-Q6_K.gguf | bench | 23.0 | 566.6 ± 97.5 | 38.2 ± 1.2 | 388.0 ± 1.9 | 37.2 ± 1.8 | 23.67 | 103.4 / 129.1 | 88.0 |
| gpt-oss-20b-Q4_K_M.gguf | bench | 10.8 | 490.7 ± 7.5 | 66.1 ± 2.3 | 473.0 ± 7.0 | 64.6 ± 1.8 | 11.17 | 104.7 / 129.1 | 80.0 |
| Llama-3.2-3B-Instruct-Q4_K_M.gguf | bench | 1.9 | 2390.6 ± 13.1 | 70.9 ± 1.3 | 1532.6 ± 7.7 | 54.9 ± 0.5 | 2.88 | 116.4 / 129.1 | 76.0 |
| Qwen3-30B-A3B-Instruct-2507-Q4_K_M.gguf | bench | 17.3 | 1010.2 ± 18.7 | 56.8 ± 2.7 | 698.0 ± 7.1 | 50.5 ± 1.7 | 18.11 | 99.6 / 129.1 | 89.0 |
| Qwen3-30B-A3B-Instruct-2507-Q4_K_M.gguf | server | — | 979.3 ± 7.5 | 58.5 ± 3.2 | 1066.2 ± 16.7† | 53.1 ± 0.4 | 18.24 | 100.8 / 129.0 | 88.0 |
| Qwen3-Next-80B-A3B-Thinking-Q4_K_M.gguf | bench | — | failed | failed | failed | failed | 45.36 | 60.4 / 82.0 | 61.0 |
| Qwen3-Next-80B-A3B-Thinking-Q4_K_M.gguf | server | — | 866.6 ± 4.9 | 42.9 ± 2.4 | 1034.4 ± 9.5† | 41.4 ± 1.8 | 45.65 | 87.7 / 128.0 | 86.0 |
| Qwen3.6-27B-Q4_K_M.gguf | server | — | 330.9 ± 9.5 | 11.8 ± 0.1 | 358.2 ± 0.7† | 11.6 ± 0.1 | 16.44 | 106.6 / 129.1 | 88.0 |
| Qwen3.6-35B-A3B-UD-Q4_K_M.gguf | server | — | 845.7 ± 8.6 | 43.2 ± 1.2 | 936.7 ± 17.4† | 43.7 ± 1.6 | 20.71 | 92.8 / 129.0 | 77.0 |
| Qwen3.8-27B-UD-Q4_K_M.gguf | server | — | 191.5 ± 6.2 | 12.0 ± 0.1 | 201.8 ± 0.5† | 11.8 ± 0.0 | 15.52 | 107.3 / 129.1 | 88.0 |

† server method: throughput of processing a 4096-token prompt from empty context (llama-bench instead measures 512 new tokens on top of a 4096-token context).
