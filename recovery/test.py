"""Exercise the built overlay using a disposable local MariaDB socket and PHP CLI."""
from landings import render
from urllib.parse import urljoin
import http.client, os, re, secrets, socket, subprocess, tempfile, time
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlencode
from zipfile import ZipFile

php = os.getenv('PHP', 'php')
sock = os.environ['TEST_MYSQL_SOCKET']
name = 'pr95_' + secrets.token_hex(6)
password = secrets.token_hex(16)
host = 'ipmdb.ajfisherco.com'


def sql(statement):
    subprocess.run(['mariadb','--no-defaults','--socket='+sock],input=statement,text=True,check=True)


def request(client, path, data=None, status=200, origin='https://'+host):
    for attempt in range(4):
        conn = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
        headers = {'Host':host, 'Origin':origin, 'Content-Type':'application/x-www-form-urlencoded'}
        if path.startswith('/doer/'):
            headers['Cookie'] = '; '.join(k+'='+v for k,v in client.items())
        conn.request('GET' if data is None else 'POST',path,None if data is None else urlencode(data),headers)
        response = conn.getresponse()
        body = response.read().decode()
        conn.close()
        for key,value in response.getheaders():
            if key.lower() == 'set-cookie':
                for item in SimpleCookie(value).values():
                    assert item['path']=='/doer/' and item['secure'] and item['httponly']
                    assert item['samesite'].lower()=='strict' and not item['domain']
                    client[item.key] = item.value
        if response.status==303:
            path = response.getheader('Location')
            assert path.startswith('/doer/')
            data = None
            continue
        assert response.status==status,(response.status,path,re.findall('role="alert">(.*?)<',body))
        return body
    raise AssertionError('Redirect loop')


def token(html):
    return re.search('name="csrf" value="(.*?)"',html)[1]


def submit(client,path,action,status=200,**fields):
    csrf = token(request(client,path))
    return request(client,path,dict(action=action,csrf=csrf,**fields),status)


def account(user, action='signup'):
    c = {}
    path = '/doer/?view=lock&mode=signup' if action == 'signup' else '/doer/'
    body = submit(c,path,action,email=user+'@example.test',name=user,
                  password=password,confirm=password,remember='1',accept='1',policy='STAGE-R03')
    assert ('WELCOME' in body or 'LOCK IDEA' in body) and 'LOCK IDEA' in request(c,'/lock/')
    return c


def start():
    server = subprocess.Popen([php,'-d','pdo_mysql.default_socket='+sock,'-S','127.0.0.1:'+str(port),
                               '-t',site,router],env=dict(os.environ,IPMDB_STAGE_DB=name,
                               IPMDB_STAGE_USER=name,IPMDB_STAGE_RECORD_KEY=key,
                               OPENROUTER_API_KEY='sk-or-'+'x'*24))
    time.sleep(.4)
    return server


