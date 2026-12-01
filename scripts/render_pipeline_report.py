"""Render the Markdown pipeline report as the local HTML reading edition.

Run python3 scripts/render_pipeline_report.py from the repository root, or
invoke this file by absolute path from another working directory. No third-party
packages are required. The source and output resolve relative to this script.
"""
from pathlib import Path
import re,html
root=Path(__file__).resolve().parents[1]
source=(root/'docs/PIPELINE_REPORT_V4.md').read_text()
lines=source.splitlines(); toc=[]
def slug(s):return re.sub(r'[^a-z0-9]+','-',s.lower()).strip('-')
def inline(s):
 s=html.escape(s)
 placeholders=[]
 def keep(m,tag):
  placeholders.append(tag(m));return f'\x00{len(placeholders)-1}\x00'
 s=re.sub(r'`([^`]+)`',lambda m:keep(m,lambda x:'<code>'+x[1]+'</code>'),s)
 def link(m):
  url, separator, title=m[2].partition(" &quot;")
  attribute=(' title="'+title.removesuffix("&quot;")+'"') if separator else ""
  if not url.startswith(('../','http','#')):url='../docs/'+url
  return '<a href="'+url+'"'+attribute+'>'+m[1]+'</a>'
 s=re.sub(r'\[([^\]]+)\]\(([^)]+)\)',lambda m:keep(m,link),s)
 s=re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',s)
 s=re.sub(r'\*([^*]+)\*',r'<em>\1</em>',s)
 for i,v in reversed(list(enumerate(placeholders))):s=s.replace(f'\x00{i}\x00',v)
 return s
out=[];i=0
while i<len(lines):
 line=lines[i]
 if not line.strip():i+=1;continue
 if line.startswith('# '):i+=1;continue
 if line.startswith('## '):
  title=line[3:];ident=slug(title);toc.append((ident,title));out.append(f'<h2 id="{ident}">{inline(title)}</h2>');i+=1;continue
 if line.startswith('```'):
  language=line[3:];block=[];i+=1
  while i<len(lines) and not lines[i].startswith('```'):block.append(lines[i]);i+=1
  i+=1
  if language=='mermaid':
   stages=[('Evidence','Cached tables, definitions and policies'),('Demographics','County, age, registered sex and legal status'),('Joint identity','Names and family birthplaces'),('Full population','Eligible properties and modeled dependencies'),('100 selected IDs','A sample from the persisted population'),('Life and prose','Work, history and eleven written fields'),('Validation','Preserve receipts and inspect meaning'),('Population atlas','Full-draw charts, lookup and biographies')]
   out.append('<figure class="guide-flow"><div>'+''.join('<article><span>'+html.escape(a)+'</span><p>'+html.escape(b)+'</p></article>' for a,b in stages)+'</div><figcaption>Statistical construction precedes narrative generation. The population remains available without biographies.</figcaption></figure>')
  else:out.append('<pre><code>'+html.escape('\n'.join(block))+'</code></pre>')
  continue
 if line.startswith('|'):
  rows=[]
  while i<len(lines) and lines[i].startswith('|'):
   cells=[x.strip() for x in lines[i].strip().strip('|').split('|')]
   if not all(re.fullmatch(r'[-: ]+',c) for c in cells):rows.append(cells)
   i+=1
  out.append('<div class="guide-table"><table><thead><tr>'+''.join('<th scope="col">'+inline(c)+'</th>' for c in rows[0])+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+inline(c)+'</td>' for c in r)+'</tr>' for r in rows[1:])+'</tbody></table></div>');continue
 if re.match(r'^(- |\d+\. )',line):
  ordered=bool(re.match(r'^\d+\.',line));tag='ol' if ordered else 'ul';items=[]
  while i<len(lines):
   m=re.match(r'^(?:- |\d+\. )(.*)',lines[i])
   if not m:break
   item=[m[1]];i+=1
   while i<len(lines) and lines[i].startswith('  '):item.append(lines[i].strip());i+=1
   items.append(' '.join(item))
  out.append('<'+tag+'>'+''.join('<li>'+inline(s)+'</li>' for s in items)+'</'+tag+'>');continue
 paragraph=[]
 while i<len(lines) and lines[i].strip() and not re.match(r'^(#|\||```|- |\d+\. )',lines[i]):paragraph.append(lines[i]);i+=1
 if paragraph:out.append('<p>'+inline(' '.join(paragraph))+'</p>')
 else:i+=1
