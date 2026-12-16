"""One set of metre-space primitives for SVG and the two PDF sheets."""
from plan import *
from html import escape
from pathlib import Path
import math
ink='#172F39';dark='#13343C';muted='#405F66';warm='#A24618';blue='#10697A'
legend={'wash':'Функциональные зоны','grid':'Сетка 4 м','passages':'Проёмы','outline':'Чистый контур','names':'Имена помещений','notes':'Навигация','sizes':'Масштаб и размеры'}
def primitives():
    out={k:[] for k in legend}
    def rect(layer,coords,fill):out[layer].append(('rect',coords,fill))
    def stroke(layer,coords,col=ink,w=.14):out[layer].append(('line',coords,col,w))
    def txt(layer,x,y,s,size,col=ink,weight='B'):
        out[layer].append(('text',(x,y),s,col,size,weight))
    for (x,y),k in CELLS.items():
        fill={'W':'#D1EBEE','E':'#FFE0BF','c':'#F5EDD6','D':'#E3EFF0','F':'#E3EFF0'}.get(k,'#F9FAF8')
        rect('wash',(x*GRID,y*GRID,GRID,GRID),fill)
    for x in range(COLS+1):stroke('grid',(x*4,0,x*4,H),'#D4DEDE',.035)
    for y in range(ROWS+1):stroke('grid',(0,y*4,W,y*4),'#D4DEDE',.035)
    posts=set()
    for e in EDGES:
        posts.update([line(e)[:2],line(e)[2:]])
        for seg in parts(e):
            x,y,X,Y=seg
            dx,dy=(X>x)*T/2,(Y>y)*T/2
            if (x,y) in posts:x+=dx;y+=dy
            if (X,Y) in posts:X-=dx;Y-=dy
            stroke('outline',(x,y,X,Y),ink,T)
        if e in OPEN:
            x,y,X,Y=gap(e)
            ax=1 if x!=X else 0;ay=1 if y!=Y else 0
            for i in [0,.5,1,1.5,2]:
                stroke('passages',(x+ax*i,y+ay*i,x+ax*(i+.33),y+ay*(i+.33)),warm,.105)
            for x1,y1 in [(x,y),(X,Y)]:
                stroke('passages',(x1-.3*ay,y1-.3*ax,x1+.3*ay,y1+.3*ax),warm,.125)
    for x,y in sorted(posts):rect('outline',(x-T/2,y-T/2,T,T),ink)
    for k,(num,name,x,y) in TEXT.items():
        accent=blue if k=='W' else warm if k=='E' else muted
        txt('names',x,y-.35,num,.9,accent,'Mono')
        txt('names',x,y+1.23,name,1.09 if k not in 'WEGH' else 1.01,ink,'B')
    for x,col,sign in [(4,blue,'+1'),(48,warm,'−1')]:
        rect('notes',(x-1.6,4.36,3.2,1.56),col)
        txt('notes',x,5.48,sign,.98,'#FFFFFF','Bold')
    for x,y,name in [(26,10.36,'СЕВЕРНАЯ ГАЛЕРЕЯ'),(26,26.36,'ЮЖНАЯ ГАЛЕРЕЯ')]:
        txt('notes',x,y,name,.815,'#675728','B')
    stroke('sizes',(0,-2.14,W,-2.14),muted,.065)
    for x in [0,W]:
        stroke('sizes',(x,-2.7,x,-.4),muted,.065)
        stroke('sizes',(x-.33,-1.81,x+.33,-2.47),muted,.09)
    rect('sizes',(22,-2.84,8,1.49),'#FFFFFF')
    txt('sizes',26,-1.75,'52 м по осям',.92,ink,'B')
    stroke('sizes',(54.36,0,54.36,H),muted,.065)
    for y in [0,H]:
        stroke('sizes',(52.46,y,54.82,y),muted,.065)
        stroke('sizes',(54.03,y+.33,54.69,y-.33),muted,.09)
    rect('sizes',(52.66,17.19,3.52,1.59),'#FFFFFF')
    txt('sizes',54.36,18.33,'36 м',.94,ink)
    for n in range(4):rect('sizes',(n*2,38.17,2,.56),ink if n%2==0 else '#91A7A8')
    for x,s in [(0,'0'),(4,'4'),(8,'8 м')]:txt('sizes',x,40,s,.86,muted,'Mono')
    txt('sizes',43.65,38.98,'СЕТКА  4 × 4 м',.88,muted,'Mono')
    return out
def svg(outline=False):
    vbox='-1 -1 54 38' if outline else '-1.5 -3.4 58 44.4'
    w,h=(1080,760) if outline else (1160,888)
    lines=[f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="{w}" height="{h}" viewBox="{vbox}" role="img" aria-labelledby="post-title">','<title id="post-title">Плавучая почта. Уровень 00</title>']
    for k,items in primitives().items():
        if outline and k!='outline':continue
        lines.append(f'<g id="{k}" inkscape:groupmode="layer" inkscape:label="{legend[k]}">')
        for kind,coords,*args in items:
            if kind=='text':
                x,y=coords;s,col,size,bold=args
                weight={'B':600,'Bold':700,'Mono':600}.get(bold,400)
                face="Consolas, monospace" if bold=='Mono' else "Segoe UI, Arial, sans-serif"
                lines.append(f'<text x="{x:g}" y="{y:g}" fill="{col}" font-size="{size:g}" font-family="{face}" font-weight="{weight}" text-anchor="middle">{escape(s)}</text>')
            elif kind=='rect':
                x,y,w,h=coords
                lines.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{args[0]}"/>')
            else:
                x,y,X,Y=coords
                lines.append(f'<path d="M{x:g} {y:g}L{X:g} {Y:g}" fill="none" stroke="{args[0]}" stroke-width="{args[1]:g}" stroke-linecap="butt"/>')
        lines.append('</g>')
    return '\n'.join(lines+['</svg>'])
if __name__=='__main__':
    verify()
    for name,flag in [('Level-00',False),('Outline',True)]:
        (assets/f'{name}.svg').write_text(svg(flag),encoding='utf-8')
