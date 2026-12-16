"""Two presentation plates from editable architectural data."""
from drawing import *
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics as f
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
for face,file in [('Regular','segoeui.ttf'),('B','seguisb.ttf'),('Bold','segoeuib.ttf'),('Mono','consola.ttf')]:
    f.registerFont(TTFont(face,'C:/Windows/Fonts/'+file))
PW,PH=1190,842
out=root/'Post-00.pdf'
p=Canvas(str(out),pagesize=(PW,PH),pageCompression=1)
p.setAuthor("Елисей")
p.setTitle("Плавучая почта. Игровая локация, уровень 00")
p.setSubject('Модульная схема, чистый контур и объёмная модель в одном масштабе.')
grey='#BCD0D0'
def label(x,y,s,face='Regular',size=16,col=ink,align='left',limit=1060):
    assert f.stringWidth(s,face,size)<limit+.2,(s,limit)
    p.setFillColor(HexColor(col));p.setFont(face,size)
    {'left':p.drawString,'middle':p.drawCentredString,'right':p.drawRightString}[align](x,PH-y,s)
def stroke(x,y,x1,y1,c=grey,z=.9):
    p.setStrokeColor(HexColor(c));p.setLineWidth(z);p.setLineCap(0);p.line(x,PH-y,x1,PH-y1)
def rect(x,y,w,h,c):
    p.setFillColor(HexColor(c));p.rect(x,PH-y-h,w,h,stroke=0,fill=1)
def diagram(x0,y0,scale,clean=False):
    for group,items in primitives().items():
        if clean and group!='outline':continue
        for kind,coords,*args in items:
            x=x0+scale*coords[0];y=y0+scale*coords[1]
            if kind=='text':
                s,col,size,weight=args
                label(x,y,s,weight,size*scale,col,'middle')
            elif kind=='rect':
                rect(x,y,scale*coords[2],scale*coords[3],args[0])
            elif kind=='line':
                stroke(x,y,x0+scale*coords[2],y0+scale*coords[3],args[0],args[1]*scale)
def header(n,title,desc):
    label(44,40,'ЕЛИСЕЙ     /     ДИЗАЙН ИГРОВЫХ ЛОКАЦИЙ','B',14,blue)
    label(1146,40,'ОБРАЗЕЦ     /     УРОВЕНЬ 00     /     0'+str(n)+' ИЗ 02','Mono',14,muted,'right')
    stroke(44,57,1146,57)
    label(42,120,title,'Bold',46)
    label(44,155,desc,'Regular',19,muted)
def para(x,y,text,width=280,font='Regular',sz=16,col=muted,line=21):
    lines=simpleSplit(text,font,sz,width)
    for n,s in enumerate(lines):label(x,y+line*n,s,font,sz,col,limit=width)
    return y+line*len(lines)
def foot(txt):
    stroke(44,783,1146,783)
    label(44,812,txt,'Regular',14,muted,limit=974)
    label(1146,812,'ПОЧТА   /   00','Mono',14,blue,'right')
    p.showPage()
def first():
    header(1,'Плавучая почта','Утром письма приходят с вокзала. К вечеру их нужно отсортировать, упаковать и отправить на причал.')
    diagram(62,228,13.07)
    x=858
    stroke(824,193,824,749)
    label(x,215,'Как читать схему','Bold',22)
    y=245
    for tint,word in [('#8EC7D0','Лифт А ведёт на вокзал'),('#FFC591','Лифт Б ведёт на причал'),('#EAD9AF','Кольцевая галерея')]:
        rect(x,y-13,18,16,tint)
        label(x+29,y,word,'B',15,ink)
        y+=33
    for i in range(3):stroke(x+i*7,y-5,x+4+i*7,y-5,warm,2)
    label(x+29,y,'Проём в стене','B',15,ink)
    y=para(x,391,'В галерее можно обойти сортировочный зал с двух сторон. Из зала есть прямой проход в упаковку.',280)
    assert y<506
    label(x,520,'Размеры в модели','Bold',22)
    for n,(a,b) in enumerate([('Шаг сетки','4 м'),('Ширина галереи','3,8 м'),('Проём в свету','2,4 × 2,8 м'),('Высота стены','4,5 м'),('Толщина стены','0,2 м')]):
        y=566+n*38
        stroke(x,y-25,1144,y-25)
        label(x,y,a,'Regular',16,muted)
        label(1144,y,b,'B',16,ink,'right')
    foot('Авторский пример. Схема вымышленного этажа построена по сетке из 13 × 9 модулей. Размеры указаны по осям стен.')
def second():
    header(2,'От плана к объёму','Размеры помещений и координаты всех 17 проёмов берутся из одной схемы для SVG, FBX и GLB.')
    x=858
    rect(44,185,744,568,'#F1F5F4')
    p.drawImage(str(assets/'cutaway.png'),53,PH-736,726,726*1280/1728,mask='auto')
    stroke(824,193,824,749)
    label(x,215,'Чистый контур','Bold',22)
    diagram(x+4,244,5.25,True)
    y=para(x,469,'Если скрыть подписи, сетку и заливку, останутся стены с открытыми проходами. Этот слой можно вывести отдельно для игровой карты.',282)
    assert y<595
    label(x,603,'Проверка связности','Bold',22)
    y=para(x,636,'Проверка графа от западного лифта охватила весь этаж. Всего на нём 101 клетка, из них 24 образуют кольцо. В Unity сцена не проверялась.',282)
    assert y<767
    foot('На иллюстрации для наглядности скрыты перемычки над проёмами. В объёмных файлах они сохранены.')
verify();first();second();p.save()
print(out,out.stat().st_size)