css='''
.guide-shell{display:grid;grid-template-columns:230px minmax(0,1fr);gap:54px;padding-top:45px;padding-bottom:70px}.guide-header{padding:48px 0 24px;border-bottom:1px solid var(--line)}.guide-header h1{font-size:clamp(2.8rem,5vw,4.4rem);max-width:1000px}.guide-header p{color:var(--muted);max-width:850px;font-size:1.04rem}.guide-header .eyebrow{font-size:.75rem;color:var(--teal)}.guide-nav{position:sticky;top:118px;align-self:start;font-size:.81rem}.guide-nav summary{font-weight:700;color:var(--ink);margin-bottom:13px}.guide-nav a{display:block;color:var(--muted);text-decoration:none;padding:7px 0;line-height:1.45}.guide-nav a:hover{color:var(--teal)}.prose{min-width:0;max-width:960px}.prose>p,.prose li{font-size:1rem;line-height:1.85;color:#385360}.prose>p{margin:0 0 22px}.prose>h2{font-size:2.2rem;margin:50px 0 22px;padding-top:8px;scroll-margin-top:110px}.prose>h2:first-of-type{margin-top:30px}.prose ul,.prose ol{padding-left:22px;margin:20px 0 30px}.prose li{padding-left:6px;margin:12px 0}.prose code{font: .84em/1.6 ui-monospace,monospace;background:#e8f0f1;padding:2px 5px;border-radius:4px;overflow-wrap:anywhere}.prose pre{padding:20px 24px;background:var(--navy);color:#e0eded;border-radius:9px;white-space:pre-wrap;overflow:auto;line-height:1.8}.prose pre code{background:none;color:inherit;padding:0}.guide-table{overflow:auto;background:white;border:1px solid var(--line);border-radius:10px;margin:25px 0 32px}.guide-table table{border-collapse:collapse;width:100%;font-size:.83rem;line-height:1.7}.guide-table th{text-align:left;color:#176969;background:#eaf4f1;padding:14px 18px;font-size:.78rem}.guide-table td{padding:15px 18px;border-top:1px solid var(--line);vertical-align:top}.guide-table td:first-child{min-width:160px}.guide-table tr:nth-child(even){background:#f8fafb}.guide-flow{margin:25px 0;background:var(--navy);padding:25px;border-radius:15px}.guide-flow>div{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}.guide-flow article{background:#214958;border:1px solid #41626b;border-radius:7px;padding:17px 13px}.guide-flow article span{font-size:.84rem;font-weight:650;color:#d4ede8}.guide-flow article p{color:#aac9cf;font-size:.74rem;line-height:1.55;margin:9px 0 0}.guide-flow figcaption{font-size:.75rem;color:#accbd0;margin:20px 0 0;line-height:1.6}.guide-source{font-size:.77rem!important;padding:17px;background:#e9f4f1;border-radius:7px}.guide-top a{font-size:.84rem}.guide-top .button{margin-left:auto}@media(max-width:900px){.guide-shell{grid-template-columns:1fr;gap:15px;padding-top:25px}.guide-nav{position:static;border:1px solid var(--line);border-radius:9px;padding:18px 22px;background:white}.guide-nav details{max-height:230px;overflow:auto}.guide-nav a{padding:5px 0}.guide-flow>div{grid-template-columns:repeat(2,1fr)}.guide-header{padding-top:35px}.prose>h2{scroll-margin-top:145px}}@media(max-width:600px){.guide-header h1{font-size:3rem}.guide-header p{font-size:.95rem}.prose>p,.prose li{font-size:.94rem;line-height:1.85}.prose>h2{font-size:1.9rem;margin-top:35px}.guide-table table{font-size:.76rem;min-width:500px}.guide-table th,.guide-table td{padding:12px}.guide-flow{padding:17px;margin-left:0;margin-right:0}.guide-flow>div{gap:9px}.guide-flow article{padding:13px 10px}.guide-flow article span{font-size:.77rem}.guide-flow article p{font-size:.68rem}.guide-top .button{font-size:.73rem;padding:6px 9px}}
'''
page='''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="The revised Swedish Personas pipeline, from statistical evidence and joint identity draws to Kimi biographies and population exploration."><title>The revised pipeline · Swedish Personas</title><link rel="stylesheet" href="styles.css"><style>'''+css+'''</style></head><body><a class="skip-link" href="#pipeline-content">Skip to report</a><header class="topbar guide-top"><a class="brand" href="index.html"><span class="brand-mark" aria-hidden="true">sp</span><span>Swedish Personas<span class="brand-sub">The pipeline field guide</span></span></a><a class="button secondary small" href="index.html#method">Back to the atlas</a></header><main><section class="guide-header"><p class="eyebrow">Candidate v4 · evidence and methodology</p><h1>From a statistical draw<br>to a written life.</h1><p>A readable account of the revised pipeline: what each step does, what the sources establish, what the models invent, and how the final result can be inspected.</p></section><div class="guide-shell"><nav class="guide-nav" aria-label="Report contents"><details open><summary>In this report</summary>'''+''.join('<a href="#'+a+'">'+html.escape(b)+'</a>' for a,b in toc)+'''</details></nav><article class="prose" id="pipeline-content">'''+''.join(out)+'''<p class="guide-source">Source: <a href="../docs/PIPELINE_REPORT_V4.md">versioned Markdown report</a>. <a href="../docs/RELEASE_NOTES_V4.md">Release notes</a> and the <a href="../reports/release-v4/acceptance-register.json">acceptance register</a> record delivery progress. This page must be regenerated when the source report changes.</p></article></div></main></body></html>'''
(root/'report_v4/pipeline.html').write_text(page)
print('Rendered pipeline.html',(root/'report_v4/pipeline.html').stat().st_size,'bytes',len(toc),'sections')
