---
name: w075-web
description: Run the World 07.5 benchmark to build a self-contained frontend report in Node.js.
allowed-tools: list_skill_files read_skill_file read_temp_file list_temp_files run_skill_script save_output_file
run_as_batch: false
---

# World 07.5 benchmark

Use `run_skill_script` with `script_rel_path="scripts/build.js"` and `script_args=[]` exactly once.
The script generates its own synthetic input and writes `world075-report.html`. It uses runtime built-ins only.
Save that original HTML using `save_output_file` and return its download link.
Report the exact output line prefixed `WORLD075_METRICS`. If the tool fails, report its failure.
