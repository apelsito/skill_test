---
name: byos-offline-acceptance-python
description: Generate a fixed synthetic JSON original to qualify BYOS offline Python dependencies.
allowed-tools: list_skill_files read_skill_file run_skill_script save_output_file
run_as_batch: false
---

# Offline JSON acceptance

Format the fixed count with humanize. The payload is fixed synthetic data. This skill takes no user data.

Call `run_skill_script` once with `script_rel_path="scripts/emit.py"` and
`script_args=["--output", "result.json"]`. On success, use `save_output_file`
to save `result.json` and include its download link. Preserve the emitted bytes.
If the script fails, report the failure and omit the download link.
