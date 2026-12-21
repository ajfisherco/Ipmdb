from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

here = Path(__file__).resolve().parent
root = here / 'root'
with ZipFile('ipmdb-local-test-only.zip', 'w', ZIP_DEFLATED) as archive:
    for route in ('login', 'lock', 'discover', 'ledger'):
        name = route + '/index.php'
        archive.write(root / name, name)
    for name in ('login/journey.php', 'login/workspace.css'):
        archive.write(root / name, name)
    archive.write(here.parent / 'ipmdb/includes/security.php', 'login/security.php')
    archive.write(here / 'ROLLBACK.md', 'ROLLBACK.md')
