---
name: stress-pdf
description: Run the original Anthropic PDF structure extraction and its documented Poppler and Tesseract OCR workflow.
license: Apache-2.0
allowed-tools: Bash run_skill_script save_output_file list_temp_files read_temp_file
run_as_batch: false
---

# Consulting workload benchmark

Run `scripts/stress.sh` exactly once using `--tier light`, `--tier medium`,
or `--tier heavy` as requested. It runs the public workflow in the
operator-provisioned offline image and writes `stress-results.zip`.
Use `save_output_file` for the emitted original ZIP. Return the download
link. If the tool reports an error, report that error without retrying.
