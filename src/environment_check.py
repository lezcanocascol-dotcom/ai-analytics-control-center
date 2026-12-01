"""Check the local runtime and save observed results as JSON."""

import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ('pandas', 'numpy', 'matplotlib', 'scipy', 'openpyxl', 'pytest')
IMPORT_CHECK = '''
import importlib
import json
import sys
from importlib.metadata import version
name = sys.argv[1]
try:
    importlib.import_module(name)
    result = {'status': 'available', 'version': version(name)}
except ModuleNotFoundError as exc:
    result = {'status': 'missing' if exc.name == name else 'broken', 'error': str(exc)}
except Exception as exc:
    result = {'status': 'broken', 'error': f'{type(exc).__name__}: {exc}'}
print(json.dumps(result))
'''


def run_python(*args):
    return subprocess.run([sys.executable, *args], capture_output=True,
                          text=True, timeout=30, cwd=ROOT, check=True)


def check_package(name):
    try:
        return json.loads(run_python('-c', IMPORT_CHECK, name).stdout.splitlines()[-1])
    except (subprocess.SubprocessError, OSError, ValueError, IndexError) as exc:
        return {'status': 'error', 'error': str(exc)}


def check_workspace():
    checks = dict.fromkeys(('read', 'create', 'modify', 'execute_python', 'capture_stdout'), False)
    try:
        checks['read'] = bool(Path(__file__).read_text(encoding='utf-8'))
        with TemporaryDirectory(prefix='.environment-check-', dir=ROOT) as folder:
            probe = Path(folder) / 'probe.py'
            initial = "print('initial')\n"
            updated = "print('workspace-ok')\n"
            probe.write_text(initial, encoding='utf-8')
            checks['create'] = probe.read_text(encoding='utf-8') == initial
            probe.write_text(updated, encoding='utf-8')
            checks['modify'] = probe.read_text(encoding='utf-8') == updated
            process = run_python(str(probe))
            checks['execute_python'] = process.returncode == 0
            checks['capture_stdout'] = process.stdout.strip() == 'workspace-ok'
    except (OSError, subprocess.SubprocessError) as exc:
        checks['error'] = str(exc)
    return checks


def main():
    checks = check_workspace()
    packages = {name: check_package(name) for name in PACKAGES}
    ready = all(value is True for value in checks.values()) and all(
        item['status'] == 'available' for item in packages.values())
    result = {
        'checked_at_utc': datetime.now(timezone.utc).isoformat(),
        'status': 'ready' if ready else 'needs_attention',
        'platform': platform.system(),
        'python': {'version': platform.python_version(), 'executable': sys.executable},
        'working_directory': str(Path.cwd()),
        'project_root': str(ROOT),
        'workspace_checks': checks,
        'packages': packages,
    }
    output = json.dumps(result, indent=2) + '\n'
    (ROOT / 'logs' / 'environment_check.json').write_text(output, encoding='utf-8')
    print(output, end='')
    return 0 if ready else 1


if __name__ == '__main__':
    raise SystemExit(main())