with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    site = base/'overlay'
    private = base/'ipmdb-stage-private'
    private.mkdir(mode=0o700)
    config = private/'config.php'
    config.write_text("<?php return ['password'=>'"+password+"'];")
    config.chmod(0o600)
    key = secrets.token_hex(32)
    with ZipFile('IPMdb-PR95-staging.zip') as archive:
        assert archive.testzip() is None
        assert all(i.external_attr >> 16 == 0o100644 for i in archive.infolist() if i.filename.startswith("overlay/"))
        assert set(archive.namelist()) - {"overlay/about/index.html","overlay/dad/record/index.html"} == {"overlay/"+p for p in render()} | {'ROLLBACK.md','records.sql','upgrade.sql','overlay/doer/bench.php','overlay/doer/bench.js','overlay/doer/bench.css','overlay/doer/workspace.php',
            'overlay/doer/workspace.css',*('overlay/'+r+'/index.php' for r in ('login','lock','discover','ledger','doer'))}
        archive.extractall(base)
    for page in site.rglob('*.html'):
        content = page.read_text()
        assert '<title>' in content and 'square.link' not in content and '<form' not in content
        for link in re.findall(r'(?:href|src)="([^"]+)"', content):
            if link.startswith(('https://','#','/_ipmdb-home-r02/')) or link in ('/apple-touch-icon.png','/favicon-32x32.png','/site.webmanifest') or link == '/':
                continue
            dest = site / urljoin('/'+str(page.relative_to(site)),link.split("?")[0]).lstrip('/')
            assert dest.is_file() or any((dest/i).is_file() for i in ('index.php','index.html')), (page,link)
    for route in ['edge','copo','community-governance','sandola','dad','dads','nodes']:
        assert (site/route/'index.html').is_file()
    for file in site.rglob('*.php'):
        subprocess.run([php,'-l',file],check=True)
    router = base/'router.php'
    router.write_text("""<?php
    $_SERVER['HTTPS']='on';
    stream_wrapper_unregister('https');
    class MockMI {
        public $context;
        private $data = '{"choices":[{"message":{"content":"Mock MI result"}}]}';
        function stream_open($path,$mode,$options,&$opened) {
            $payload=json_decode(stream_context_get_options($this->context)['http']['content'],true);
            return $path==='https://openrouter.ai/api/v1/chat/completions'
                && $payload['messages'][1]===['role'=>'user','content'=>'fictional prompt'];
        }
        function stream_read($count){$s=$this->data;$this->data='';return $s;}
        function stream_eof(){return $this->data==='';}
        function stream_stat(){return [];}
    }
    stream_wrapper_register('https','MockMI');
    $http_response_header=['HTTP/1.1 200 OK'];
    require $_SERVER['DOCUMENT_ROOT'].parse_url($_SERVER['REQUEST_URI'],PHP_URL_PATH).'index.php';
    """)
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        port = s.getsockname()[1]
    sql(f"""CREATE DATABASE {name} CHARACTER SET utf8mb4;
    CREATE USER '{name}'@'localhost' IDENTIFIED BY '{password}';
    GRANT SELECT,INSERT,UPDATE,DELETE ON {name}.* TO '{name}'@'localhost';
    USE {name};
    CREATE TABLE doer(doer_id CHAR(26) PRIMARY KEY,display_name VARCHAR(160),email VARCHAR(254) UNIQUE,
      password_hash VARCHAR(255),created_utc DATETIME(6),policy_version VARCHAR(30),status VARCHAR(16) DEFAULT 'active');
    CREATE TABLE doer_rate(bucket_key CHAR(64),window_id INT,attempts INT,PRIMARY KEY(bucket_key,window_id));
    CREATE TABLE doer_remember(token_hash CHAR(64) PRIMARY KEY,doer_id CHAR(26),expires_utc DATETIME);
    """+(base/'records.sql').read_text())
    server = start()
    try:
        for path in ['/login/','/lock/','/discover/','/ledger/']:
            assert 'sign in' in request({},path).lower()
        assert 'CREATE ACCOUNT' in request({},'/doer/?mode=signup')
        a,b = account('alice'),account('bob')
        assert 'Session expired' in request(a,'/doer/?view=lock',{'action':'lock'},400)
        assert 'origin rejected' in request(a,'/doer/',{'action':'mi'},400,'https://other.test')
        assert 'authority' in submit(a,'/doer/?view=lock','lock',400,title='no',idea='test')
        assert 'title field' in submit(a,'/doer/?view=lock','lock',400,title='x'*101,idea='test',authority='1')
        assert 'idea field' in submit(a,'/doer/?view=lock','lock',400,title='test',idea='x'*5001,authority='1')
        saved = submit(a,'/doer/?view=lock','lock',title='Fjord',authority='1',idea='<script>blue</script>')
        rid = re.search('view=ledger&amp;id=([a-f0-9]{32})',saved)[1]
        assert '&lt;script&gt;blue' in submit(a,'/doer/?view=discover','search',q='blue')
        assert 'Verified' in submit(a,'/doer/?view=ledger','search',q=rid)
        for view in ('discover','ledger'):
            assert 'No matching records' in request(b,'/doer/?view='+view+'&id='+rid)
            assert 'No matching records' in submit(b,'/doer/?view='+view,'search',q='blue')
        assert 'Mock MI result' in submit(a,'/doer/','mi',mi_prompt='fictional prompt')
        assert 'Mock MI result' not in request(b,'/doer/')
        server.terminate()
        server.wait()
        server = start()
        old = a['IPMDB_STAGE_R03_REM']
        a = {'IPMDB_STAGE_R03_REM':old}
        assert 'Fjord' in request(a,'/discover/')
        assert old != a['IPMDB_STAGE_R03_REM']
        assert 'Sign in' in request({'IPMDB_STAGE_R03_REM':old},'/lock/')
        assert 'SIGN IN' in submit(a,'/doer/','logout')
        assert 'SIGN IN' in request(a,'/discover/')
        a = account('alice','signin')
        assert 'Fjord' in request(a,'/discover/')
        sql(f"UPDATE {name}.pr95_records SET owner=(SELECT doer_id FROM {name}.doer WHERE display_name='bob');")
        assert 'Integrity check failed' in request(b,'/ledger/')
        assert 'Fjord' not in request(b,'/discover/')
        sql(f"UPDATE {name}.pr95_records SET owner=(SELECT doer_id FROM {name}.doer WHERE display_name='alice');")
        csrf = token(request(b,'/lock/'))
        sql(f"UPDATE {name}.doer SET status='disabled' WHERE display_name='bob';")
        for action in ['mi','lock']:
            assert 'SIGN IN' in request(b,'/doer/?view=lock',dict(csrf=csrf,action=action,
                mi_prompt='fictional prompt',title='bad',idea='bad'),400)
        sql(f"UPDATE {name}.pr95_records SET idea='changed';")
        for route in ['/ledger/','/discover/']:
            body = request(a,route)
            assert 'Integrity check failed' in body and 'changed' not in body
        print('PR95 packaged journey passed with simulated HTTPS and MI')
    finally:
        server.terminate()
        server.wait()
        sql(f"DROP DATABASE {name}; DROP USER '{name}'@'localhost';")
