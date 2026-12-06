---
name: byos-offline-acceptance-node
description: Generate a fixed synthetic JSON original to qualify BYOS offline npm dependencies.
allowed-tools: list_skill_files read_skill_file run_skill_script save_output_file
run_as_batch: false
---

# Offline npm acceptance

The bundled script verifies the installed `is-number@7.0.0` package using fixed
synthetic values. This skill takes no user data.

Call `run_skill_script` once with `script_rel_path="scripts/emit.cjs"` and
`script_args=["--output", "node-result.json"]`. On success, use
`save_output_file` to save `node-result.json` and include its download link.
Preserve the emitted bytes. If the script fails, report the failure.
