# Recovery PR 95

Run from this directory with Python 3.10+.

    python3 build.py /private/path/IPMdb-PR95-source-reference.zip
    TEST_MYSQL_SOCKET=/private/disposable-mariadb.sock PHP=php python3 test.py

The build pins the reviewed DOER transcription by SHA-256. Keep the user-supplied ZIP and generated installation ZIP outside Git. It excludes the reference homepage and preview styles. The builder combines the controller with the workspace and maps the four public entry paths to same-host redirects. The DOER dashboard retains opt-in MI. See ROLLBACK.md for staging requirements.

Run tests only with a disposable local MariaDB instance and the mariadb client on PATH. The socket user must be allowed to create and drop a randomly named test schema and account. The harness uses a loopback PHP server with simulated HTTPS, cookie handling and OpenRouter. No provider requests are made. It creates its own private settings and mock DOER schema in isolation. Test files and SQL fixtures are never copied to the web overlay.
