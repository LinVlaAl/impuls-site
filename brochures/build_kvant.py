from pathlib import Path
import json,re
from xml.sax.saxutils import escape
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph,Table,TableStyle
from PIL import Image
BASE=Path(__file__).resolve().parent
OUT=BASE;OUT.mkdir(exist_ok=True)
models=json.loads((BASE/'kvant-models.json').read_text())
F=Path('/usr/share/fonts/truetype/dejavu')
for n,f in [('D','DejaVuSans.ttf'),('B','DejaVuSans-Bold.ttf')]:pdfmetrics.registerFont(TTFont(n,str(F/f)))
pdfmetrics.registerFontFamily('D',normal='D',bold='B',italic='D',boldItalic='B')
W,H=A4;M=36;CW=W-2*M
NAVY='#102C45';BLUE='#16648B';TEAL='#007F88';GRAY='#53697A';LIGHT='#EFF5F8'
def text(c,t,x,y,width=CW,size=9,bold=False,color=NAVY):
 st=ParagraphStyle('t',fontName='B' if bold else 'D',fontSize=size,leading=size*1.35,textColor=colors.HexColor(color))
 p=Paragraph(escape(str(t)).replace('\n','<br/>'),st);_,h=p.wrap(width,1000)
 assert y-h>=54,('TEXT_OVERFLOW',t,y,h)
 p.drawOn(c,x,y-h);return y-h
def fmt(v):
 if isinstance(v,(float,int)):return f'{v:g}'.replace('.',',')
 s=str(v).replace('Conventional ','Стандартный: ').replace('Centralized ','Централизованный: ')
 return s.replace('；',' / ')
def data(m,k):
 return next((v for a,v in m['data'].items() if a.strip()==k.strip()),None)
def table(c,rows,y,widths,size=8.3):
 def p(s,b=False):return Paragraph(escape(str(s)).replace('\n','<br/>'),ParagraphStyle('cell',fontName='B' if b else 'D',fontSize=size,leading=size*1.28,textColor=colors.HexColor(NAVY)))
 cells=[[p(a),p(b,True)] for a,b in rows]
 t=Table(cells,colWidths=widths,hAlign='LEFT')
 t.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),9),('RIGHTPADDING',(0,0),(-1,-1),9),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6),('ROWBACKGROUNDS',(0,0),(-1,-1),[colors.HexColor(LIGHT),colors.white]),('LINEBELOW',(0,0),(-1,-1),.3,colors.HexColor('#DCE5EB'))]))
 _,h=t.wrap(CW,1000);assert y-h>=56,('TABLE_OVERFLOW',y,h);t.drawOn(c,M,y-h);return y-h

def frame(c,m,page):
 c.setFillColor(colors.HexColor(NAVY));c.rect(0,H-59,W,59,fill=1,stroke=0)
 c.setFont('B',19);c.setFillColor(colors.white);c.drawString(M,H-36,'ИМПУЛЬС')
 c.setFont('D',8);c.drawRightString(W-M,H-34,'ПРЕЦИЗИОННОЕ ОХЛАЖДЕНИЕ')
 c.setStrokeColor(colors.HexColor('#CEDBE3'));c.line(M,43,W-M,43)
 c.setFillColor(colors.HexColor(GRAY));c.setFont('D',7)
 c.drawString(M,29,m['name']);c.drawRightString(W-M,29,f'Техническая справка  |  {page} / 2')
 c.linkURL('https://linvlaal.github.io/impuls-site/',(M,19,W-M,41),thickness=0)
 return H-80

def image(c,m):
 i={'p':4,'ir':6,'s':10,'l':11}[m['code']]
 if m['code']=='ir':i=8 if m['num']<=30 else 9
 if m['code']=='l' and m['num']>=65:i=12
 im=Image.open(BASE.parent/f'assets/images/img_{i:02}.webp').convert('RGB')
 x=W-M-176;y=505;w=176;h=175
 c.setFillColor(colors.HexColor(LIGHT));c.roundRect(x-6,y-6,w+12,h+12,8,fill=1,stroke=0)
 iw,ih=im.size;r=min(w/iw,h/ih)
 c.drawInlineImage(im,x+(w-iw*r)/2,y+(h-ih*r)/2,iw*r,ih*r)
 text(c,'Оборудование серии «'+m['series']+'»',x,y-12,w,6.8,color=GRAY)

