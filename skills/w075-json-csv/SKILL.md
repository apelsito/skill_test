---
name: w075-json-csv
description: Run the World 07.5 benchmark to aggregate synthetic JSON transactions into CSV.
allowed-tools: list_skill_files read_skill_file read_temp_file list_temp_files run_skill_script save_output_file
run_as_batch: false
---

# World 07.5 benchmark

Use `run_skill_script` with `script_rel_path="scripts/transform.py"` and `script_args=[]` exactly once.
The script generates its own synthetic input and writes `world075-json-csv.csv`. No input file or package installation is needed.
On success use `save_output_file` for that original artifact and return its download link.
Report the exact emitted JSON timing line. If the tool reports a failure, report it.
