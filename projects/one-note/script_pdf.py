"""An original podcast excerpt, edit cues and research note."""
import json,wave,math
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics as f
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
import array
root=Path(__file__).absolute().parent
out=root/'Odna-nota.pdf'
cues=json.loads((root/'timing.json').read_text(encoding="utf-8"))
w,h=596,842
p=Canvas(str(out),pagesize=(w,h),pageCompression=1)
p.setTitle('Сколько нот сыграл музыкант?')
p.setAuthor('Елисей')
p.setSubject('Демонстрационный сценарий научно-популярного подкаста. Читка синтетическим голосом.')
for face,file in [('Reg','segoeui.ttf'),('B','seguisb.ttf'),('Black','segoeuib.ttf'),('Num','consola.ttf')]:
    f.registerFont(TTFont(face,'C:/Windows/Fonts/'+file))
ink='#182C44';muted='#465D74';blue='#145DBB';orange='#AF441C';cream='#F7F9FA';rule='#C9D5E1'
def txt(x,y,s,face='Reg',size=12,col=ink,align='left',limit=None):
    if limit:assert f.stringWidth(s,face,size)<=limit,(s,limit)
    p.setFont(face,size)
    p.setFillColor(HexColor(col))
    (p.drawRightString if align=='right' else p.drawString)(x,y,s)
def wrap(x,y,s,area=512,face='Reg',size=12.4,step=17.7,col=ink):
    for line in simpleSplit(s,face,size,area):
        txt(x,y,line,face,size,col)
        y-=step
    return y
def line(x,y,z,color=rule):
    p.setLineWidth(.66);p.setStrokeColor(HexColor(color));p.line(x,y,z,y)
def addr(x,y,title,url,size=11):
    txt(x,y,title,'B',size,blue)
    d=f.stringWidth(title,'B',size)
    line(x,y-2,x+d,blue)
    p.linkURL(url,(x,y-4,x+d,y+size+2),relative=0,thickness=0)
with wave.open(str(root/'scratch.wav')) as q:
    a=array.array('h',q.readframes(q.getnframes()))[::2]
bars=185
step=len(a)//bars
def head(n,title):
    p.setFillColor(HexColor(cream));p.rect(0,0,w,h,stroke=0,fill=1)
    txt(40,804,'ЕЛИСЕЙ    /    НАУЧПОП НА СЛУХ','B',10.4,blue)
    txt(556,804,'0'+str(n)+'   /   03','Num',11,muted,'right')
    txt(39,752,title,'Black',26.25,ink,limit=516)
    for i in range(bars):
        b=a[i*step:(i+1)*step]
        amplitude=2.1+min(11.9,10.5*(sum(q*q for q in b)/len(b))**.5/5160)
        c=orange if (i<89 and n==1) or (i>=89 and n==2) else blue if n==3 else '#93ACC5'
        p.setStrokeColor(HexColor(c));p.setLineWidth(1.48)
        x=41+i*514/(bars-1);p.line(x,722-amplitude,x,722+amplitude)
    line(40,56,556)
    txt(40,31,'ДЕМОНСТРАЦИЯ    /    ЧИТКА СИНТЕТИЧЕСКИМ ГОЛОСОМ','B',9,muted)
    txt(556,30,'02:18','Num',12,blue,'right')
def stamp(v):
    secs=round(v)
    return f'{secs//60:02}:{secs%60:02}'
def block(indices,y,fx=None):
    ts=cues[indices[0]-1]['start']
    txt(40,y,stamp(ts),'Num',12,muted)
    content=' '.join(cues[k-1]['text'] for k in indices)
    y=wrap(101,y,content,453,'Reg',12.6,17.9)
    if fx:
        y=wrap(101,y-1,fx,453,'B',10.8,15.4,orange)
    return y-(11.5 if indices[0]>=10 else 16.8)