purpose={
'p':('Стоечный модуль охлаждения','Компактное охлаждение серверных стоек, локальных ИТ-зон и edge-площадок. Установка в стойку 19″ приближает источник холода к тепловой нагрузке.'),
'ir':('Межрядный кондиционер','Охлаждение серверных рядов и зон повышенной плотности. Размещение между стойками сокращает путь воздуха от оборудования к теплообменнику.'),
's':('Шкафной кондиционер','Поддержание температурно-влажностного режима в серверных, аппаратных и телекоммуникационных помещениях. Компоновка для локальных инженерных зон.'),
'l':('Кондиционер машинного зала','Охлаждение машинных залов и технических помещений с высокой тепловой нагрузкой. Исполнение и воздухораспределение выбираются под планировку объекта.')}
options=[
('Температура и влажность','Увлажнение, осушение и электрический догрев; поддержание заданных параметров воздуха.'),
('Групповая работа','Ротация по времени и наработке, каскадное включение, автоматический ввод резерва, согласование режимов блоков.'),
('Диспетчеризация','Интеграция с BMS/DCIM, Modbus и SNMP; передача состояния, измерений и аварийных сигналов.'),
('Низкотемпературное исполнение','Комплектация холодильной системы для эксплуатации при расчётной наружной температуре объекта.'),
('Воздухораспределение','Направление подачи и возврата воздуха, присоединение к воздушному тракту; подбор подиума и пленума под схему размещения.'),
('Контроль и датчики','Выносные датчики температуры и влажности, контроль протечки, загрязнения фильтра и внешних аварийных сигналов.'),
('Фильтрация и дренаж','Комплектация фильтрами под условия помещения; организация отвода конденсата, дренажный насос.'),
('Интеграция с инженерными системами','Дистанционный пуск/останов, аварийные контакты и взаимодействие с системами автоматики объекта.')]
for m in models:
 c=canvas.Canvas(str(OUT/m['file']),pagesize=A4)
 c.setTitle(m['name']+' — техническая справка');c.setAuthor('Импульс / ООО «Системотехника»');c.setSubject('Характеристики, функции и заказное исполнение')
 y=frame(c,m,1)
 y=text(c,m['name'],M,y,CW,19,True)-7
 title,desc=purpose[m['code']]
 y=text(c,title,M,y,CW,11,True,BLUE)-15
 y=text(c,desc,M,y,310,9.3)-15
 for label,k,u in [('ХОЛОДОПРОИЗВОДИТЕЛЬНОСТЬ','Cooling capacity, kW','кВт'),('РАСХОД ВОЗДУХА','Airflow, m³/h','м³/ч')]:
  y=text(c,label,M,y,300,7.2,True,GRAY)-4
  y=text(c,fmt(data(m,k))+' '+u,M,y,300,21,True,TEAL)-13
 image(c,m)
 y=477
 y=text(c,'01 / Основные технические характеристики',M,y,CW,11,True,BLUE)-9
 rows=[]
 for name,key in [('Полная холодопроизводительность, кВт','Cooling capacity, kW'),('Расход воздуха, м³/ч','Airflow, m³/h'),('Габариты блока, Ш×Г×В, мм','Indoor unit dimensions (W×D×H), mm'),('Масса внутреннего блока, кг','Indoor unit weight, kg'),('Электропитание','Power supply (V/Ph/Hz)')]: rows.append((name,fmt(data(m,key))))
 fla=str(data(m,'Maximum current, A\nDistribution parameter FLA (A)'))
 vals=re.findall(r'\d+(?:\.\d+)?',fla)
 if len(vals)==2:
  rows.append(('Максимальный ток / FLA, А\nохлаждение / температура и влажность',' / '.join(fmt(float(x)) for x in vals)))
 else:rows.append(('Максимальный ток / FLA, А',fmt(data(m,'Maximum current, A\nDistribution parameter FLA (A)'))))
 rows.append(('Хладагент',fmt(data(m,'Refrigerant type'))))
 rows.append(('Электрический нагрев, кВт¹',fmt(data(m,'Heating capacity, kW'))))
 hum=data(m,'Humidification rate, kg/h')
 if hum not in ['-',None,'']: rows.append(('Увлажнение, кг/ч¹',fmt(hum)))
 y=table(c,rows,y,[CW*.55,CW*.45])-9
 y=text(c,'¹ Нагрев и увлажнение включаются в заказную комплектацию.',M,y,CW,7.4,color=GRAY)-11
 y=text(c,'02 / Отвод тепла',M,y,CW,11,True,BLUE)-8
 if 'No separate' in str(data(m,'Outdoor unit model')):
  y=text(c,'Интегрированное исполнение: отдельный наружный блок не требуется. Отвод тепла от блока организуется в составе воздушного тракта объекта.',M,y,CW,8.5)
 else:
  rows=[('Наружный блок / варианты исполнения',fmt(data(m,'Outdoor unit model'))),('Масса наружного блока, кг',fmt(data(m,'Outdoor unit weight, kg'))),('Габариты наружного блока, мм',fmt(data(m,'Outdoor unit dimensions, mm')))]
  y=table(c,rows,y,[CW*.48,CW*.52],7.6)
 c.showPage()
 y=frame(c,m,2)
 y=text(c,'Функции и заказное исполнение',M,y,CW,18,True)-11
 y=text(c,'Все перечисленные опции доступны при указании в заказе. Выбранные функции, интерфейсы и исполнение фиксируются в спецификации поставки.',M,y,CW,9.4)-17
 y=text(c,'03 / Возможности оборудования',M,y,CW,11,True,BLUE)-9
 y=table(c,options,y,[CW*.32,CW*.68],8.3)-15
 y=text(c,'04 / Инженерная привязка',M,y,CW,11,True,BLUE)-8
 y=text(c,'Рабочую точку выбирают по полной и явной тепловой нагрузке, температуре и влажности возвратного воздуха, наружным условиям и схеме воздушных потоков. Для N+1 проверяют мощность и расход воздуха оставшихся рабочих блоков после расчётного отказа.',M,y,CW,8.5)-12
 y=text(c,'05 / Что указать при заказе',M,y,CW,11,True,BLUE)-8
 y=text(c,'Модель и количество; рабочие условия и нагрузка; схема резервирования; направление воздуха; питание; параметры трассы и размещения наружных блоков; необходимые опции, протоколы и сигналы для диспетчеризации.',M,y,CW,8.5)-13
 y=text(c,'ООО «Системотехника»',M,y,CW,10,True,BLUE)-5
 y=text(c,'+7 (495) 255-03-39  •  info@sstmk.ru  •  www.sstmk.ru',M,y,CW,8.4)-9
 text(c,'Состав поставки, настройки и параметры выбранного исполнения фиксируются в согласованной спецификации.',M,y,CW,7.1,color=GRAY)
 c.save()
print('BUILT',len(models),'PDF; 2 pages each')
