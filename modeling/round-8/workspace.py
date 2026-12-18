"""Round 8 Git layout. The primary checkout holds the untracked evidence."""
from pathlib import Path
import json
import subprocess

HERE = Path(__file__).resolve().parent
CHECKOUT = HERE.parents[1]
PLAN = json.loads((HERE / 'plan.json').read_text())
SLUGS = PLAN['worktrees']


def git(at, *args):
    return subprocess.check_output(['git', '-C', str(at), *args], text=True).strip()


def common(at):
    return Path(git(at, 'rev-parse', '--path-format=absolute', '--git-common-dir')).resolve()


COMMON = common(CHECKOUT)
ROOT = COMMON.parent
BASE = ROOT.parent / (ROOT.name + '-worktrees')


def tree(owner):
    return ROOT if owner == 'master' else BASE / SLUGS[owner]


def branch(owner):
    return 'main' if owner == 'master' else 'codex/r8-' + SLUGS[owner]


def check_tree(owner, at=CHECKOUT):
    dest = tree(owner)
    ref = branch(owner)
    if (at != dest or dest.is_symlink() or not dest.is_dir()
            or Path(git(at, 'rev-parse', '--show-toplevel')).resolve() != dest
            or common(at) != COMMON or git(at, 'branch', '--show-current') != ref):
        raise ValueError(f'Expected {dest} on {ref}. Leave other checkouts alone.')


def setup(create=False):
    check_tree('master')
    if len(set(SLUGS.values())) != len(SLUGS) or BASE.is_symlink():
        raise ValueError('Duplicate worktree or linked base')
    for owner in SLUGS:
        dest, ref = tree(owner), branch(owner)
        if create and not dest.exists():
            if git(ROOT, 'branch', '--list', ref):
                git(ROOT, 'worktree', 'add', str(dest), ref)
            elif git(ROOT, 'branch', '-r', '--list', 'origin/' + ref):
                git(ROOT, 'worktree', 'add', '--track', '-b', ref, str(dest), 'origin/' + ref)
            else:
                git(ROOT, 'worktree', 'add', '-b', ref, str(dest), 'main')
        check_tree(owner, dest)
        print(owner, ref, dest)


if __name__ == '__main__':
    import argparse
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--create', action='store_true', help='Add missing worktrees from main or existing local branches')
    setup(cli.parse_args().create)
