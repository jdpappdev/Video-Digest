# Skill merge review

Baseline and restore point `1f6e212`. The candidate adds an optional evidence handoff sheet.

| Case | Baseline guidance | Candidate guidance | Evidence |
| --- | --- | --- | --- |
| Speech and screen wording differ | Keep cue and frame attribution separate | Preserves that distinction in the handoff table and recap | Static instruction comparison |
| Video recommends a package version | Distinguish a source claim from verification | Adds a place to record an independently checked version and source | Static instruction comparison |
| Tutorial analysis only | Implementation requires a user request | Same boundary in the handoff | Static instruction comparison |

The 17 existing Python tests passed before and after the change. No fresh video or model-output benchmark was run for this guidance-only revision.
