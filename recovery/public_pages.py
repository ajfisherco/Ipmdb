"""Build read-only landing pages from a local copy of the R02 homepage."""
from pathlib import Path
from html import escape
from zipfile import ZipFile, ZIP_DEFLATED
import re
import sys
from landings import repo, section

def generate(site):
    home = (site/'index.html').read_text()
    before, rest = home.split('<main id="landings" tabindex="-1">')
    footer = rest.split('</main>')[1]
    icons = dict(re.findall(r'class="landing" href="/([^/]+)/"><span class="emblem" aria-hidden="true">(.*?)</span>', home))
    icons['dad'] = '<img src="/_ipmdb-home-r02/dad.webp" width="66" height="66" alt="">'
    icons['login'] = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><circle cx="12" cy="7" r="4"/><path d="M3 21v-2a9 7 0 0 1 18 0v2"/></svg>'
    style = """
    <style>
    main{padding:16px 14px 30px;overflow:auto;overflow-wrap:anywhere}
    .trail,.links{display:flex;gap:10px;flex-wrap:wrap;justify-content:space-between}
    .trail a{color:#bbd8ef;font-weight:750;font-size:14px;padding:7px 0}
    .hero{display:flex;align-items:center;gap:16px;margin:13px 0 18px}
    .hero .emblem{width:74px;min-width:62px;min-height:66px}
    h1{font-size:clamp(21px,5.8vw,34px);line-height:1.08;margin:4px 0;letter-spacing:-.025em}
    .hero small,article small{color:#e7c881;font-size:12px;font-weight:850;letter-spacing:.1em}
    p{font-size:17px;line-height:1.48;color:#d0e2f2;margin:8px 0 18px}
    article{background:linear-gradient(130deg,#122c43,#091622);border:1px solid #52799b;border-radius:14px;padding:18px;margin:14px 0}
    article h2{font-size:20px;margin:8px 0}
    article p{font-size:16px;margin-bottom:0}
    .links a{flex:1 1 135px;text-align:center;padding:14px 9px;border:1px solid #658eaf;border-radius:10px;background:#10293f;font-weight:800}
    .links a:first-child{background:#e8cb89;color:#071522;border-color:#ffdf9f}
    .links a:hover,.trail a:hover{filter:brightness(1.18);text-decoration:underline}
    .note{font-size:14px;color:#b5cade;margin-top:16px}
    .green article{background:#0b211b;border-color:#63916f}
    .green .links a:first-child{background:#b6f1cb;border-color:#b6f1cb}
    </style>"""
    files = {}


    def page(path,title,tag,intro,panels,links,note='',icon=None):
        icon = icon or path
        header = before.replace('<title>IPMdb.ai · Ideas 2 Assets</title>', '<title>'+escape(title)+' · IPMdb.ai</title>').replace('</head>',style+'</head>')
        body = '<main id="landings" tabindex="-1" class="'+('green' if icon=='dad' else 'blue')+'">'
        body += '<nav class="trail"><a href="/">‹ Home</a><a href="/nodes/">All nodes ›</a></nav>'
        body += f'<div class="hero"><span class="emblem" aria-hidden="true">{icons[icon]}</span><div><small>{escape(tag)}</small><h1>{escape(title)}</h1></div></div><p>{escape(intro)}</p>'
        for label,heading,detail in panels:
            body += f'<article><small>{escape(label)}</small><h2>{escape(heading)}</h2><p>{escape(detail)}</p></article>'
        body += '<nav class="links">'+''.join(f'<a href="{escape(url)}">{escape(text)} ›</a>' for url,text in links)+'</nav>'
        if note:
            body += '<p class="note">'+escape(note)+'</p>'
        end = footer
        if path=='dad':
            end = footer.replace('href="/dad/"','href="/dads/"').replace('DOLLAR A DAY','DAD SOCIETY').replace('$1/DAY = ONE GOAL: END HOMELESSNESS','Explore membership and community service')
        node = path.split('/')[-1]
        if path not in ('lock','discover','ledger','login'):
            body = body.replace('href="/lock/"',f'href="/lock/?node={node}"')
            body = body.replace('All nodes ›</a></nav>',f'All nodes ›</a></nav><nav class="trail"><a href="/login/">DOER</a><a href="/lock/?node={node}">LOCK +</a><a href="/discover/">DISCOVER</a><a href="/ledger/">LEDGER</a></nav>')
        files[path+'/index.html'] = header+body+'</main>'+end


    sample = 'Illustrative example only. No personal information or records are collected.'
    page('about','IPMdb.ai','IDEAS 2 ASSETS','Follow an idea from its first description to a documented project.',
        [('IDEA','Record the starting point','Describe the problem, your contribution and what you would like to test.'),
         ('ALIGN','Find the right node','Explore related projects and identify the people and evidence needed to move forward.'),
         ('ASSET','Keep a traceable record','Connect versions, decisions and evidence. A record alone does not establish legal ownership.')],
        [('/login/','Meet DOER'),('/nodes/','All nodes')],icon='ledger')
    page('login','DOER','YOUR WORKSPACE','A DOER is the person behind an idea. Follow a sample project through LOCK, DISCOVER and LEDGER.',
        [('ACCOUNT ACCESS','Sign-up and sign-in are offline','You can explore the example without an account. Private workspaces will open after authentication is verified.')],
        [('/lock/','Explore LOCK'),('/about/','About IPMdb.ai')],icon='login')
    page('lock','LOCK','01 / RECORD IDEAS','Describe the idea in your own words. Include enough detail to distinguish it from earlier work.',
        [('SAMPLE IDEA · 001','A folding repair bench','Build a wall-mounted workbench that folds flat so a small community workshop can double as a classroom.')],
        [('/discover/','Find this idea'),('/nodes/fabrication-prototyping/','Fabrication')],sample)
    page('discover','DISCOVER','02 / FIND IDEAS','Explore how a project can be found by its title, subject or record ID.',
        [('SAMPLE RESULT · 001','A folding repair bench','Fabrication & Prototyping · Community workshop · Folding furniture')],
        [('/ledger/','View sample record'),('/lock/','Back to LOCK')],sample)
    page('ledger','LEDGER','03 / VERIFY RECORDS','A verification check compares the saved record with its original integrity seal.',
        [('SAMPLE RECORD · 001','A folding repair bench','Status · Example only. No live verification has been performed. A matching seal indicates unchanged content, not proof of authorship.')],
        [('/discover/','Back to DISCOVER'),('/nodes/','Explore nodes')],sample)
    page('edge','E.D.G.E.','DAILY INTELLIGENCE','Follow a public claim from the first report through corroboration and corrections.',
        [('ARCHIVE · 05 SEP 2026','Prospecting the Record','Explore five attributed entries. Compare the original claimant, reporting source and supporting evidence before relying on a headline.')],
        [('https://github.com/ajfisherco/Ipmdb/tree/68e8e7faa163b2a3351ebf4c4a3283df2a9cef55/edge/seed/v1','Open archive'),('/copo/','COPO')])
    page('copo','COPO','COURT OF PUBLIC OPINION','Organize a public-interest question into a record people can review.',
        [('CASE CHECKLIST','What can be shown?','State the claim, identify the source and separate confirmed facts from open questions.'),
         ('RIGHT OF REPLY','What happened next?','Keep the response, corrections and outcome alongside the original evidence.')],
        [('/edge/','Research a claim'),('/community-governance/','Governance')])
    page('community-governance','GOVERNANCE','COMMUNITY DECISIONS','Make it clear who proposed a change, who was consulted and how a decision was reached.',
        [('EXAMPLE PROPOSAL','Shared workshop hours','Publish the proposed hours, invite feedback from residents and volunteers, then record the decision and review date.')],
        [('/nodes/governance/','Node scope'),('/dads/','DAD Society')])
    page('sandola','SANDOLA','VALUE EXCHANGE','Sandola 2.0 explores how value moves between participants in a project.',
        [('CONCEPT · VALUE IN MOTION','Follow a contribution','Identify what was contributed, who received it and how both sides acknowledged the exchange.')],
        [('https://github.com/ajfisherco/Ipmdb/issues/15','Original record'),('/nodes/economic-development/','Economic development')],'Concept only. No transfers or transactions are available.')
    page('dad','DOLLAR A DAY','ONE GOAL · END HOMELESSNESS','Small daily contributions can support practical housing work, one community at a time.',
        [('THE IDEA','$1 a day adds up','One hundred people contributing one dollar a day for thirty days would generate $3,000 before costs. This is an illustration, not a fundraising total.')],
        [('/dads/','DAD Society'),('/dad/record/','Public record')],'Contributions are currently closed.')
    page('dads','DAD SOCIETY','DOLLAR A DAY SOCIETY','DADS is the proposed organizing body for Dollar a Day.',
        [('LOCAL PARTICIPATION','Help build a housing pathway','Community members can identify partners, coordinate services and help document placements and ongoing support.'),
         ('ACCOUNTABILITY','Follow decisions and outcomes','The proposed public record tracks contributions, allocations and measurable housing outcomes.')],
        [('/dad/','Dollar a Day'),('/dad/record/','Public record')],'Membership applications are currently closed.',icon='dad')
    page('dad/record','PUBLIC RECORD','DOLLAR A DAY','Follow the proposed reporting process for community contributions and housing outcomes.',
        [('REPORTING PLAN','Contributions → Allocations → Outcomes','Record amounts received, approvals, intended use and completed work without publishing private household information.')],
        [('/dad/','Dollar a Day'),('/dads/','Society')],'No live financial totals are displayed.',icon='dad')
    links = [('/'+s+'/',t) for s,t in [('edge','E.D.G.E.'),('copo','COPO'),('community-governance','Governance'),('sandola','Sandola'),('dad','Dollar a Day'),('dads','DAD Society')]]
    for source in sorted((repo/'nodes').glob('*/README.md')):
        slug = source.parent.name
        if slug=='sandola':
            continue
        text = source.read_text()
        title = text.splitlines()[0][2:]
        focus = next(h for h in ['Scope','Current Focus','Pilot Focus'] if '## '+h+'\n' in text)
        items = section(text,focus).replace('\n- ',' · ').removeprefix('- ')
        page('nodes/'+slug,title,section(text,'Asset ID'),section(text,'Purpose'),
             [('PROJECT AREA',focus,items)],[('/nodes/','All nodes'),('/lock/','Explore LOCK')],icon='dad' if slug=='dollar-a-day' else 'community-governance')
        links.append(('/nodes/'+slug+'/',title))
    page('nodes','ALL NODES','IPMdb.ai','Explore the projects and communities behind Ideas 2 Assets.',[],links,icon='discover')
    for alias,target in [('nodes/sandola/index.html','sandola'),('nodes/copo/index.html','copo'),('nodes/edge/index.html','edge'),('dad/society.html','dads'),('dad/ledger.html','dad/record')]:
        files[alias] = files[target+'/index.html']
    return files


if __name__ == "__main__":
    site = Path(sys.argv[1])
    files = generate(site)
    with ZipFile(site/'IPMdb-Landings-R03.zip','w',ZIP_DEFLATED) as archive:
        for name,html in files.items():
            dest = site/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_text(html)
            archive.writestr(name,html)
            entry = archive.getinfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
    print(len(files),'pages')
