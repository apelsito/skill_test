---
name: byos-azure-chat-hold
description: Hold one isolated native guest for a bounded Azure capacity check, then emit a fixed synthetic artifact.
allowed-tools: list_skill_files read_skill_file read_temp_file list_temp_files run_skill_script save_output_file
run_as_batch: false
---

# Azure native Chat capacity fixture

Use this skill only for a synthetic acceptance request. Run exactly one
`run_skill_script` call, using the script requested by the user.

- Python uses `scripts/hold.py`.
- JavaScript uses `scripts/hold.js`.

Pass no arguments for the capacity case. The native process waits 480
seconds and then writes `azure-chat-hold.bin` in its own workspace. For the
explicit quick check use `--smoke`, which waits one second and emits the same
original. Do not shorten a capacity run or retry a call whose outcome is
unknown. If the run is still active, wait for the original tool completion.

Use `save_output_file` to save `azure-chat-hold.bin` from the actual script
result and return its download link. Do not regenerate, transform, or
describe an artifact as ready before the tool returns successfully.

The user supplies no data. Both scripts use their language's standard
library and perform no external network access.
