# Contributing

Open an issue describing the source type, expected evidence, observed result, and relevant logs with tokens and personal data removed. For changes, keep extraction, analysis, and tutorial execution separate. Preserve transcript provenance and coverage limits, keep external media out of commits, and update the README when a command or dependency changes.

Run `python -m unittest discover -s scripts -p test_*.py` before proposing a code change. Add a focused regression case when fixing a concrete failure. Keep the upstream license notices in `licenses/`.
