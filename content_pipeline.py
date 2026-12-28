"""Shared document registry and safe build-time journal publishing (stdlib only)."""
from pathlib import Path
from html import escape
import json, re, datetime

TYPES = {
 'manual.pdf': 'Руководство по эксплуатации',
 'drawing.pdf': 'Габаритный чертёж (PDF)',
 'drawing.dxf': 'Габаритный чертёж (DXF)',
 'model.rfa': 'Модель Revit',
 'model.step': 'Модель STEP',
 'specification.xlsx': 'Спецификация',
 'modbus.pdf': 'Карта регистров Modbus',
 'snmp.mib': 'MIB-файл SNMP',
 'derating.pdf': 'Диаграммы производительности',
 'certificate.pdf': 'Сертификаты'
}
COMMON = {
 'catalog.pdf':'Общий каталог', 'survey.xlsx':'Опросный лист',
 'specifications.xlsx':'Характеристики моделей',
 'outdoor-manual.pdf':'Руководство наружных блоков',
 'winter-kit-manual.pdf':'Руководство низкотемпературного комплекта',
 'certificates.pdf':'Сертификаты линейки'
}

def check_file(root, rel):
 root = Path(root).resolve()
 if Path(rel).is_absolute() or '..' in Path(rel).parts:raise ValueError('Unsafe document path: '+rel)
 p = root / rel
 if any(q.is_symlink() for q in [p, *p.parents] if q != root and root in q.parents):
  raise ValueError('Symlinked document is forbidden: ' + rel)
 if not p.exists(): return False
 if not p.is_file(): raise ValueError('Document must be a regular file: ' + rel)
 if p.suffix.lower() == '.pdf' and not p.read_bytes().startswith(b'%PDF-'):
  raise ValueError('Invalid PDF: ' + rel)
 return True

def document_registry(root):
 root = Path(root)
 text = (root/'js/06-module.js').read_text(encoding='utf-8')
 records=[]
 for ident, path in re.findall(r"'([a-z]+-\d+)': '(brochures/[^']+\.pdf)'", text):
  series = {'ir':'Струна','s':'Фотон','l':'Бозон'}[ident.split('-')[0]]
  label='Импульс '+series+'-'+ident.split('-')[1]
  records.append({'id':ident,'series':series,'name':label,'brochure':path,'kind':'Буклет'})
 for model in json.loads((root/'brochures/kvant.json').read_text(encoding='utf-8'))['models']:
  ident=model['file'].removeprefix('impuls_').removesuffix('_brochure.pdf').replace('_','-')
  records.append({'id':ident,'series':'Квант','name':model['name'],'brochure':'brochures/'+model['file'],'kind':'Техническая справка'})
 if len({m['id'] for m in records}) != len(records): raise ValueError('Duplicate document model id')
 for m in records:
  if not check_file(root,m['brochure']):raise ValueError('Missing brochure: '+m['brochure'])
  m['files']=[{'label':m['kind'],'path':m['brochure']}]
  m['missing']=[]
  for filename,label in TYPES.items():
   path='downloads/'+m['id']+'/'+filename
   if check_file(root,path):m['files'].append({'label':label,'path':path})
   else:m['missing'].append({'label':label,'path':path})
 common=[]
 for filename,label in COMMON.items():
  path='downloads/common/'+filename
  common.append({'label':label,'path':path,'available':check_file(root,path)})
 return {'schema':1,'models':records,'common':common}

def div_end(text,start):
 depth=0
 for match in re.finditer(r'</?div\b[^>]*>',text[start:]):
  depth += -1 if match.group().startswith('</') else 1
  if depth==0:return start+match.end()
 raise ValueError('Unbalanced div')

def a_link(label,path):
 return '<a class="doc-link" href="'+escape(path,quote=True)+'" download>'+escape(label)+'</a>'

