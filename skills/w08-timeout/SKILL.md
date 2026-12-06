---
name: w08-timeout
description: Check a deployed script time limit with a bounded synthetic wait.
allowed-tools: list_skill_files read_skill_file list_temp_files run_skill_script save_output_file
run_as_batch: false
---

# Workspace timeout check

Run `scripts/hold.py` once. When the user asks for the timeout case, use
`--mode timeout --output world08-timeout-proof.bin`. The expected runtime
outcome is timeout and no file. Report the observed outcome without retrying.

For the recovery case in the same Chat, use
`--mode quick --output world08-timeout-proof.bin`. Preserve the emitted original
through `save_output_file` and return the download link.
