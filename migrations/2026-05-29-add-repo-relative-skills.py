"""
Migration: 2026-05-29 — add repo-relative skills paths to all .wd.json files

What it does:
  1. Removes the `namespace` field from every .wd.json (it is stripped at
     import time by the platform and is misleading to have in a public repo).
  2. Rewrites `skillsDir` values that point into the mediforce monorepo
     (apps/.../plugins/.../skills) to repo-relative paths (e.g. workflow-designer/skills).
  3. Adds a top-level `repo` field to every workflow that uses skills so the
     agent runtime knows which repo + commit to clone skills from at run time.

Why:
  Skills used to live in the mediforce monorepo under apps/.  This made them
  unavailable to installations that don't have the monorepo.  The skills are
  now co-located with the workflow definitions in this repo so any Mediforce
  install can git-clone them at run time.

How to re-run:
  python3 migrations/2026-05-29-add-repo-relative-skills.py

  Pass --commit <sha> to pin to a different skills commit.
  Defaults to the commit that first added the skills directories.
"""

import argparse
import json
from pathlib import Path

DEFAULT_SKILLS_COMMIT = 'a1efd2f1a587b800e24e34b3c3fcdbb74c8d8534'
MEDIFORCE_WORKFLOWS_URL = 'https://github.com/Appsilon/mediforce-workflows'

SKILLS_DIR_MAP = {
    'apps/workflow-designer/plugins/workflow-designer/skills': 'workflow-designer/skills',
    'apps/workflow-designer-2/plugins/workflow-designer-2/skills': 'workflow-designer-2/skills',
    'apps/community-digest/plugins/community-digest/skills': 'community-digest/skills',
    'apps/landing-zone/plugins/landing-zone/skills': 'landing-zone/skills',
    'apps/protocol-to-tfl/plugins/protocol-to-tfl/skills': 'protocol-to-tfl/skills',
    'apps/tealflow/plugins/tealflow/skills': 'tealflow/skills',
}

# Workflow files that have skills and need the repo field injected.
WORKFLOWS_WITH_SKILLS = {
    'workflow-designer/workflow-designer.wd.json',
    'workflow-designer-2/workflow-designer-2.wd.json',
    'community-digest/community-digest.wd.json',
    'community-digest/community-digest-sonnet45.wd.json',
    'tealflow/tealflow.wd.json',
    'landing-zone/landing-zone-CDISCPILOT01.wd.json',
    'protocol-to-tfl/protocol-to-tfl.wd.json',
}


def update_steps(steps: list, path: str) -> bool:
    changed = False
    for step in steps:
        agent = step.get('agent', {})
        if 'skillsDir' in agent:
            old = agent['skillsDir']
            if old in SKILLS_DIR_MAP:
                agent['skillsDir'] = SKILLS_DIR_MAP[old]
                print(f'  [{path}] step {step.get("id", "?")} skillsDir: {old!r} -> {agent["skillsDir"]!r}')
                changed = True
    return changed


def process_file(repo_root: Path, rel_path: str, skills_commit: str) -> None:
    path = repo_root / rel_path
    with open(path) as f:
        data = json.load(f)

    if 'namespace' in data:
        del data['namespace']
        print(f'  [{rel_path}] removed namespace')

    update_steps(data.get('steps', []), rel_path)

    if rel_path in WORKFLOWS_WITH_SKILLS and 'repo' not in data:
        data['repo'] = {'url': MEDIFORCE_WORKFLOWS_URL, 'commit': skills_commit}
        print(f'  [{rel_path}] added repo@{skills_commit[:8]}')

    with open(path, 'w') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write('\n')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--commit', default=DEFAULT_SKILLS_COMMIT, help='Skills commit SHA to pin to')
    parser.add_argument('--repo-root', default=str(Path(__file__).parent.parent), help='Path to mediforce-workflows repo root')
    args = parser.parse_args()

    repo_root = Path(args.repo_root)
    print(f'Updating .wd.json files in {repo_root} (skills commit: {args.commit[:8]})')

    for wd_file in sorted(repo_root.rglob('*.wd.json')):
        rel = str(wd_file.relative_to(repo_root))
        process_file(repo_root, rel, args.commit)

    print('Done.')


if __name__ == '__main__':
    main()
