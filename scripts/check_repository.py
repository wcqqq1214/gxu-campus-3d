"""Git entry points for development commits and published assets."""

import re
import shutil
import subprocess
import sys
from pathlib import Path


def git(*args):
    return subprocess.check_output(['git', *args]).decode('utf-8', 'surrogateescape')


def check_message(message):
    title, *body = message.splitlines() or ['']
    chinese = r'[\u3400-\u9fff]'
    if not re.fullmatch(r'[a-z]+: .+', title) or not re.search(chinese, title):
        raise ValueError('提交标题应为 type: 中文描述')
    paragraphs = '\n'.join(line for line in body if not line.startswith('#')).strip()
    for paragraph in re.split(r'\n\s*\n', paragraphs):
        if (
            paragraph
            and not re.search(chinese, paragraph)
            and not all(
                re.fullmatch(r'[\w-]+: .+', line) for line in paragraph.splitlines()
            )
        ):
            raise ValueError('提交正文请使用中文，Git trailers 可保留原文')


def check_paths(paths):
    if any(p.split('/')[0] in {'work', 'output', 'outputs'} for p in paths):
        raise ValueError('本地产物请留在未跟踪的 work/ 中')
    if any(p.startswith('public/models/') and p.endswith('.glb') for p in paths):
        if 'public/data/models.json' not in paths:
            raise ValueError('发布 GLB 时须在同一提交更新 public/data/models.json')


def dev_branch():
    if git('branch', '--show-current').strip() != 'dev':
        raise ValueError('开发分支应为 dev')


def install():
    root = Path(git('rev-parse', '--show-toplevel').strip())
    target = (
        Path(git('rev-parse', '--path-format=absolute', '--git-common-dir').strip())
        / 'campus-hooks'
    )
    active = Path(
        git('rev-parse', '--path-format=absolute', '--git-path', 'hooks').strip()
    )
    if (
        active != target
        and active.is_dir()
        and any(
            file.is_file() and not file.name.endswith('.sample')
            for file in active.iterdir()
        )
    ):
        raise ValueError(f'已有 Git 钩子，请先整合：{active}')
    target.mkdir(exist_ok=True)
    shutil.copy2(root / 'scripts/check_repository.py', target)
    for hook in (root / '.githooks').iterdir():
        shutil.copy2(hook, target)
    git('config', '--local', 'core.hooksPath', str(target))


def main(action, *args):
    if action == 'install':
        install()
    elif action == 'staged':
        dev_branch()
        check_paths(
            git('diff', '--cached', '--no-renames', '--name-only', '-z').split('\0')
        )
    elif action == 'message':
        check_message(Path(args[0]).read_text())
    elif action == 'push':
        dev_branch()
        for line in sys.stdin:
            local, _, remote, _ = line.split()
            if local == 'HEAD':
                local = git('symbolic-ref', 'HEAD').strip()
            if (args[0], local, remote) != (
                'origin',
                'refs/heads/dev',
                'refs/heads/dev',
            ):
                raise ValueError('开发提交只推送到 origin/dev')
    elif action == 'range':
        for revision in git('rev-list', *args).splitlines():
            check_message(git('show', '-s', '--format=%B', revision))
            check_paths(
                git(
                    'diff-tree',
                    '--root',
                    '--first-parent',
                    '-m',
                    '--no-commit-id',
                    '--no-renames',
                    '--name-only',
                    '-r',
                    '-z',
                    revision,
                ).split('\0')
            )
    else:
        raise ValueError(f'未知检查 {action}')


if __name__ == '__main__':
    try:
        main(*sys.argv[1:])
    except ValueError as error:
        sys.exit(str(error))
