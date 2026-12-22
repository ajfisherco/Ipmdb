<?php
declare(strict_types=1);
if (!defined('POLICY')) exit;

function benchText(string $name, int $limit, bool $required=false): string {
    $value = $_POST[$name] ?? '';
    if (!is_string($value) || !preg_match('//u',$value)) reject('Invalid text.');
    $value = trim(str_replace("\r\n","\n",$value));
    if (($required && $value==='') || preg_match_all('/./us',$value)>$limit) reject("Check the $name field.");
    return $value;
}

function benchFiles(): array {
    $upload = $_FILES['files'] ?? null;
    if (!$upload) return [];
    if (!is_array($upload['error']) || count($upload['error'])>6) reject('Choose up to six attachments.');
    $total=0;
    $files=[];
    foreach ($upload['error'] as $i=>$error) {
        if ($error===UPLOAD_ERR_NO_FILE) continue;
        if ($error!==UPLOAD_ERR_OK || !is_uploaded_file($upload['tmp_name'][$i])) reject('Upload failed. Choose the files again.');
        $path=$upload['tmp_name'][$i];
        $size=filesize($path);
        $total+=$size;
        if ($size>5*1024*1024 || $total>20*1024*1024) reject('Maximum 5 MB per file and 20 MB total.');
        $name=basename($upload['name'][$i]);
        if (!preg_match('/^[^\x00-\x1f\x7f]{1,200}$/uD',$name)) reject('Invalid attachment name.');
        $files[]=['name'=>$name,'bytes'=>$size,'sha256'=>hash_file('sha256',$path)];
    }
    return $files;
}

function benchSave(PDO $db,string $owner,string $key):string {
    if (($_POST['authority']??'')!=='1') reject('Confirm your authority to record this idea.');
    $email=benchText('contact',254);
    if ($email!=='' && !filter_var($email,FILTER_VALIDATE_EMAIL)) reject('Check the receipt email.');
    $files=benchFiles();
    $meta=['node'=>benchText('node',100),'sq'=>benchText('sq',5000),'source'=>benchText('source',2000),
           'contact'=>$email,'authority'=>true,'files'=>$files];
    $row=['owner'=>$owner,'id'=>bin2hex(random_bytes(16)),'created'=>gmdate('Y-m-d H:i:s'),
          'title'=>benchText('title',100,true),'idea'=>benchText('idea',5000,true),
          'metadata'=>json_encode($meta,JSON_THROW_ON_ERROR)];
    $db->beginTransaction();
    try {
        $insert=q($db,"INSERT INTO pr95_records(owner,id,created,title,idea,metadata,mac)
            SELECT ?,?,?,?,?,?,? FROM doer WHERE doer_id=? AND status='active'",
            [...array_values($row),seal($row,$key),$owner]);
        if ($insert->rowCount()!==1) reject('Sign in first.');
        foreach ($files as $i=>$info) {
            $bytes=file_get_contents($_FILES['files']['tmp_name'][$i]);
            if ($bytes===false || hash('sha256',$bytes)!==$info['sha256']) reject('Attachment changed.');
            q($db,'INSERT INTO pr95_files(record_id,slot,content) VALUES(?,?,?)',[$row['id'],$i,$bytes]);
        }
        $db->commit();
    } catch(Throwable $e) {
        $db->rollBack();
        throw $e;
    }
    return $row['id'];
}

function benchValid(PDO $db,array $row,string $key):bool {
    if (!hash_equals($row['mac'],seal($row,$key))) return false;
    if ($row['metadata']===null) return true;
    $files=json_decode($row['metadata'],true)['files'];
    $hashes=q($db,'SELECT slot,SHA2(content,256) FROM pr95_files WHERE record_id=? ORDER BY slot',[$row['id']])->fetchAll(PDO::FETCH_KEY_PAIR);
    return $hashes===array_column($files,'sha256');
}

function benchDownload(PDO $db,string $owner,string $key):never {
    $row=q($db,'SELECT * FROM pr95_records WHERE owner=? AND id=?',[$owner,$_GET['id']??''])->fetch(PDO::FETCH_ASSOC);
    if (!$row || !benchValid($db,$row,$key)) {http_response_code(404);exit;}
    $meta=json_decode($row['metadata']??'{}',true);
    $slot=$_GET['download'];
    header("Content-Security-Policy: sandbox; default-src 'none'");
    header('Content-Type: application/octet-stream');
    if ($slot==='receipt') {
        header('Content-Disposition: attachment; filename="LOCK-'.$row['id'].'.json"');
        $row['metadata']=$meta;
        echo json_encode($row,JSON_PRETTY_PRINT|JSON_UNESCAPED_UNICODE);
    } else {
        if (!is_string($slot) || !preg_match('/^[0-5]$/D',$slot) || !isset($meta['files'][$slot])) {http_response_code(404);exit;}
        $file=$meta['files'][$slot];
        $data=q($db,'SELECT content FROM pr95_files WHERE record_id=? AND slot=?',[$row['id'],$slot])->fetchColumn();
        if (!is_string($data) || hash('sha256',$data)!==$file['sha256']) {http_response_code(409);exit;}
        header("Content-Disposition: attachment; filename*=UTF-8''".rawurlencode($file['name']).".bin");
        echo $data;
    }
    exit;
}

