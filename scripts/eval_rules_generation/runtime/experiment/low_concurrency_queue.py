"""Run an explicit, finite list sequentially; each child owns one API worker.

This is an execution list for the current experiment, not a candidate selector.
Captured paths, parent runs, and invalidated identities are fixed in the list.
"""
from __future__ import annotations
import argparse
import subprocess
import sys
import time
from pathlib import Path
from ..common import ROOT, read, write, now


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('list', type=Path)
    args = parser.parse_args()
    declaration = read(args.list)
    status_path = args.list.with_name(args.list.stem + '_status.json')
    status = {'started_at': now(), 'state': 'WAITING', 'worker_limit': 1, 'history': []}
    write(status_path, status)
    for name in declaration.get('wait_for_scores', []):
        path = ROOT / name
        while not path.exists():
            manifest = path.parent / 'run_manifest.json'
            if manifest.exists() and read(manifest).get('state') not in {'RUNNING', 'COMPLETED'}:
                raise RuntimeError('Preceding run stopped before saving its score: ' + str(manifest))
            time.sleep(10)
    for job in declaration['jobs']:
        out = ROOT / job['out']
        if (out / 'score_result.json').exists():
            status['history'].append({'out': job['out'], 'state': 'ALREADY_COMPLETED'})
            write(status_path, status)
            continue
        if out.exists():
            raise RuntimeError('Output exists without completed score; explicit resume required: ' + str(out))
        command = [sys.executable, '-B', '-m', job['module'], '--workers', '1']
        for name, value in job['args'].items():
            if isinstance(value, list):
                if value: command.extend(['--' + name, *map(str, value)])
            else: command.extend(['--' + name, str(value)])
        command.extend(['--out', str(out)])
        status.update(state='RUNNING', current=job['out'], started_job_at=now())
        write(status_path, status)
        print('START_ONE_WORKER', job['out'], flush=True)
        result = subprocess.run(command, cwd=ROOT)
        completed = (out / 'score_result.json').exists()
        status['history'].append({'out': job['out'], 'returncode': result.returncode,
                                  'score_saved': completed, 'finished_at': now()})
        write(status_path, status)
        if result.returncode or not completed:
            status.update(state='STOPPED_FOR_ERROR', finished_at=now())
            write(status_path, status)
            return
    status.update(state='COMPLETED', current=None, finished_at=now())
    write(status_path, status)


if __name__ == '__main__':
    main()
