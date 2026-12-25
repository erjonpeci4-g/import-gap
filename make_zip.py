"""Builds dist/import-gap.zip: the page and its ready-made data. The pipeline stays in the repo."""
import zipfile
from pathlib import Path

HERE = Path(__file__).parent
out = HERE / 'dist' / 'import-gap.zip'
out.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for f in ('start.py', 'serve.py', 'README.md', 'app/page.html', 'app/data.json'):
        z.write(HERE / f, f'import-gap/{f}')
print(out, f'{out.stat().st_size / 2**20:.2f} MB')
