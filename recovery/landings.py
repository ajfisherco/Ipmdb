"""Generate static node pages and adapt the repository's public pages for staging."""
from html import escape
from pathlib import Path
import re

repo = Path(__file__).resolve().parents[1]
nav = """<nav class="ipm-nav" aria-label="IPMdb links" style="display:flex;flex-wrap:wrap;justify-content:center;gap:1.3rem;background:#071522;padding:1rem;font:bold 1rem system-ui">
<a style="color:white" href="/">IPMdb.ai</a><a style="color:#f6d48a" href="/nodes/">All nodes</a>
<a style="color:white" href="/lock/">LOCK</a><a style="color:white" href="/dads/">DADS</a></nav>"""


def page(title, label, description, body):
    return f"""<!doctype html><html lang="en-CA"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>{escape(title)} · IPMdb.ai</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#071522;color:#ecf5ff;font:1.08rem/1.6 system-ui}}
main{{max-width:60rem;padding:clamp(1.3rem,5vw,4rem);margin:auto}}
h1{{font-size:clamp(2.1rem,6vw,4rem);line-height:1.1;letter-spacing:-.035em;margin:.5em 0}}
small,a{{color:#f6d48a;font-weight:650}}small{{letter-spacing:.09em}}p{{max-width:62ch;color:#c8daee}}
section{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,18rem),1fr));gap:.8rem}}
section a,.cta{{display:block;background:#112849;border:1px solid #365172;border-radius:1rem;padding:1.15rem;text-decoration:none}}
section a:hover,.cta:hover{{border-color:#f6d48a}}section a:after{{content:' →'}}.cta{{margin:2rem 0;width:fit-content}}
li{{margin:.5rem 0}}footer{{border-top:1px solid #365172;padding-top:1rem;margin-top:3rem;font-size:.9rem}}
</style></head><body>{nav}<main><small>{escape(label)} · STAGING</small><h1>{escape(title)}</h1>
<p>{escape(description)}</p>{body}<footer><a href="https://ajfisherco.com/">AJF &amp; Co.</a> · Ideas 2 Assets</footer>
</main></body></html>"""


def cards(items):
    return '<section>'+''.join(f'<a href="/{slug}/">{escape(title)}</a>' for slug,title in items)+'</section>'


def section(text, heading):
    return text.split('## '+heading+'\n',1)[1].split('\n## ',1)[0].strip()


def render():
    pages = {}
    links = [('edge','E.D.G.E. · Daily intelligence'), ('copo','Court of Public Opinion'),
             ('community-governance','Community governance'), ('sandola','Sandola · Value exchange'),
             ('dad','Dollar a Day'), ('dads','Dollar A Day Society')]
    extra = []
    for file in sorted((repo/'nodes').glob('*/README.md')):
        slug = file.parent.name
        if slug == 'sandola':
            continue
        text = file.read_text()
        title = text.splitlines()[0][2:]
        focus = next(h for h in ['Scope','Pilot Focus','Current Focus'] if '## '+h+'\n' in text)
        points = [line[2:] for line in section(text,focus).splitlines() if line.startswith('- ')]
        body = '<h2>'+focus+'</h2><ul>'+''.join('<li>'+escape(p)+'</li>' for p in points)+'</ul>'
        if not points:
            body = '<h2>'+focus+'</h2><p>'+escape(section(text,focus))+'</p>'
        if slug == 'dollar-a-day':
            body += cards(links[-2:])
        body += '<a class="cta" href="/lock/">Record an idea →</a>'
        html = page(title,section(text,'Asset ID'),section(text,'Purpose'),body)
        pages[f'nodes/{slug}/index.html'] = html
        if slug == 'governance':
            pages['community-governance/index.html'] = html
        else:
            extra.append(('nodes/'+slug,title))
    copo = (repo/'nodes/COPO.md').read_text()
    pages['copo/index.html'] = page('Court of Public Opinion','COPO',section(copo,'Purpose').splitlines()[0],
        '<h2>From question to public record</h2><p>'+escape(section(copo,'I2A flow'))+
        '</p><p>Separate evidence from outstanding questions. Give those involved a chance to respond.</p>'
        '<a class="cta" href="/lock/">Record a private idea →</a>')
    pages['edge/index.html'] = page('Daily intelligence','E.D.G.E.',
        'Track a claim from its first source through independent reporting and later corrections.',
        '<h2>Review a signal</h2><ol><li>Save the headline, publication date and original link.</li>'
        '<li>Identify who made the claim and who reported it.</li><li>Check independent sources and record uncertainty.</li></ol>'
        '<p>A record preserves the claim. Verification of its contents needs separate evidence.</p>'
        '<a href="https://github.com/ajfisherco/Ipmdb/tree/68e8e7faa163b2a3351ebf4c4a3283df2a9cef55/edge/seed/v1">September 5, 2026 · Archive</a>'
        '<a class="cta" href="/lock/">Record a signal →</a>')
    pages['nodes/index.html'] = page('Explore the nodes','IPMdb.ai',
        'Choose a subject or project, then use LOCK to record a private idea.',
        cards(links)+'<h2>Project areas</h2>'+cards(extra))
    sandola = (repo/'nodes/sandola/index.html').read_text().replace('</main>',nav+'</main>')
    pages['sandola/index.html'] = pages['nodes/sandola/index.html'] = sandola
    pages['nodes/copo/index.html'] = pages['copo/index.html']
    pages['nodes/edge/index.html'] = pages['edge/index.html']
    dad = (repo/'dad/index.html').read_text()
    dad = re.sub(r'url\([^)]+\)', 'linear-gradient(135deg,#456881,#071522)', dad)
    dad = dad[:dad.index('<a class="cta"')] + '<a class="cta" href="/dads/">Explore DAD Society</a>' + dad[dad.index('<div class="tagline"'):]
    pages['dad/index.html'] = dad.split('<section class="fine">')[0] + """
<section class="fine"><p>Staging preview · Contributions are disabled.</p>
<a href="/dad/ledger.html">Public record</a></section>""" + nav + '</body></html>'
    society = (repo/'dad/society.html').read_text()
    society = re.sub('<section class="card" id="join-form">.*?</section>',
        '<section class="card" id="join-form"><h2>Membership</h2><p>Applications are closed in staging.</p></section>',society,flags=re.S)
    society = society.split('<script>')[0].replace(' onclick="goJoin(event)"','').replace('Join membership','Membership information')
    pages['dad/society.html'] = society + nav + '</body></html>'
    pages['dads/index.html'] = (repo/'dads/index.html').read_text()
    ledger = (repo/'dad/ledger.html').read_text()
    pages['dad/ledger.html'] = re.sub('<a [^>]*href="mailto:[^"]*"[^>]*>.*?</a>', '', ledger, flags=re.S).replace('</body>',nav+'</body>')
    pages['dad/assets/ajfco-link-mark.svg'] = (repo/'dad/assets/ajfco-link-mark.svg').read_text()
    for name, html in list(pages.items()):
        if name.endswith('.html'):
            slug = name.split('/')[-2]
            if name.startswith('dad/society'): slug = 'dads'
            pages[name] = html.replace('href="/lock/"', f'href="/lock/?node={slug}"')
    return pages
