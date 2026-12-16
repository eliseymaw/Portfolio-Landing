"""One note / Один звук. Original cue sheet, effects and a scratch read. No outside samples."""
from pathlib import Path
import math,wave,json
import numpy as np
root=Path(__file__).absolute().parent
SR=22050
seed=np.random.default_rng(745)
notes=json.loads((root/'script.json').read_text(encoding='utf8'))
def tline(n):
    return np.arange(round(n*SR))/SR

def fm(t,f):
    return np.sin(math.tau*f*t)

def noise(t,k=1):
    return np.convolve(seed.normal(size=len(t)+k-1),np.ones(k)/math.sqrt(k),'valid')

def pan(x,v):
    return np.stack((x*np.sqrt(1.-v),x*np.sqrt(1.+v)),axis=-1)

def env(t,atk,release):
    return np.minimum(1,t/atk)**1.5*np.minimum(1,(t[-1]-t)/release)**1.5

def bell(tone,span):
    t=tline(span)
    p=tone*t
    return (.09*fm(p,1)+.047*fm(p,2.025)+.012*fm(p,3.8))*np.exp(-5.3*t)*env(t,.006,.02)

def clap(span):
    t=tline(span)
    f=np.diff(seed.normal(size=len(t)),prepend=0)
    body=noise(t,12)*.043+noise(t,3)*.035+f*.009+.033*fm(t,427)
    out=body*((np.exp(-52*t)+.64*np.exp(-145*abs(t-.009))+.41*np.exp(-175*abs(t-.021)))+np.exp(-17*t)*.21)
    out*=env(t,.0016,.03)
    return out*.345/abs(out).max()

def brass(span=3.5,moving=True,pitch=0,reverse=False,quiet=1,bed=True):
    # Source time is solved from reception time and the varying sound path.
    # A fictitious straight route at 34.3 m/s, 343 m/s sound speed, sideline at 6 m.
    t=tline(span)
    tau=t-span*.49
    beta=.1 if moving else 0.
    z=(tau-np.sqrt((beta*tau)**2+(1-beta**2)*(6/343)**2))/(1-beta**2)
    d=np.hypot(6,beta*343*z)
    u=beta*343*z/d
    if reverse:u=-u
    pitch=(1/(1-pitch*.1))
    fall=(6/d)**.65
    p=330*pitch*z
    stem=sum(g*fm(p,h) for h,g in enumerate([0,1,.684,.37,.277,.155,.095,.08,.011]))
    stem+=noise(t,3)*.012
    tone=stem*.145*fall*env(t,.103,.19)
    if bed:
        hiss=noise(t,120)*.016+noise(t,19)*.012+noise(t,3)*.008
        rail=(((np.cos(math.tau*z*3.1)+1)/2)**16)*.122*(noise(t,30)*.49+fm(z,67)*.56)
        tone+=fall*env(t,.22,.21)*(hiss+rail)
    return quiet*pan(tone,.76*u)

def chuff(span):
    t=tline(span)
    steam=noise(t,4)*.009+noise(t,50)*.017
    chug=.48+.45*fm(t,3.25)
    clacks=.105*fm(t,53)*chug**7+.066*fm(t,176)*chug**8
    return pan((steam+steam*chug**7*3.0+clacks)*env(t,.23,.46),np.sin(t*2.35)*.28)

buf=np.zeros((SR*200,2))
cues=[]
ticks=0
def add(seconds,data):
    if data.ndim==1:data=pan(data,0)
    i=round(seconds*SR)
    buf[i:i+len(data)]+=data
    return len(data)/SR

def sample(n):
    with wave.open(str(root/'takes'/f'{n:02}.wav'),'rb') as f:
        assert f.getframerate()==SR and f.getnchannels()==1
        data=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').astype(float)/32767
    data-=data.mean()
    amp=np.sqrt(np.mean(data**2))
    data=.77*np.tanh(1.11*data*.155/amp)
    return data

def pair(start,gap):
    hit=clap(.30)
    for i,offset in enumerate([0,gap]):
        add(start+offset,hit)
        add(start+.076+offset,pan(hit*.119,-.23+.46*i))
    return gap+.43

pos=.18
for i,(section,speech,cue) in enumerate(notes,1):
    voice=sample(i)
    start=pos
    pos+=add(pos,voice)
    end=pos
    pos+=.223
    if cue=='pass':pos+=add(pos,brass(3.82))
    if cue=='high':pos+=add(pos,brass(.876,False,1,quiet=.734,bed=False))
    if cue=='low':pos+=add(pos,brass(.876,False,-1,quiet=.734,bed=False))
    if cue=='steady':pos+=add(pos,brass(2.35,False,quiet=.699))
    if cue=='bridge':
        for j,k in enumerate([330,495,660]):
            add(pos+.133*j,bell(k,.75))
        pos+=.818
    if cue=='rattle':
        add(pos,brass(1.74,True,quiet=.225))
        add(pos,chuff(2.15)*1.5)
        pos+=1.67
    if cue=='pause':pos+=.32
    if cue=='cut':
        add(start-1.10,chuff(2.54)*.28)
        pos+=.28
    if cue=='pair':pos+=pair(pos,1.)
    if cue=='closepair':pos+=pair(pos,.9)
    if cue=='think':
        for j,f in enumerate([660,825]):
            add(pos+j*.81,bell(f,.44)*.48)
        pos+=1.93
    if cue=='trialA':pos+=add(pos,brass(2.8,False,quiet=.66))
    if cue=='trialB':pos+=add(pos,brass(2.8,True,reverse=True))
    if cue=='wait':pos+=.39
    if cue=='outro':
        add(pos,brass(1.26,False,quiet=.5,bed=False))
        for j,k in enumerate([330,495,660]):add(pos+.36*j,bell(k,1.08))
        pos+=1.81
    pos+=.196 if cue else .082
    cues.append(dict(id=i,section=section,text=speech,start=round(start,3),end=round(end,3),next=round(pos,3),fx=cue))
    print('%02d. %6.2f - %6.2f '%(i,start,end),cue)

track=buf[:round(SR*pos)]
track*=.85/max(abs(track).max(),.01)
def write_wav(fname,x):
    with wave.open(str(fname),'wb') as f:
        f.setnchannels(2);f.setframerate(SR);f.setsampwidth(2)
        f.writeframes((x.clip(-.999,.999)*32767).astype('<i2').tobytes())

write_wav(root/'scratch.wav',track)
(root/'timing.json').write_text(json.dumps(cues,ensure_ascii=False,indent=2),encoding='utf8')
effects=root/'effects'
effects.mkdir(exist_ok=True)
for fx,signal in [('platform',brass(3.82)),('carriage',brass(2.35,False,quiet=.7)),('engine',chuff(2.15)),('clap',pan(clap(.3),0))]:
    write_wav(effects/(fx+'.wav'),signal)
print('seconds',pos,'RMS',20*np.log10(np.mean(track**2)**.5))