function benchReceipt(array $row):void {
    $meta=json_decode($row['metadata']??'{}',true);
    $url='/doer/?view=discover&amp;id='.$row['id'].'&amp;download=';
    foreach (['node'=>'Node','sq'=>'SQ expansion','source'=>'Source / attribution','contact'=>'Receipt contact'] as $k=>$label) {
        if (($meta[$k]??'')!=='') echo '<p><b>'.$label.'</b><br>'.nl2br(esc($meta[$k])).'</p>';
    }
    foreach ($meta['files']??[] as $i=>$file) echo '<p><a href="'.$url.$i.'">Download '.esc($file['name']).' (.bin)</a></p>';
    echo '<p><a href="'.$url.'receipt">Save LOCK receipt</a></p>';
}

function benchPage(string $csrf,string $err,bool $signed):never {
    $node=$_SESSION['bench_node']??'';
    $value=static fn($name)=>esc(is_string($_POST[$name]??null)?$_POST[$name]:'');
?>
<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>LOCK IDEA · IPMdb.ai</title>
<link rel="stylesheet" href="/doer/bench.css"><script src="/doer/bench.js" defer></script></head><body>
<header><nav><a class="brand" href="/"><img src="/dad/assets/ajfco-link-mark.svg" alt=""><span>AJF &amp; CO.<small>THE WORKSHOP</small></span></a>
<a href="/nodes/">Bench</a><a href="#about">About</a></nav></header>
<main><h1>LOCK IDEA</h1><small>Private bench · Test ideas only</small>
<?php if ($node!==''): ?><p>Node · <?=esc($node)?></p><?php endif ?>
<?php if (!$signed): ?><p class="notice"><a href="/doer/?view=lock&amp;mode=signin">Sign in</a> or <a href="/doer/?view=lock&amp;mode=signup">sign up</a> with DOER to record an idea.</p><?php endif ?>
<?php if ($err): ?><p role="alert"><?=esc($err)?> Re-select any attachments.</p><?php endif ?>
<form method="post" action="/doer/?view=lock" enctype="multipart/form-data">
<input type="hidden" name="action" value="lock"><input type="hidden" name="csrf" value="<?=esc($csrf)?>">
<input type="hidden" name="node" value="<?=esc($node)?>">
<fieldset <?=$signed?'':'disabled'?>>
<label>Title<input name="title" required maxlength="100" placeholder="Name your idea" value="<?=$value('title')?>"></label><output id="title"></output>
<label>Your idea<textarea rows="6" required name="idea" maxlength="5000" placeholder="What is your idea?"><?=$value('idea')?></textarea></label><output id="idea"></output>
<details <?=isset($_POST['sq'])?'open':''?>><summary>SQ expansion · Optional</summary><textarea name="sq" aria-label="SQ expansion" maxlength="5000" rows="5" placeholder="Expand on your idea"><?=$value('sq')?></textarea></details>
<label>Attachments<small>Optional</small><input type="file" multiple name="files[]"></label>
<p id="limits">Up to 6 files · 5 MB each · 20 MB total</p>
<label>Source / Attribution<small>Optional</small><textarea rows="2" name="source" maxlength="2000" placeholder="Contributors, references or links"><?=$value('source')?></textarea></label>
<label>Email<small>Optional</small><input type="email" name="contact" maxlength="254" placeholder="Receipt contact" value="<?=$value('contact')?>"></label>
<p>Email delivery pending. Save your receipt after recording.</p>
<p>VISIBILITY · PRIVATE BENCH</p>
<label class="check"><input type="checkbox" required name="authority" value="1">I have authority to record this material and its attribution is accurate.</label>
<button>Lock this idea</button></fieldset>
<p>Use sample material only. Records are private to your DOER account.</p></form>
<nav><a href="/doer/">DOER</a><a href="/discover/">Discover</a><a href="/ledger/">Ledger</a></nav></main>
<footer><details id="about"><summary>About LOCK</summary>LOCK saves your idea and a receipt with an integrity seal.</details>
<details><summary>IP &amp; terms</summary>Use only fictional material you have permission to record. A receipt does not establish ownership.</details>
<details><summary>Privacy</summary>Only test data belongs here. Your account can retrieve saved text, contact information and attachments. No email is sent.</details>
<p>AJF &amp; CO. · VICTORIA, BC CANADA<br>LOCK BENCH · IPMdb.ai</p></footer></body></html>
<?php exit;
}