def render_docs(text,root,registry):
 cards=[]
 for series in ['Квант','Струна','Фотон','Бозон']:
  items=''.join('<li><span>'+escape(m['name'])+'</span>'+a_link('Скачать PDF',m['brochure'])+'</li>' for m in registry['models'] if m['series']==series)
  note='Технические справки; формат отличается от продающих буклетов.' if series=='Квант' else 'Продающие буклеты моделей.'
  cards.append('<div class="card"><h3>Серия '+series+'</h3><p class="hint">'+note+'</p><ul class="doc-list">'+items+'</ul></div>')
 marker='<div class="section" id="brochures">'
 start=text.index(marker);end=div_end(text,start)
 block=marker+'<h2>Буклеты — готовые PDF</h2><p class="lead">Все серии в одном каталоге. Готовые файлы скачиваются напрямую; технические справки «Квант» отмечены отдельно по типу документа.</p><div class="cards doc-cards">'+''.join(cards)+'</div></div>'
 text=text[:start]+block+text[end:]
 start=text.index('<section class="site-page" id="page-downloads"');end=text.index('</section>',start)+len('</section>')
 rows=[]
 for m in registry['models']:
  links=''.join(a_link(f['label'],f['path']) for f in m['files'])
  rows.append('<article class="card doc-model" data-doc-series="'+m['series']+'" data-doc-name="'+escape(m['name'].lower(),quote=True)+'"><h3>'+escape(m['name'])+'</h3><div class="doc-actions">'+links+'</div><p class="hint">'+('Дополнительные документы пока не добавлены.' if len(m['files'])==1 else 'Доступны загруженные документы.')+'</p></article>')
 common=''.join('<li><span>'+escape(f['label'])+'</span>'+(a_link('Скачать',f['path']) if f['available'] else '<span class="doc-unavailable">Файл пока не добавлен</span>')+'</li>' for f in registry['common'])
 block="""<section class="site-page" id="page-downloads" hidden>
 <h1 class="page-title">Центр загрузок</h1><p class="lead">Прямые ссылки на имеющиеся файлы. Отсутствующие руководства, чертежи и модели не выдаются за готовые документы.</p>
 <div class="doc-filters"><label>Серия <select id="docSeries"><option value="">Все серии</option><option>Квант</option><option>Струна</option><option>Фотон</option><option>Бозон</option></select></label><label>Поиск модели <input id="docSearch" type="search" placeholder="Например, Струна-12"></label></div>
 <p id="docResults" class="hint" role="status" aria-live="polite"></p><div class="cards doc-cards" id="docModels">"""+''.join(rows)+'</div><div class="section"><h2>Общие документы</h2><ul class="doc-list">'+common+'</ul></div></section>'
 text=text[:start]+block+text[end:]
 payload=json.dumps(registry,ensure_ascii=False).replace('<', chr(92)+'u003c')
 return insert_before_last(text,'</body>','<script type="application/json" id="documentRegistry">'+payload+'</script>')

def journal_entries(root):
 folder=Path(root)/'content/journal'
 if folder.is_symlink(): raise ValueError('Symlinked journal folder')
 entries=[]
 for p in sorted(folder.glob('*.json')):
  if p.is_symlink():raise ValueError('Symlinked article')
  if not re.fullmatch(r'[a-z0-9][a-z0-9-]*',p.stem):raise ValueError('Invalid article filename: '+p.name)
  d=json.loads(p.read_text(encoding='utf-8'))
  if d.get('draft',False) is True:continue
  if 'draft' in d and not isinstance(d['draft'],bool):raise ValueError('draft must be boolean')
  for key in ['title','date','summary']:
   if not isinstance(d.get(key),str) or not d[key].strip():raise ValueError(p.name+': missing '+key)
  datetime.date.fromisoformat(d['date'])
  for key in ['body','tags']:
   if not isinstance(d.get(key),list) or not all(isinstance(s,str) and s.strip() for s in d[key]):raise ValueError(p.name+': invalid '+key)
  entries.append(dict(d,slug=p.stem))
 return sorted(entries,key=lambda d:(d['date'],d['slug']),reverse=True)

def render_journal(text,root):
 entries=journal_entries(root)
 start=text.index('<section class="site-page" id="page-journal"');end=text.index('</section>',start)+len('</section>')
 index=''.join('<li><a href="#journal" data-journal-target="article-'+d['slug']+'">'+escape(d['title'])+'</a></li>' for d in entries)
 articles=[]
 for d in entries:
  articles.append('<article class="section journal-article" id="article-'+d['slug']+'"><h2 tabindex="-1">'+escape(d['title'])+'</h2><p class="hint"><time datetime="'+d['date']+'">'+escape(d['date'])+'</time> · '+escape(' · '.join(d['tags']))+'</p><p class="lead">'+escape(d['summary'])+'</p>'+''.join('<p>'+escape(s)+'</p>' for s in d['body'])+'</article>')
 block='<section class="site-page" id="page-journal" hidden><h1 class="page-title">Журнал: инженерные материалы</h1><p class="lead">Практические материалы по выбору и эксплуатации прецизионного кондиционирования.</p><nav aria-label="Статьи журнала"><ul>'+index+'</ul></nav>'+''.join(articles)+'</section>'
 return text[:start]+block+text[end:]

def enrich_site(text,root):
 registry=document_registry(root)
 text=render_journal(render_docs(text,root,registry),root)
 style=(Path(root)/'css/content.css').read_text(encoding='utf-8')
 script=(Path(root)/'js/content.js').read_text(encoding='utf-8')
 text=text.replace('</head>','<style>'+style+'</style></head>',1)
 return insert_before_last(text,'</body>','<script>'+script+'</script>')


def insert_before_last(text,tag,content):
 before,sep,after=text.rpartition(tag)
 if not sep:raise ValueError('Missing closing tag: '+tag)
 return before+content+sep+after
