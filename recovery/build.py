"""Build from the reviewed local source, keeping the reference out of public Git."""
from landings import render
import hashlib
import sys
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

here = Path(__file__).resolve().parent
root = here / 'root'
with ZipFile(sys.argv[1]) as source:
    php = source.read('doer/index.php')
if hashlib.sha256(php).hexdigest() != '193d7def66fbdc58e0e02eebafc083de175849118dc36b3b38c6ab6866ace9e6':
    sys.exit('Unexpected DOER reference. Review changes before rebuilding.')
controller = php.decode()


def replace(start, end, content):
    global controller
    left = controller.index(start)
    right = controller.index(end, left)
    controller = controller[:left] + content + controller[right:]


replace('// Review only.', 'ini_set', '// PR95 staging integration based on the sanitized DOER transcription.\n')
replace('    $db=new PDO', "    ini_set('session.use_strict_mode'", """
    $database = getenv('IPMDB_STAGE_DB') ?: ($cfg['database'] ?? '');
    $username = getenv('IPMDB_STAGE_USER') ?: ($cfg['username'] ?? '');
    foreach ([$database, $username] as $identifier) {
        if (!is_string($identifier) || !preg_match('/^[a-zA-Z0-9_-]{1,64}$/D', $identifier)) {
            throw new RuntimeException('Missing staging database identity');
        }
    }
    $db = new PDO("mysql:host=localhost;dbname=$database;charset=utf8mb4", $username, $cfg['password'],
        [PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION, PDO::ATTR_EMULATE_PREPARES=>false]);
    unset($cfg);
    $db->exec("SET time_zone = '+00:00'");
    $identity = $db->query('SELECT DATABASE(), CURRENT_USER()')->fetch(PDO::FETCH_NUM);
    if ($identity[0] !== $database || !str_starts_with($identity[1], $username.'@')) {
        throw new RuntimeException('Wrong database identity');
    }
""")
replace('    restore($db);', "    if(($_SERVER['REQUEST_METHOD']", """
    restore($db);
    $csrf = $_SESSION['csrf'];
    require __DIR__.'/workspace.php';
    $view = $_GET['view'] ?? '';
    if (!in_array($view, ['lock','discover','ledger'], true)) $view = '';
    if (isset($_SESSION['uid'])) {
        $u = q($db, "SELECT doer_id,display_name,email FROM doer WHERE doer_id=? AND status='active'",
               [$_SESSION['uid']])->fetch(PDO::FETCH_ASSOC);
        if (!$u) {
            revoke($db);
            $_SESSION = [];
            session_regenerate_id(true);
            $csrf = $_SESSION['csrf'] = bin2hex(random_bytes(32));
        }
    }
    $ready = true;
    if ($u && $view !== '') $key = recordKey();
""")
replace("        }elseif($action==='mi')", "            $prompt=trim", """
        } elseif ($action === 'lock' || $action === 'search') {
            if (!$u) reject('Sign in to DOER first.');
            if ($action === 'lock' && $view === 'lock') {
                $id = lockIdea($db, $u['doer_id'], $key);
                header('Location: /doer/?view=discover&id='.$id, true, 303);
                exit;
            }
            if ($action !== 'search' || !in_array($view, ['discover','ledger'], true)) reject('Invalid view.');
            $search = field('q', 500, false);
        } elseif ($action === 'mi') {
            if (!$u) reject('Sign in to DOER first.');
""")
controller = controller.replace("'timeout'=>25", "'follow_location'=>0,'timeout'=>25")
replace("        header('Location: /doer/',true", '}catch(Rejected', """
        if ($action !== 'search') {
            $target = in_array($action, ['signup','signin'], true) && $view ? '?view='.$view : '';
            header('Location: /doer/'.$target, true, 303);
            exit;
        }
    }
    if ($u && $view && $view !== 'lock') {
        $search ??= is_string($_GET['id'] ?? null) ? substr($_GET['id'], 0, 32) : '';
        $results = findIdeas($db, $u['doer_id'], $view, $search, $key);
    }
""")
replace('if($ready&&isset', '?>\n<!doctype', """
$miResult = null;
if ($ready && $u && $view === '' && isset($_SESSION['mi_result'])) {
    $miResult = $_SESSION['mi_result'];
    unset($_SESSION['mi_result']);
}
""")
controller = controller.replace('/doer/style.css"></head>', '/doer/style.css"><link rel="stylesheet" href="/doer/workspace.css"></head>')
controller = controller.replace('<h1>DOER</h1>', '<h1><?= $ready && $u && $view ? strtoupper($view) : "DOER" ?></h1>')
controller = controller.replace('<?php if($miResult):?>', '''<?php showWorkspace($view, $csrf, $results ?? null, $search ?? ''); ?>
<?php if (!$view): ?>
<?php if($miResult):?>''')
controller = controller.replace('<?php else:?><nav aria-label="Account access">', '<?php endif; else:?><nav aria-label="Account access">')
controller = controller.replace('href="?mode=', 'href="?view=<?=esc($view??\'\')?>&amp;mode=')
with ZipFile('IPMdb-PR95-staging.zip', 'w', ZIP_DEFLATED) as archive:
    for route in ('login', 'lock', 'discover', 'ledger'):
        name = route + '/index.php'
        archive.write(root / name, 'overlay/' + name)
    archive.writestr('overlay/doer/index.php', controller)
    archive.write(root / 'login/journey.php', 'overlay/doer/workspace.php')
    archive.write(root / 'login/workspace.css', 'overlay/doer/workspace.css')
    for name in ('ROLLBACK.md', 'records.sql'):
        archive.write(here / name, name)
    for name, content in render().items():
        archive.writestr('overlay/'+name, content)
