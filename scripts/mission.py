"""Create a resumable tutorial implementation record; does not execute tutorial code."""
import argparse
import datetime
import json
import re
import secrets
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--title', required=True)
    parser.add_argument('--target', required=True, type=Path)
    parser.add_argument('--digest', required=True, type=Path)
    args = parser.parse_args()
    target = args.target.resolve()
    digest = args.digest.resolve()
    if not digest.is_file():
        parser.error('Digest file not found. Analyze the video first or supply the existing digest path.')
    if target.exists() and not target.is_dir():
        parser.error('Target must be a project directory.')
    title = ' '.join(args.title.split())
    if not title:
        parser.error('Title must contain text.')
    slug = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')[:60] or 'tutorial'
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    root = Path(__file__).resolve().parents[1]
    folder = root / 'outputs' / 'missions' / f'{stamp}-{slug}-{secrets.token_hex(3)}'
    folder.mkdir(parents=True, exist_ok=False)
    record = {'title': title, 'target': str(target), 'digest': str(digest), 'state': 'prepared',
              'created_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'note': 'Scaffold only. Codex must inspect prerequisites, implement and verify.'}
    (folder / 'source.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
    content = f'''# {title}

Status: prepared — implementation has not started.

Target project: {target}
Digest: {digest}

## Outcome and completion checks

Codex: derive the intended result from the user's request. Record observable checks before implementation.

## Evidence and adaptation

Record source timestamps, coverage limits, relevant official documentation, and material changes to the tutorial's approach.

## Components

| Component | Present / missing / unknown | Evidence or user action needed |
| --- | --- | --- |

Ask only for components that actually block the mission. Note why each is needed,
how to provide or connect it, and which step is blocked. Exclude secret values.

## Implementation steps

Record ordered steps and their status: pending, done, waiting, or failed.

| Step / source timestamp | Depends on | Intended result | Status | Evidence |
| --- | --- | --- | --- | --- |

For API steps, record method, endpoint, expected response, and validated values
captured for later steps. Failed prerequisites block dependent steps only.

## Recovery and action receipts

| Consequential change | Prior state / backup | Action receipt | Safe to repeat? | Recovery |
| --- | --- | --- | --- | --- |

Inspect current state before retries. Do not repeat external creation or sending
merely because a previous session ended. Routine file edits need no extra checkpoint.

## Verification

Record each check, actual outcome, and evidence. Unrun checks stay unverified.

## Resume

Record the next action and specific blockers. Keep credentials and secret values out of this file.

- Last verified step and evidence:
- Next concrete action:
- Missing component and blocked step:
- Current-state check before continuing:
- Normal run command:
- Recovery command, if relevant:

Update this file as the authoritative working status. source.json records the
initial creation metadata, not live completion state.
'''
    (folder / 'mission.md').write_text(content, encoding='utf-8')
    print(folder / 'mission.md')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
