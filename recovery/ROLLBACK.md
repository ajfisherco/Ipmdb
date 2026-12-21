# IPMdb.ai recovery candidate — isolated evaluation only

Keep production unchanged. The live document root and staging account and record formats are unconfirmed. This overlay uses a separate private store. It cannot read staging users or existing assets. Do not import real data or reuse admin credentials.

1. Confirm the hostname's actual document root in the host panel and compare its homepage and brand assets with the intended site. Check that the four URLs are not already handled by rewrites. Use an isolated HTTPS clone with a separate session store. Require PHP 8.2+, PDO SQLite with SQLite 3.35+, directory index index.php, display_errors off and no public directory listing.
2. Back up the clone's complete web root including hidden files, configuration, database and session settings outside the web root. Record the homepage checksum and previous IPMDB_PRIVATE setting. Stop if any archive path exists. Extract outside the site, then copy just login, lock, discover and ledger directly under the clone root. Leave the root index, assets and .htaccess alone.
3. Set IPMDB_PRIVATE in the PHP host environment to an absolute private directory outside every served tree, local to this clone, mode 0700 owned by PHP. In that directory run the following as its owner with PHP CLI. Use disposable lower-case email identities only. Never regenerate the key for an existing store. Never reassign an email to another user.
   
       umask 077
       test ! -e seal.key && openssl rand 32 > seal.key
       test ! -e accounts.json && php -r 'foreach(["a@example.test","b@example.test"] as $email){$pw=bin2hex(random_bytes(16));echo "$email $pw\n";$accounts[$email]=password_hash($pw,PASSWORD_DEFAULT);}file_put_contents("accounts.json",json_encode($accounts));'

4. Restart PHP. Verify the homepage checksum and visual identity, anonymous redirects and both account journeys. Save a unique idea, search by text, verify by ID, sign out and back in, restart and repeat. Confirm the second account cannot see the idea by text or ID. Check application logs. Stop on any mismatch. Before promotion require staging integration, ownership mapping, rate limiting at the host, backup restore testing and a confirmed production root.
5. To roll back, stop writes, snapshot the private directory including the key and SQLite sidecars while PHP is stopped. Move only the four added directories out of the site, restore the prior environment setting and restart PHP. Restore backed-up site files if changed. Verify the original homepage checksum, previous route behavior and existing login. Retain the private snapshot securely. Never overwrite newer records with an older database.

The seal detects changed fields with an independent secret. It does not prove authorship, detect deletion or prevent restoration of an older snapshot.
