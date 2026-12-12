# Local Qwen mitigation study

The Sonnet mitigation study resolved 22 to 24 of 24 runs per condition. This experiment uses Qwen2.5-Coder 7B Instruct to test whether flaky feedback changes repair success when the agent has more room to improve. The three paired comparisons are stabilized versus natural tests, natural tests versus a warning, and natural tests versus automatic reruns.

## Design

The Qwen batch uses the 12 tasks, four conditions, two repetitions, and seeded schedule from `configs/cli_pilot.json`. The first pytest command, warning, rerun policy, 20-action limit, 15-minute limit, and independent grader follow the [Sonnet mitigation study](cli_pilot.md). A block contains all four conditions for one task and repetition. The summary uses complete blocks and records incomplete blocks separately. Grading restores the trusted tests and requires the hidden issue check to pass. Each task also has a pre-run grading check on the original bug and its reference fix. The local Docker image ID differs from the archived Sonnet image. All 12 Qwen controls matched the archived reference test identities and grade counts, and all 12 reproduced the expected first-command outcomes.

Inference runs locally through llama.cpp with the cached Q4_K_M GGUF, a 24,576-token context, a 768-token cap per action, and temperature 0.2. The sampling seed varies by task and repetition and is shared across conditions for each action index. The agent sees the same tools in a JSON action format, with conversation history retained up to the local context limit. Comparisons between Qwen conditions use this one scaffold. Cross-study comparisons with Sonnet are descriptive because the model backend, action format, decoding, and execution speed differ.

The smoke batch used one task outside the study. The natural-plus-reruns trajectory completed and returned a usable independent grade. The second smoke trajectory was interrupted before grading so CPU time could go to the main experiment. Smoke results are excluded from the 96-run batch. The batch folder retains model and image provenance, initial feedback, raw responses, executed actions, candidate diffs, and independent grades. The comparison output records task-level wins and ties because repeated runs and tasks from the same project may be correlated.

## Run locally

Start the pinned benchmark image's Docker runtime. Start llama.cpp with the cached GGUF in another terminal from the repository root.

```sh
llama-server \
  -m tmp/local-models/blobs/sha256-60e05f2100071479f596b964f89f510f057ce397ea22f2833a0cfe029bfc2463 \
  --device none --n-gpu-layers 0 --host 127.0.0.1 --port 11435 \
  --ctx-size 24576 --parallel 1 --jinja --alias qwen2.5-coder:7b-instruct-q4_K_M
```

```sh
.venv/bin/python scripts/qwen_study.py qwen-smoke-new --smoke
.venv/bin/python scripts/qwen_study.py qwen-main-01 --validate-only
.venv/bin/python scripts/qwen_study.py qwen-main-01
```

Each invocation verifies the local GGUF digest. Reusing the batch name resumes with matching inputs, keeps completed runs and archives any partial run before retrying it. The main batch summary is refreshed after every completed block in `results/qwen_study/qwen-main-01/summary.json`.
