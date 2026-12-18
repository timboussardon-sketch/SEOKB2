"""Reuse local calculations from the same mission when all inputs match."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from evidence import digest


def calculation_key(interpreter, scripts, source, args):
    runtime = subprocess.check_output([str(interpreter), '-c',
        'import sys, importlib.metadata as m; print(sys.version); '
        'print([m.version(n) for n in ("numpy","scipy","scikit-learn","openpyxl")])'], text=True)
    code = {p.name: digest(p) for p in sorted(scripts.iterdir()) if p.is_file() and p.suffix in ('.py', '.mjs')}
    options = [digest(Path(arg)) if isinstance(arg, Path) else arg for arg in args]
    return hashlib.sha256(json.dumps([runtime, code, digest(source), options], sort_keys=True).encode()).hexdigest()


def restore(workspace, key, destination):
    for folder in sorted(workspace.parent.glob('v*')):
        manifest = folder / 'calculation.json'
        candidate = folder / 'analyse'
        if folder == workspace or not manifest.is_file():
            continue
        try:
            data = json.loads(manifest.read_text(encoding='utf-8'))
            expected = data['files']
            if data['key'] != key or not expected or not all(
                Path(name).name == name and digest(candidate / name) == signature
                for name, signature in expected.items()
            ):
                continue
        except (OSError, ValueError, KeyError, TypeError):
            continue
        destination.mkdir()
        for name in expected:
            shutil.copyfile(candidate / name, destination / name)
        return True
    return False


def record(workspace, key, destination):
    hashes = {p.name: digest(p) for p in destination.iterdir() if p.is_file()}
    (workspace / 'calculation.json').write_text(json.dumps({'key': key, 'files': hashes}), encoding='utf-8')
