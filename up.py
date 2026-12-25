"""Starts the whole pipeline with one command (needs Docker): Postgres, Airflow and the first run.

python up.py        start, run once, and keep running every Monday at 05:00 UTC
python up.py stop   stop it; the data stays

Airflow's own page: http://127.0.0.1:8042
"""
import subprocess, sys, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
run = lambda *a, **k: subprocess.run(a, cwd=HERE, **k)

if 'stop' in sys.argv:
    sys.exit(run('docker', 'compose', 'stop').returncode)
(HERE / 'data').mkdir(exist_ok=True)
run('docker', 'compose', 'up', '-d', '--build', 'db', check=True)
for _ in range(60):
    if run('docker', 'exec', 'import-gap-db', 'pg_isready', '-U', 'gap', capture_output=True).returncode == 0:
        break
    time.sleep(2)
time.sleep(3)
run('docker', 'exec', 'import-gap-db', 'createdb', '-U', 'gap', 'airflow', capture_output=True)   # already there after the first time
run('docker', 'compose', 'up', '-d', '--build', check=True)
print('Waiting for Airflow (about a minute)...')
for _ in range(90):
    try:
        if b'"scheduler":{"status":"healthy"' in urllib.request.urlopen('http://127.0.0.1:8042/api/v2/monitor/health', timeout=3).read():
            break
    except OSError:
        pass
    time.sleep(3)
for command in ('unpause', 'trigger'):
    run('docker', 'exec', 'import-gap-airflow', 'airflow', 'dags', command, 'import_gap', check=True, capture_output=True)
print('Running. Watch it at http://127.0.0.1:8042. When it is done, open the app with: python start.py')
