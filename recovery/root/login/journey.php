<?php
declare(strict_types=1);
if (PHP_SAPI !== "cli-server" || !in_array($_SERVER["REMOTE_ADDR"] ?? "", ["127.0.0.1", "::1"], true)) {
    http_response_code(503);
    exit("Local test fixture only.");
}
ini_set("display_errors", "0");
if (!isset($route)) {
    http_response_code(404);
    exit;
}
require __DIR__ . '/security.php';
ipmdb_start_session();
header('Cache-Control: no-store');
header("Content-Security-Policy: default-src 'none'; style-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'");
set_exception_handler(static function (Throwable $e): void {
    http_response_code(503);
    error_log('DOER workspace unavailable: ' . get_class($e));
    exit('Workspace unavailable. Contact the site operator.');
});

function esc(string $s): string {
    return htmlspecialchars($s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}
function go(string $path): never {
    header('Location: /' . $path, true, 303);
    exit;
}
function seal(array $row, string $key): string {
    $payload = [$row['owner'], $row['id'], $row['created'], $row['title'], $row['idea']];
    return hash_hmac('sha256', json_encode($payload, JSON_THROW_ON_ERROR), $key);
}

$post = $_SERVER['REQUEST_METHOD'] === 'POST';
if ($post) {
    ipmdb_require_csrf();
}
if ($post && isset($_POST['logout'])) {
    unset($_SESSION['doer'], $_SESSION['ipmdb_csrf']);
    session_regenerate_id(true);
    go('login/');
}
$dir = getenv('IPMDB_PRIVATE') ? realpath(getenv('IPMDB_PRIVATE')) : false;
$root = realpath($_SERVER['DOCUMENT_ROOT']);
if (!$dir || !$root || str_starts_with($dir . '/', $root . '/')) {
    throw new RuntimeException();
}
umask(0077);
$key = file_get_contents($dir . '/seal.key');
if (strlen($key) < 32) {
    throw new RuntimeException();
}
$accounts = json_decode(file_get_contents($dir . '/accounts.json'), true, 32, JSON_THROW_ON_ERROR);
$db = new PDO('sqlite:' . $dir . '/journey.sqlite', null, null, [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
$db->exec('CREATE TABLE IF NOT EXISTS records (
    owner TEXT NOT NULL, id TEXT PRIMARY KEY, created TEXT NOT NULL,
    title TEXT NOT NULL, idea TEXT NOT NULL, mac TEXT NOT NULL
)');
$db->exec('CREATE INDEX IF NOT EXISTS by_owner ON records(owner,created)');
$db->exec('CREATE TABLE IF NOT EXISTS attempts (email TEXT PRIMARY KEY, since INTEGER, failures INTEGER)');
$error = '';
$user = $_SESSION['doer'] ?? [];
$email = $user['email'] ?? '';
if (!isset($accounts[$email]) || ($user['seen'] ?? 0) < time() - 1800 ||
    $user['version'] !== hash('sha256', $accounts[$email])) {
    unset($_SESSION['doer']);
    $email = '';
}
if ($email !== '') {
    $_SESSION['doer']['seen'] = time();
    if ($route === 'login') go('lock/');
} elseif ($route !== 'login') {
    go('login/');
} elseif ($post) {
    $candidate = strtolower(trim((string)($_POST['email'] ?? '')));
    $password = (string)($_POST['password'] ?? '');
    $error = 'Sign-in failed. After five attempts, wait 15 minutes.';
    if (isset($accounts[$candidate])) {
        $attempt = $db->prepare('INSERT INTO attempts VALUES (?, ?, 1)
            ON CONFLICT(email) DO UPDATE SET
            failures=CASE WHEN since < excluded.since-900 THEN 1 ELSE failures+1 END,
            since=CASE WHEN since < excluded.since-900 THEN excluded.since ELSE since END
            RETURNING failures');
        $attempt->execute([$candidate, time()]);
        $count = $attempt->fetchColumn();
        $attempt->closeCursor();
        if ($count <= 5 && password_verify($password, $accounts[$candidate])) {
            $db->prepare('DELETE FROM attempts WHERE email=?')->execute([$candidate]);
            session_regenerate_id(true);
            unset($_SESSION['ipmdb_csrf']);
            $_SESSION['doer'] = ['email'=>$candidate, 'seen'=>time(), 'version'=>hash('sha256', $accounts[$candidate])];
            go('lock/');
        }
    }
}
if ($route === 'lock' && $post) {
    $title = trim((string)($_POST['title'] ?? ''));
    $idea = trim((string)($_POST['idea'] ?? ''));
    if ($title === '' || $idea === '' || strlen($title)>500 || strlen($idea)>50000 || !preg_match('//u', $title.$idea)) {
        $error = 'Enter a title and idea within the size limits.';
    } else {
        $row = ['owner'=>$email, 'id'=>bin2hex(random_bytes(16)), 'created'=>gmdate('Y-m-d H:i:s'), 'title'=>$title, 'idea'=>$idea];
        $row['mac'] = seal($row, $key);
        $db->prepare('INSERT INTO records(owner,id,created,title,idea,mac) VALUES (:owner,:id,:created,:title,:idea,:mac)')->execute($row);
        go('discover/?q='.$row['id']);
    }
}
$q = trim((string)($_GET['q'] ?? ''));
$names = ['login'=>'DOER', 'lock'=>'LOCK', 'discover'=>'DISCOVER', 'ledger'=>'LEDGER'];
?>
<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title><?= $names[$route] ?> · IPMdb</title><link rel="stylesheet" href="/login/workspace.css">
<header><a href="/"><strong>IPMdb</strong> · Ideas 2 Assets</a>
<?php if ($email): ?>
<form method="post"><?= ipmdb_csrf_field() ?><button name="logout">Sign out</button></form>
<?php endif ?></header>
<nav><?php foreach ($names as $path=>$label): ?>
<a href="/<?= $path ?>/" <?= $path===$route?'aria-current="page"':'' ?>><?= $label ?></a>
<?php endforeach ?></nav>
<main><h1><?= $names[$route] ?></h1>
<?php if ($error): ?><p role="alert"><?= esc($error) ?></p><?php endif ?>
<?php if ($route==='login'): ?>
<form method="post"><?= ipmdb_csrf_field() ?>
<label>Email<input type="email" name="email" autocomplete="username" required></label>
<label>Password<input type="password" name="password" autocomplete="current-password" required></label>
<button>Sign in to LOCK</button></form>
<?php elseif ($route==='lock'): ?>
<p>Recording privately as <?= esc($email) ?>. Saved records are read-only.</p>
<form method="post"><?= ipmdb_csrf_field() ?>
<label>Title<input name="title" maxlength="125" required value="<?= esc($title??'') ?>"></label>
<label>Idea<textarea name="idea" rows="8" maxlength="12500" required><?= esc($idea??'') ?></textarea></label>
<button>Lock idea</button></form>
<?php else:
$ledger = $route==='ledger'; ?>
<form><label><?= $ledger?'Record ID':'Title, idea or ID' ?><input name="q" value="<?= esc($q) ?>"></label>
<button><?= $ledger?'Verify':'Search' ?></button></form>
<?php
$sql = 'SELECT * FROM records WHERE owner=:owner AND ';
$sql .= $ledger ? "(:q='' OR id=:q)" : '(id=:q OR instr(lower(title),lower(:q)) OR instr(lower(idea),lower(:q)))';
$stmt = $db->prepare($sql.' ORDER BY created DESC, rowid DESC');
$stmt->execute(['owner'=>$email,'q'=>$q]);
$found = false;
while ($row=$stmt->fetch(PDO::FETCH_ASSOC)):
    $found = true;
    if (!hash_equals($row['mac'], seal($row,$key))): ?>
<p role="alert">Integrity check failed. Record withheld.</p>
<?php continue; endif ?>
<article><h2><?= esc($row['title']) ?></h2>
<small><?= esc($row['created']) ?> UTC · <?= esc($row['id']) ?></small>
<?php if ($ledger): ?><p>Verified · Stored content matches its seal.</p>
<a href="/discover/?q=<?= $row['id'] ?>">View idea</a>
<?php else: ?><pre><?= esc($row['idea']) ?></pre>
<a href="/ledger/?q=<?= $row['id'] ?>">Verify in LEDGER →</a><?php endif ?></article>
<?php endwhile; if (!$found): ?><p>No matching records.</p><?php endif; endif ?>
</main></html>
