"""Expose a read-only Kaggle status as safe GitHub Actions annotations.

Some environments can read check annotations but cannot download Actions logs.
Only credential presence, known status names and fixed diagnostic text are emitted.
"""
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
STATUS = re.compile(r'^Export version 1 status: (QUEUED|PENDING|SUBMITTED|CREATING|STARTING|RUNNING|'
                    r'COMPLETE|COMPLETED|ERROR|FAILED|CANCELLED|CANCELED)$', re.M)


def diagnostic(stderr, log):
    """Return fixed strings only; never reflect remote errors or credential values."""
    if 'Unrecognized export status' in stderr:
        return 'RuntimeError: Unrecognized export status; no new export was submitted.'
    if 'Cannot verify the existing export status' in stderr:
        for code in ('401', '403', '404', '429'):
            if re.search(r'\b' + code + r'\b', log):
                return 'Kaggle status request failed with HTTP ' + code + '; status remains unknown.'
        if re.search(r'\b(?:SSLError|SSL_ERROR|ConnectionError|ConnectionResetError|EOF)\b', log, re.I):
            return 'Kaggle status request failed due to a connection or TLS error; status remains unknown.'
        return 'RuntimeError: Cannot verify the existing export status; inspect account access and redacted logs.'
    if 'ModuleNotFoundError' in stderr or 'ImportError' in stderr:
        return 'The Kaggle API client could not be imported; inspect the Actions environment.'
    return 'The read-only status command failed; inspect the Actions log securely.'


def main():
    names = ('KAGGLE_USERNAME', 'KAGGLE_KEY', 'KAGGLE_API_TOKEN', 'HF_TOKEN')
    for name in names:
        presence = 'set' if os.environ.get(name) else 'not set'
        print(f'::notice title=Credential presence::{name}: {presence}', flush=True)
    if not (os.environ.get('KAGGLE_API_TOKEN') or os.environ.get('KAGGLE_KEY')):
        print('::error title=Kaggle status::ValueError: Set KAGGLE_API_TOKEN or legacy KAGGLE_KEY in runner secrets. No training was submitted.')
        return 1
    if not os.environ.get('KAGGLE_USERNAME'):
        print('::error title=Kaggle status::ValueError: Set KAGGLE_USERNAME for dataset/kernel ownership.')
        return 1
    try:
        result = subprocess.run([sys.executable, 'scripts/recover_kaggle_export.py',
                                 '--status-only', '--export-version', '1'],
                                cwd=ROOT, capture_output=True, text=True,
                                encoding='utf-8', errors='replace', timeout=180)
    except subprocess.TimeoutExpired:
        print('::error title=Kaggle status::Read-only status check timed out; no new export was submitted.')
        return 1
    match = STATUS.search(result.stdout)
    if result.returncode or not match:
        path = ROOT / 'kaggle/out/orchestration.log'
        log = path.read_text(encoding='utf-8', errors='replace') if path.is_file() else ''
        print('::error title=Kaggle status::' + diagnostic(result.stderr, log), flush=True)
        return 1
    print('::notice title=Kaggle export version 1::Status: ' + match.group(1), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
