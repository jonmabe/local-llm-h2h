# Local LLM head-to-head

A small benchmark that compares local model servers on speed and accuracy. Friends can run the same tests on
their own machines and compare the results.

- It works with each server that has an OpenAI-compatible `/v1/chat/completions` endpoint.
- It uses only the Python standard library.
- A fixed seed makes all prompts, so each machine gets the same tests.
- Code grades each answer. No model is the judge.

**See [RESULTS.md](RESULTS.md) for the current tables.**

**Pull requests are welcome, also from AI agents.** Add your machine, correct a grader, or improve the method.
Give your agent this repository and tell it to read [AGENTS.md](AGENTS.md).

## Run the eval

Start your model server first. Stop other GPU work, because it makes the speed results too low.

```
git clone https://github.com/jonmabe/local-llm-h2h && cd local-llm-h2h
mkdir -p results/MY-SETUP

# Speed and basic accuracy
python3 h2h.py --base http://127.0.0.1:8080/v1 --model MODEL --out results/MY-SETUP/h2h.json --label "My setup"

# Total speed with 1, 4, 8 and 16 requests at once
python3 conc.py http://127.0.0.1:8080/v1 MODEL results/MY-SETUP/concurrency.json

# Harder quality test, 300 prompts. WARNING: it runs code that the model writes.
python3 quality.py --base http://127.0.0.1:8080/v1 --model MODEL --out results/MY-SETUP/quality.json --label "My setup"

# Compare two setups on the same prompts, with an exact sign test
python3 quality.py --compare results/A/quality.json results/B/quality.json
```

Then copy a `setup.json` from another folder, change its values, and run `python3 report.py`.

| Option | Use |
|---|---|
| `--think-style template` | The server controls thinking with `chat_template_kwargs.enable_thinking`, such as vLLM with Qwen 3.x. For `conc.py`, add `template` as the last word. |
| `--gpu 0` | Record the peak memory of this NVIDIA GPU |
| `--quick` | Three prompts for each test, to check the connection |
| `--speed-only` | Skip most accuracy tests |
| `H2H_API_KEY` | Environment variable for a server that needs a key |

**Safety:** `quality.py` runs Python code from the model. It sets a time limit, and on Linux it blocks the network.
It does not protect your files. Use a container or a spare account.

## What it measures

| Test | Count | What it shows |
|---|---:|---|
| Prose, code, brief | 3–5 each | Decode speed for one request, thinking off |
| Fact-check | 18 | Claims against a short source, and speed on text that repeats the prompt |
| Vendor log | 50 + 30 | Count, sum and lookup in 28 rows, without and with thinking |
| Email sorting | 160 | One of four categories |
| Long document | 36 | One fact in about 19,000 tokens |
| Exact instructions | 10 | Strict format rules |
| Math | 12 | Short problems, with thinking |
| Quality: tool calls | 100 | Correct tool and exact arguments, thinking off |
| Quality: code | 60 | 20 functions, 3 samples each, hidden tests |
| Quality: long logs | 100 | Count and sum in 70 rows |
| Quality: 50k docs | 40 | The corrected value among old and similar values, in about 50,000 tokens |

**Decode speed** is (completion tokens − 1) ÷ (time of the last token − time of the first token).
It does not include the time to read the prompt.

## Known limits

- The samples are small. Use `--compare` before you say that one setup is more accurate.
- The basic accuracy tests are easy, and good models get almost full scores.
- Speculative decoding makes speed depend on the text. Code and repeated text are faster than prose.
- The code tasks are well-known problems, so models know them from training.
- Setups marked "reported" used other prompts.

These limits are good first pull requests.

## License

MIT
