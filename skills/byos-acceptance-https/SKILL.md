---
name: byos-acceptance-https
description: Verify guest HTTPS connectivity with a fixed, public PyPI metadata request.
allowed-tools: list_skill_files read_skill_file run_skill_script save_output_file
run_as_batch: false
---

Run `scripts/fetch.py` once with no arguments. It checks the public package
metadata for pip 24.0 over HTTPS and writes `https-proof.txt` on success.
Save the original file and return its download link.
