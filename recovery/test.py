"""Run with python3 recovery/test.py after building the ZIP."""
import http.cookiejar, json, os, re, secrets, socket, sqlite3, subprocess, tempfile, time
from pathlib import Path
from urllib.request import build_opener, HTTPCookieProcessor
from urllib.error import HTTPError
from urllib.parse import urlencode
from zipfile import ZipFile

php = os.getenv('PHP', 'php')
with tempfile.TemporaryDirectory() as tmp:
    private = Path(tmp)
    site = private / 'site'
    with ZipFile('ipmdb-local-test-only.zip') as archive:
        assert archive.testzip() is None
        archive.extractall(site)
    for path in site.rglob('*.php'):
        subprocess.run([php, '-l', path], check=True)
    (private/'seal.key').write_bytes(secrets.token_bytes(32))
    accounts = {name+'@example.test': subprocess.check_output(
        [php,'-r','echo password_hash($argv[1],PASSWORD_DEFAULT);',name],text=True)
        for name in ('alice','bob')}
    (private/'accounts.json').write_text(json.dumps(accounts))
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        host = '127.0.0.1:%d' % sock.getsockname()[1]
    def start():
        server = subprocess.Popen([php,'-d','session.save_path='+tmp,'-S',host,'-t',site],
                                  env=dict(os.environ,IPMDB_PRIVATE=tmp))
        time.sleep(.4)
        return server
    def browser():
        return build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))
    def page(client, path, **fields):
        data = urlencode(fields).encode() if fields else None
        return client.open('http://'+host+'/'+path,data,timeout=5).read().decode()
    def token(html):
        return re.search('name="csrf_token" value="(.*?)"',html)[1]
    def login(name):
        client = browser()
        form = page(client,'login/')
        result = page(client,'login/',email=name+'@example.test',password=name,csrf_token=token(form))
        assert 'Lock idea' in result
        return client
    server = start()
    try:
        for route in ['lock','discover','ledger']:
            assert 'Sign in to LOCK' in page(browser(),route+'/')
        a,b = login('alice'),login('bob')
        try:
            page(a,'lock/',title='invalid',idea='invalid')
            raise AssertionError('Missing CSRF accepted')
        except HTTPError as e:
            assert e.code == 403
        saved = page(a,'lock/',title='Fjord',idea='<script>blue</script>',csrf_token=token(page(a,'lock/')))
        rid = re.search('ledger/\\?q=([a-f0-9]{32})',saved)[1]
        assert '&lt;script&gt;blue' in page(a,'discover/?q=blue')
        assert 'Verified' in page(a,'ledger/?q='+rid)
        for path in ['discover/?q=blue','discover/?q='+rid,'ledger/?q='+rid,'ledger/']:
            assert 'No matching records' in page(b,path)
        page(a,'lock/',logout='1',csrf_token=token(saved))
        assert 'Sign in to LOCK' in page(a,'discover/')
        server.terminate()
        server.wait()
        server = start()
        a = login('alice')
        assert 'Fjord' in page(a,'discover/?q='+rid)
        with sqlite3.connect(private/'journey.sqlite') as db:
            db.execute("UPDATE records SET idea='changed'")
        for route in ['ledger','discover']:
            assert 'Integrity check failed' in page(a,route+'/?q='+rid)
        print('Journey, isolation, persistence, CSRF and tamper checks passed')
    finally:
        server.terminate()
        server.wait()