head(1,'Сколько нот сыграл музыкант?')
txt(40,680,'Сценарий для одного голоса','B',13.5,ink)
txt(556,681,'Ремарки выделены цветом','Reg',10.7,muted,'right')
y=642
for inds,cue in [
([1],'Поезд проходит слева направо. Нота плавно снижается.'),
([2],'Коротко повторить верхний звук.'),
([3],'Повторить нижний.'),
([4],'Та же труба, одна ровная нота. Стук колёс оставить.'),
([5],'Три коротких звука отбивки.'),
([6],None),
([7],None),
([8],'Дальний сигнал тонет в шуме паровоза.'),
([9],'Пауза. Стук колёс на мгновение возвращается.')]:
    y=block(inds,y,cue)
print('p1 last',y);assert y>32
p.showPage()
head(2,'Два хлопка и одна секунда')
txt(40,680,'Задача для слушателя','B',13.5,ink)
txt(556,681,'Скорость поезда в примере условная','Reg',10.7,muted,'right')
y=642
for inds,cue in [
([10],'Оборвать стук колёс перед второй фразой.'),
([11],'Два хлопка с интервалом ровно в секунду.'),
([12],None),
([13],'Дать две секунды на ответ.'),
([14],'Те же хлопки, теперь через 0,9 секунды.'),
([15],None),
([16],None),
([17],'Ровная нота на фоне колёс.'),
([18],'Слышно, как тон меняется при проезде поезда.'),
([19],'Выдержать полсекунды.'),
([20],'Одна нота, затем финальная отбивка.')]:
    y=block(inds,y,cue)
print('p2 last',y);assert y>32
p.showPage()
head(3,'От замысла до записи')
def sub(y,t):
    txt(40,y,t,'Black',15,ink)
def para(y,t):
    return wrap(40,y,t,513,'Reg',12,17.5)
sub(679,'Елисей   /   сценарии и редактура')
y=para(653,'Работаю с научно-популярными и техническими темами. Для этого примера выбрал сюжет, сверил его с отчётом об опыте, написал реплики и собрал звуковые сцены. Мне интересна проектная работа над выпуском или мини-сезоном.')
y=para(y-6,'Это самостоятельная проба. В технической читке звучит синтезированный голос Piper, модель Denis. Труба, стук колёс и хлопки созданы для этого фрагмента. Запись показывает хронометраж и места для звуковых подсказок.')
sub(y-20,'Проверка фактов и расчёта')
y=para(y-45,'В отчёте за 1845 год на страницах 326–328 описаны три группы у дороги и попытка сравнить сигналы с двух сторон. Паровоз заглушал инструменты, а музыкантам было трудно играть синхронно. Опыты шли 3 и 5 июня.')
addr(40,y-3,'Статья Бёйс-Баллота, 1845 год','https://zenodo.org/records/1423606')
addr(261,y-3,'Утрехтский университет, описание опыта','https://muurformules.sites.uu.nl/mural-paintings/christophorus-buys-ballot/?lang=en')
y=para(y-34,'Задача с хлопками придумана для выпуска. Первый хлопок слышен через 0,5 с после старта. Второй сделали на отметке 1 с, он дошёл ещё за 0,4 с. Между звуками на платформе прошло 1,4 − 0,5 = 0,9 с.')
sub(y-16,'Мини-сезон «Считаем на слух»')
y=para(y-41,'Сначала слушатель учится замечать время между событиями, затем по этому времени измеряет расстояние. В финале сам восстанавливает маршрут героя по звуковым подсказкам.')
episodes=[
    ('01','Труба в поезде','Вычитаем десятые доли секунды.'),
    ('02','Кто ответил в тоннеле?','Делим путь эха пополам.'),
    ('03','Гроза за окном','Сравниваем интервалы между вспышкой и громом.'),
    ('04','Где сошёл пассажир?','Сопоставляем шум, эхо и расписание поездов.')]
for n,title,desc in episodes:
    y-=6
    txt(40,y,n,'Num',11.5,orange)
    txt(68,y,title,'B',11.3,ink,limit=177)
    txt(252,y,desc,'Reg',11,muted,limit=304)
    y-=17.3
sub(y-20,'Пример редакторской правки')
y=para(y-45,'Если спросить «Что изменилось?», подойдут два ответа. Когда поезд проходит мимо, меняются и высота, и громкость звука. В первой реплике лучше попросить сосчитать ноты. Теперь слушатель знает, за чем следить.')
print('p3 last',y);assert y>45
p.showPage();p.save()
print(out.stat().st_size)
