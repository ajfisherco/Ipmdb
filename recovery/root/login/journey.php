<?php
declare(strict_types=1);
if (!defined('POLICY')) {
    http_response_code(404);
    exit;
}

function recordKey(): string {
    $hex = getenv('IPMDB_STAGE_RECORD_KEY');
    if (!$hex || !preg_match('/^[a-f0-9]{64}$/Di', $hex)) {
        throw new RuntimeException('Missing staging record key');
    }
    return hex2bin($hex);
}

function seal(array $row, string $key): string {
    $payload = ['PR95-v1', $row['owner'], $row['id'], $row['created'], $row['title'], $row['idea']];
    return hash_hmac('sha256', json_encode($payload, JSON_THROW_ON_ERROR), $key);
}

function field(string $name, int $max, bool $required = true): string {
    $value = $_POST[$name] ?? null;
    if (!is_string($value) || ($required && trim($value) === '') ||
        strlen($value) > $max || !preg_match('//u', $value)) {
        reject('Check the required fields and text length.');
    }
    return trim($value);
}

function lockIdea(PDO $db, string $owner, string $key): string {
    $row = ['owner'=>$owner, 'id'=>bin2hex(random_bytes(16)), 'created'=>gmdate('Y-m-d H:i:s'),
            'title'=>field('title', 500), 'idea'=>field('idea', 12000)];
    $row['mac'] = seal($row, $key);
    $insert = q($db, "INSERT INTO pr95_records(owner,id,created,title,idea,mac)
        SELECT ?,?,?,?,?,? FROM doer WHERE doer_id=? AND status='active'",
        [...array_values($row), $owner]);
    if ($insert->rowCount() !== 1) reject('Sign in to DOER first.');
    return $row['id'];
}

function findIdeas(PDO $db, string $owner, string $view, string $query, string $key): array {
    $sql = 'SELECT * FROM pr95_records WHERE owner=?';
    $args = [$owner];
    if ($query !== '') {
        if ($view === 'ledger') {
            $sql .= ' AND id=?';
            $args[] = $query;
        } else {
            $sql .= ' AND (id=? OR LOCATE(?,title)>0 OR LOCATE(?,idea)>0)';
            array_push($args, $query, $query, $query);
        }
    }
    $rows = q($db, $sql.' ORDER BY created DESC,id DESC LIMIT 51', $args);
    $results = [];
    while ($row = $rows->fetch(PDO::FETCH_ASSOC)) {
        $results[] = hash_equals($row['mac'], seal($row, $key)) ? $row : null;
    }
    return $results;
}

function showWorkspace(string $view, string $csrf, ?array $results, string $search): void {
?>
<nav class="journey" aria-label="Workspace">
<a href="/nodes/">NODES</a>
<?php foreach ([''=>'DOER + MI','lock'=>'LOCK','discover'=>'DISCOVER','ledger'=>'LEDGER'] as $path=>$label): ?>
<a href="/doer/?view=<?= $path ?>" <?= $view===$path?'aria-current="page"':'' ?>><?= $label ?></a>
<?php endforeach ?>
</nav>
<?php if (!$view) return; ?>
<form method="post">
<input type="hidden" name="csrf" value="<?= esc($csrf) ?>">
<?php if ($view==='lock'): ?>
<p>Private, read-only records. Use fictional test data only.</p>
<input type="hidden" name="action" value="lock">
<label>Title<input name="title" maxlength="125" required value="<?= esc(is_string($_POST['title']??null)?$_POST['title']:'') ?>"></label>
<label>Idea<textarea name="idea" rows="8" maxlength="3000" required><?= esc(is_string($_POST['idea']??null)?$_POST['idea']:'') ?></textarea></label>
<button>Lock idea</button></form>
<?php return; endif;
$ledger = $view==='ledger'; ?>
<input type="hidden" name="action" value="search">
<label><?= $ledger?'Record ID':'Title, idea or ID' ?><input name="q" maxlength="125" value="<?= esc($search) ?>"></label>
<button><?= $ledger?'Verify':'Search' ?></button></form>
<?php if ($results===null) return;
if (!$results): ?><p>No matching records.</p><?php endif;
if (count($results)>50): ?><p>Showing 50 newest matches. Narrow your search.</p><?php endif;
foreach (array_slice($results,0,50) as $row):
    if (!$row): ?>
<p role="alert">Integrity check failed. Record withheld.</p>
<?php continue; endif ?>
<article><h2><?= esc($row['title']) ?></h2>
<small><?= esc($row['created']) ?> UTC · <?= esc($row['id']) ?></small>
<?php if ($ledger): ?><p>Verified · Stored content matches its seal.</p>
<a href="/doer/?view=discover&amp;id=<?= $row['id'] ?>">View idea</a>
<?php else: ?><pre><?= esc($row['idea']) ?></pre>
<a href="/doer/?view=ledger&amp;id=<?= $row['id'] ?>">Verify in LEDGER →</a><?php endif ?></article>
<?php endforeach;
}
