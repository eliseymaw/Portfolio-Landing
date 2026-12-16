"""Mix seven synthetic speech takes with original synthesized sounds. Numpy only."""
from pathlib import Path
import numpy as np
import wave, json
from math import pi
here=Path(__file__).absolute().parent
sr=22050
lines=json.loads((here/'lines.json').read_text(encoding="utf-8"))
starts=[]; sections=[]; pos=.16
for i,line in enumerate(lines,1):
    with wave.open(str(here/'takes'/f'{i:02}.wav'),'rb') as w:
        assert w.getframerate()==sr and w.getnchannels()==1
        data=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype('float64')/32768
    # Retain low-level consonants while taming peaks.
    data=np.tanh(1.48*data)
    data*=.167/np.sqrt((data**2).mean())
    starts.append(round(pos,4)); sections.append(data);pos+=len(data)/sr+[.18,.16,.13,.22,.21,.21,.78][i-1]
N=int(np.ceil(pos*30))
mix=np.zeros(round(N*sr/30))
def add(at,y):
    i=round(at*sr);x=y[:len(mix)-i];mix[i:i+len(x)]+=x
def pluck(at,f,a=.03,d=.87,click=False):
    t=np.arange(round(sr*d))/sr
    x=np.sin(2*pi*f*t+.4*np.sin(2*pi*2*f*t)*np.exp(-8*t))
    x+=.21*np.sin(2*pi*f*2.002*t)*np.exp(-4*t)
    env=(1-np.exp(-(2000 if click else 187)*t))*np.exp(-5.4*t/d)
    add(at,x*a*env*np.minimum(1,(d-t)*70))
def tick(at,hi=False):
    pluck(at,900 if hi else 514,.098,.086,True)
    pluck(at+0.016,1230 if hi else 715,.063,.071,True)
for at,y in zip(starts,sections):add(at,y)
# Short rhythmic theme, built with FM oscillators.
notes=[(146.83,220,329.63,369.99),(110,164.81,277.18,329.63),(123.47,185,246.94,293.66),(98,146.83,220,293.66)]
for j,at in enumerate(np.arange(.03,len(mix)/sr-1.6,2.4)):
    c=notes[j%4];pluck(at,c[0],.065,1.71)
    for k,jj in enumerate([1,3,2,1]):
        pluck(at+.3*k+(0 if k==0 else .30),c[jj]*2,.013 if k else .018,1.02)
tick(starts[1]+1.4)
tick(starts[4]+1.12)
tick(starts[5]+.75,True)
for k,f in enumerate([440,554.36,659.26]):pluck(starts[6]+.15+k*.10,f,.044,.89)
for k,f in enumerate([146.83,293.66,369.99,440,659.25]):pluck(starts[-1]+len(sections[-1])/sr+.025+k*.042,f,.051-k*.006,1.01)
mix=np.tanh(mix*1.07)*.92
mix[-round(.4*sr):]*=np.linspace(1.,0.,round(.4*sr))
with wave.open(str(here/'mix.wav'),'wb') as w:
    w.setnchannels(1);w.setframerate(sr);w.setsampwidth(2)
    w.writeframes((mix.clip(-.992,.992)*32767).astype('<i2').tobytes())
def tc(t):
    m,s=divmod(t,60)
    return '00:%02d:%02d,%03d'%(m,int(s),int((s%1)*1000))
with open(here/'Sverka.srt','w',encoding='utf-8-sig') as srt:
    for i,(at,y,line) in enumerate(zip(starts,sections,lines),1):
        print(i,tc(at)+' --> '+tc(at+len(y)/sr),line[1],'',sep='\n',file=srt)
(here/'time.json').write_text(json.dumps(dict(starts=starts,frames=N,rate=30)),encoding='utf-8')
print(starts,N,round(N/30,2))
