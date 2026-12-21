"""Read-only comparison of a candidate Plesk root with the public homepage."""
from pathlib import Path
from urllib.request import urlopen
import sys
if len(sys.argv) != 2:
    sys.exit("Usage: python3 recovery/check_root.py CANDIDATE_ROOT")

root = Path(sys.argv[1]).resolve(strict=True)
for name in ['index.html', '_ipmdb-home-r02/home.css', '_ipmdb-home-r02/clock.js',
             '_ipmdb-home-r02/ipmdb.webp', '_ipmdb-home-r02/dad.webp']:
    path = root / name
    if not path.is_file() or not path.resolve().is_relative_to(root):
        sys.exit(f'Missing or external file: {name}')
    url = 'https://ipmdb.ai/' + ('' if name == 'index.html' else name)
    with urlopen(url, timeout=15) as response:
        if response.url != url or response.read() != path.read_bytes():
            sys.exit(f'Public content differs: {name}. Stop and inspect.')
    print('Matched', name)
for route in ['login','lock','discover','ledger','nodes','edge','copo','community-governance','sandola','dad','dads']:
    path = root / route
    if path.exists() or path.is_symlink():
        sys.exit(f'Existing path: {route}. Inspect before any overlay.')
print('Content matched. Confirm the domain mapping, index priority and rewrites in Plesk separately.')
