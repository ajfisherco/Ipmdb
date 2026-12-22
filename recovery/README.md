# Recovery PR 95

Run from this directory with Python 3.10+.

    python3 build.py /private/path/IPMdb-PR95-source-reference.zip
    TEST_MYSQL_SOCKET=/private/disposable-mariadb.sock PHP=php python3 test.py

The build pins the reviewed DOER transcription by SHA-256. Keep the user-supplied ZIP and generated installation ZIP outside Git. It excludes the reference homepage and preview styles. The builder combines the controller with the workspace and maps the four public entry paths to same-host redirects. The DOER dashboard retains opt-in MI. See ROLLBACK.md for staging requirements.

Run tests only with a disposable local MariaDB instance and the mariadb client on PATH. The socket user must be allowed to create and drop a randomly named test schema and account. The harness uses a loopback PHP server with simulated HTTPS, cookie handling and OpenRouter. No provider requests are made. It creates its own private settings and mock DOER schema in isolation. Test files and SQL fixtures are never copied to the web overlay.

## R03 public landing preview

Run `python3 -B public_pages.py /path/to/private-preview-copy` from recovery/ using a scratch copy of the R02 homepage and its _ipmdb-home-r02 assets. This writes 27 static pages and IPMdb-Landings-R03.zip. Never run the generator in a live root. The ZIP contains only new route folders, with no enclosing overlay directory. Requires the existing R02 assets, clocks and index.html directory support. No account handling, payment processing or database access. Keep separate from the PHP staging overlay because both own the same routes.

Before installation confirm the actual domain mapping and back up the site. Stop on existing route directories, rewrites, symlinks or PHP controllers. Test on a clone first. Extract only into the confirmed clone root containing _ipmdb-home-r02. To roll back move the newly installed folders out and restore the prior backup if needed. Never remove existing folders.

## LOCK Bench

The integrated staging ZIP owns /lock/, /login/, /discover/ and /ledger/. For a combined R02 preview, pass the local R02 preview directory as a second argument to build.py. This includes the branded node pages and About without the static examples for the four application routes. Keep the homepage, R02 assets and DOER stylesheet already in the clone. Use only the integrated ZIP for the working journey.
