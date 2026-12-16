"""Fictional maritime post office. Metres in plan space, Y grows downward."""
from collections import defaultdict,deque
from itertools import product
from pathlib import Path
import math,json
root=Path(__file__).resolve().parent
assets=root/"build"
assets.mkdir(exist_ok=True)
GRID=4
T=0.2
LEVEL=4.5
OPENING=2.4
CLEAR=2.8
PLAN=[
    "..AAAABBBBB..",
    "WWAAAABBBBBEE",
    "WWcccccccccEE",
    "..cDDDDFFFc..",
    "GGcDDDDFFFcHH",
    "GGcDDDDFFFcHH",
    "GGcccccccccHH",
    "..IIIJJJKKK..",
    "..IIIJJJKKK..",
]
TEXT={
    "W":("ЛИФТ А","Вокзал",4,8),
    "A":("01","Приём",16,4),
    "B":("02","Весовая",34,4),
    "E":("ЛИФТ Б","Причал",48,8),
    "D":("03","Сортировка",20,18),
    "F":("04","Упаковка",34,18),
    "G":("05","Архив",4,22),
    "H":("06","Связь",48,22),
    "I":("07","Разгрузка",14,32),
    "J":("08","Выдача",26,32),
    "K":("09","Экспедиция",38,32),
}
EN={"W":"Station","A":"Intake","B":"Scales","E":"Pier","D":"Sorting","F":"Packing","G":"Archive","H":"Radio","I":"Unload","J":"Collection","K":"Dispatch","c":"Gallery"}
COLS=len(PLAN[0]);ROWS=len(PLAN)
W=GRID*COLS;H=GRID*ROWS
CELLS={(x,y):v for y,row in enumerate(PLAN) for x,v in enumerate(row) if v!='.'}
# Each tuple gives the start of a 4 m cell edge and the two adjacent spaces.
def v(x,y):return ('V',x,y)
def h(x,y):return ('H',x,y)
OPEN={
    v(2,2):'Wc',v(11,2):'cE',h(3,2):'Ac',h(8,2):'Bc',
    v(6,1):'AB',h(4,3):'cD',v(3,4):'cD',v(7,4):'DF',
    v(10,4):'Fc',h(8,6):'Fc',v(2,5):'Gc',v(11,5):'cH',
    h(3,7):'cI',h(6,7):'cJ',h(9,7):'cK',v(5,8):'IJ',v(8,8):'JK'
}
def edge(e):
    axis,x,y=e
    return ((x-1,y),(x,y)) if axis=='V' else ((x,y-1),(x,y))
def line(e):
    axis,x,y=e
    return (GRID*x,GRID*y,GRID*(x+(axis=='H')),GRID*(y+(axis=='V')))
def trim(e,a,b):
    x,y,x1,y1=line(e);dx=int(x!=x1);dy=int(y!=y1)
    return (x+dx*a,y+dy*a,x+dx*b,y+dy*b)
def centre(e):return trim(e,2,2)[:2]
def parts(e):
    if e in OPEN:
        return (trim(e,0,(GRID-OPENING)/2),trim(e,(GRID+OPENING)/2,GRID))
    return (line(e),)
def gap(e):
    assert e in OPEN
    return trim(e,(GRID-OPENING)/2,(GRID+OPENING)/2)
EDGES=[]; LINKS=defaultdict(set)
for y in range(ROWS+1):
    for x in range(COLS+1):
        for e in (h(x,y),v(x,y)):
            i,j=edge(e)
            if CELLS.get(i)!=CELLS.get(j):EDGES.append(e)
            if i in CELLS and j in CELLS and (e in OPEN or CELLS[i]==CELLS[j]):
                LINKS[i].add(j);LINKS[j].add(i)
def verify():
    assert all(len(r)==COLS for r in PLAN)
    assert set(OPEN).issubset(EDGES)
    assert set(CELLS.values())==set(TEXT)|{'c'}
    for e,places in OPEN.items():
        assert ''.join(CELLS[s] for s in edge(e))==places
        x,y,X,Y=gap(e)
        assert abs(math.hypot(X-x,Y-y)-OPENING)<1e-8
    for code,(_,_,x,y) in TEXT.items():
        assert CELLS[int(x//GRID),int(y//GRID)]==code
    start=(1,2)
    seen={start};todo=deque([start])
    while todo:
        here=todo.popleft()
        for other in LINKS[here]-seen:
            seen.add(other);todo.append(other)
    assert len(seen)==len(CELLS)
    ring={p for p,k in CELLS.items() if k=='c'}
    assert all(len(LINKS[p] & ring)==2 for p in ring)
    assert len(ring)==24
    return {'grid_m':GRID,'corridor_m':GRID-T,'opening_m':[OPENING,CLEAR],'height_m':LEVEL,
        'extent_m':[W,H],'rooms':len(TEXT),'doors':len(OPEN),'reachable_cells':len(seen),
        'gallery_cells':len(ring),'occupied_grid_area_m2':len(CELLS)*GRID**2,
        'openings':[{'spaces':s,'edge':e,'line':gap(e)} for e,s in OPEN.items()]}
if __name__=="__main__":
    result=verify()
    (assets/'metrics.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print({k:v for k,v in result.items() if k!='openings'})
