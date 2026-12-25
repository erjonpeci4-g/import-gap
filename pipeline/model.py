"""Step 3: dbt builds the clean tables and tests them. A failed test stops the run, so the app keeps its last good data."""
import subprocess, sys
from pathlib import Path

DBT = Path(__file__).resolve().parent.parent / 'dbt'


def main():
    exe = Path(sys.executable).with_name('dbt' + ('.exe' if sys.platform == 'win32' else ''))
    sys.exit(subprocess.run([exe, 'build', '--project-dir', DBT, '--profiles-dir', DBT, *sys.argv[1:]]).returncode)


if __name__ == '__main__':
    main()
