# Local test only — never upload this fixture to Plesk

The fixture requires the PHP CLI development server on loopback. Run python3 recovery/build.py and python3 recovery/test.py from the repository root. Tests create disposable accounts and remove the temporary store automatically. Discard any earlier ipmdb-recovery.zip. No production package exists yet.

## Release prerequisites

Search Plesk for _ipmdb-home-r02 and confirm the parent against the IPMdb.ai hosting settings. Do not infer a root from historical paths. Run python3 recovery/check_root.py CANDIDATE_ROOT on a local copy with index.html and the four referenced assets. A byte match cannot distinguish identical copies. Resolve any dynamic index, symlinks, route collisions or rewrites before proceeding.

Use only reviewed staging index.html, bench-home.css, doer/index.php and doer/style.css as integration inputs. Keep them separate from the live homepage. Exclude all private directories, configs, provider files, sessions, secrets, archives and database exports. Preserve DOER registration, session persistence and MI. Neither the administrator app nor disposable accounts may provide production authentication. Verify the original workspace source or confirm reconstruction before release.

## Future overlay rollback plan

1. Back up the clone's complete web root including hidden files, configuration, database and session settings outside the web root. Record the homepage checksum and previous IPMDB_PRIVATE setting. Stop if any archive path exists. Extract outside the site, then copy just login, lock, discover and ledger directly under the clone root. Leave the root index, assets and .htaccess alone.
2. Restart PHP. Verify the homepage checksum and visual identity, anonymous redirects and both account journeys. Save a unique idea, search by text, verify by ID, sign out and back in, restart and repeat. Confirm the second account cannot see the idea by text or ID. Check application logs. Stop on any mismatch. Before promotion require staging integration, ownership mapping, rate limiting at the host, backup restore testing and a confirmed production root.
3. To roll back, stop writes, snapshot the private directory including the key and SQLite sidecars while PHP is stopped. Move only the four added directories out of the site, restore prior settings and restart PHP. Restore backed-up site files if changed. Verify the original homepage checksum, previous route behavior and existing login. Retain the private snapshot securely. Never overwrite newer records with an older database.

The seal detects changed fields with an independent secret. It does not prove authorship, detect deletion or prevent restoration of an older snapshot.
