# PR95 | Staging installation and rollback

Only for an isolated, access-controlled staging clone served over HTTPS as ipmdb.ajfisherco.com. Keep production and the shared staging site unchanged during review. The controller rejects other hosts and accepts synthetic @example.test accounts only. This build adapts a sanitized transcription. Compare it with the current controller before any shared installation.

## Before installing

1. Confirm the clone's virtual host mapping and document root in Plesk. Do not assume /httpdocs/ipmdb/. Confirm doer/index.php and doer/style.css belong to the expected staging site. Compare changes in the installed DOER controller against the reference, including MI, account rules and session handling. Stop on unreviewed differences, unexpected symlinks, existing workspace files, conflicting rewrites or pre-existing login, lock, discover or ledger paths.
2. Stop requests. Back up the complete clone, private configuration, environment settings and staging database outside every web root. Check that backups can be restored. Record checksums of the homepage, original controller and CSS. Keep the original style.css in place. The CSS in this overlay adds workspace styles only.
3. Require PHP 8.2+ with PDO MySQL, Argon2id, sessions, JSON and HTTPS streams for MI. Require the existing sibling ipmdb-stage-private directory (0700), its owner-only config.php (0600) with password, writable private sessions and existing optional MI provider settings. Use an isolated copy and separate sessions. No private files belong in this ZIP.
4. Verify the staging schema against the existing DOER controller. It must have doer with 26-character doer_id, unique email, display_name, password_hash, created_utc, policy_version and status defaulting to active, doer_remember with unique token_hash, doer_id and expires_utc, and doer_rate keyed by bucket_key and window_id with attempts. Use InnoDB and utf8mb4. The app connects to localhost via the PHP MySQL socket. Do not use production accounts or import real data.

## Install without editing PHP

1. Extract the archive outside the web root. In the host's PHP-FPM environment or secret manager set IPMDB_STAGE_DB and IPMDB_STAGE_USER to the existing clone database and account names (letters, digits, underscore or hyphen). Existing database and username entries in private config are also accepted. Set IPMDB_STAGE_RECORD_KEY to a persistent private 64-digit hexadecimal value generated once with `openssl rand -hex 32`. Back it up separately and retain it across restarts and reinstalls. Stop if the host cannot pass these values to PHP. Never put the key in a public file or Git.
2. In the clone database only, import records.sql once through the database panel. Stop if pr95_records already exists. Give the application account SELECT and INSERT on this table and retain its existing DOER permissions. No account-table migration is included.
3. Copy the **contents** of overlay/ into the confirmed clone root. Only doer/index.php should replace a file. Keep the SQL, instructions and archive outside the site. Reload the clone's PHP pool. Confirm homepage and CSS checksums are unchanged.
4. With synthetic accounts in separate browsers, check /login/, registration, sign-in, /lock/, /discover/ by text and ID and /ledger/ by ID. All entry points should redirect to /doer/. Inspect both Secure, HttpOnly, SameSite=Strict cookies for /doer/ scope. Check remember, logout, disabled accounts and cross-account isolation. Restart PHP and verify persisted content. On a throwaway database copy only, change a test idea and verify it is withheld. Check MI with an approved test provider before sign-off. A live OpenRouter call may incur charges. Do not send private data.
5. Stop on any failure. The seal detects changed fields while the key remains private. It cannot detect deletion or replay of an old valid row and does not establish authorship. This is a new record table, with no legacy workspace migration.

## Roll back

Stop requests and preserve the current database, new records and sealing key together. Move the four newly added route directories and doer/workspace.php and doer/workspace.css outside the web root. Restore the backed-up doer/index.php and prior environment settings. Leave the additive table intact and revoke extra grants if applicable. Do not overwrite newer accounts or records with an old snapshot. Invalidate the clone's test sessions and remembered tokens under the existing staging procedure. Reload PHP, check original checksums, sign-in, MI and previous routing, then reopen the clone only.

## Production hold

No production build is included. Confirm IPMdb.ai's hosting mapping separately and compare its index and _ipmdb-home-r02 assets. A matching asset directory alone cannot establish the active document root. Review the original workspace, production authentication, ownership mapping and policies separately. Never point this staging build at production.

## Node pages and Dollar a Day

Before installing, also check nodes/, edge/, copo/, community-governance/, sandola/, dad/ and dads/ for collisions or rewrites. Stop if any already exist. If upgrading the prior PR95 build, back up its workspace.php and other overlay files too and skip the existing records.sql import. The /nodes/ directory links the project areas. Verify each page, the DADS redirect to /dad/society.html and the DAD public record at /dad/ledger.html. Contributions and membership submissions are disabled in this preview. On rollback move only newly added directories outside the site and restore any backed-up prior overlay in full.

## LOCK Bench update

Use a clean clone or back up the full previous PR95 installation. Fresh installs import records.sql only. Existing PR95 databases with pr95_records but no metadata column must import upgrade.sql once instead. Check both tables before proceeding. Grant SELECT and INSERT on pr95_files to the staging account. Existing v1 records retain their original seal. New receipts cover the node, optional expansion, attribution, contact, authority and attachment hashes. The host must support 64-bit PHP, 24M or larger post_max_size and request body limit, upload_max_filesize at least 5M, max_file_uploads at least 7 and MySQL max_allowed_packet at least 8M. Do not allow silent file truncation.

Verify /lock/ from each node. Sign up with fictional @example.test data only. Test a file download and compare it with the original. Attachments are opaque database blobs served as .bin. There is no malware scanner or email delivery. Use trusted test files only. Do not install a static /lock/index.html beside the controller. Confirm PHP index priority and back up any existing route before replacing it on a clone. On rollback restore the previous complete overlay, including node pages and the DOER directory, taking the clone offline first. Archive both tables together with the private key. Do not run the old reader against the new records. Preserve all post-upgrade records offline until a compatible reader is restored.
