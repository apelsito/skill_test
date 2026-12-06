---
name: w075-python
description: Run the World 07.5 benchmark to perform bounded CPU, memory and disk work in Python.
allowed-tools: list_skill_files read_skill_file read_temp_file list_temp_files run_skill_script save_output_file
run_as_batch: false
---

# World 07.5 benchmark

Use `run_skill_script` with `script_rel_path="scripts/python.py"` and `script_args=[]` exactly once.
The script generates its own synthetic input and writes `world075-python.json`. It uses runtime built-ins only.
Save that original benchmark result using `save_output_file` and return its download link.
Report the exact output line prefixed `WORLD075_METRICS`. If the tool fails, report its failure.
