"""Lagon. Original stereo instrumental and sound design. Python 3, numpy. No samples."""
from pathlib import Path
import math,wave
import numpy as np
rng=np.random.default_rng(59)
sr=48000
beat=12/25
dur=beat*24
total=round(dur*sr)
bus=np.zeros((total,2))
tau=math.tau
def tt(span):return np.arange(int(sr*span))/sr
def sine(phase):return np.sin(tau*phase)
def note(m):return 440*2**((m-69)/12)
def noise(t,k=1):
    xs=rng.standard_normal(len(t)+k-1)
    if k==1:return xs
    c=np.cumsum(np.r_[0,xs])
    return (c[k:]-c[:-k])/np.sqrt(k)
def edge(t,attack,tail):return np.minimum(1,t/attack)*np.minimum(1,(t[-1]-t)/tail)
def send(at,a,pan=0):
    i=round(at*sr)
    # Allow tails to return seamlessly across the downbeat.
    a=a[:,None]*np.sqrt([1-pan,1+pan])
    k=min(len(a),total-i)
    bus[i:i+k]+=a[:k]
    if k<len(a):bus[:len(a)-k]+=a[k:]
def marimba(at,midi,v,p):
    t=tt(.75);f=note(midi)*t
    sig=(sine(f+.05*sine(f*3)*np.exp(-45*t))+.34*sine(f*1.999)*np.exp(-6*t)+.21*sine(f*4.02)*np.exp(-18*t))*np.exp(-5*t)
    sig*=edge(t,.002,.102)
    send(at*beat,v*sig,p)
    send((at*beat+.75*beat)%dur,.18*v*sig,-p*.8)
    send((at*beat+1.5*beat)%dur,.07*v*sig,p*.6)
def pad(at,ch):
    t=tt(beat*4.8)
    for i,m in enumerate(ch):
        a=note(m)*t
        y=(sine(a)+.72*sine(a*1.003+.22)+.09*sine(2*a+.5))*edge(t,.175,.44)
        send(at*beat,.026*y,(i-1.5)*.51)
def bass(at,m,n):
    t=tt(n*beat);a=note(m)*(t+.00094*(1-np.exp(-66*t)))
    send(at*beat,.205*(sine(a)+.39*sine(2*a)+.125*sine(3*a))*edge(t,.008,.075)*np.exp(-1.6*t))
def kick(at,v):
    t=tt(.305);a=51*t+1.67*(1-np.exp(-64*t))+.17*(1-np.exp(-221*t))
    send(at*beat,v*edge(t,.001,.04)*(sine(a)*np.exp(-11.5*t)+.17*noise(t)*np.exp(-417*t)))
def hat(at,v,p):
    t=tt(.125);z=noise(t)
    send(at*beat,v*edge(t,.004,.046)*(z-np.roll(z,1))*.55*np.exp(-41*t),p)
def snap(at,v):
    t=tt(.175)
    for i in range(3):
        z=noise(t,4)
        pulse=.65*(z-np.roll(z,7))+.22*sine(t*696)*np.exp(-180*t)
        send(at*beat+i*.007,v*edge(t,.0009,.03)*np.exp(-t*(110 if i!=2 else 31))*pulse,(i-1)*.52)
def foam(at,n,v,rev):
    t=tt(n);d=t/n
    y=(noise(t,19)*.45+noise(t,211)*.68+noise(t)*.05)
    send(at*beat,v*y*np.sin(np.pi*d)**1.05*(d if rev else 1-d),.24)
def bubbles(at,v):
    for i in range(14):
        t=tt(.085);f=320+rng.random()*925
        y=sine(f*t*(1+.75*t))*np.exp(-t*45)*edge(t,.003,.022)
        send((at*beat+rng.random()**1.4*.63)%dur,v*rng.uniform(.25,1)*y,rng.uniform(-.72,.72))
# Dmaj9, E6, F#m9, C#m7, Dmaj9, E6
chords=[(50,[54,57,61,64]),(52,[56,59,61,64]),(42,[52,56,57,61]),(49,[52,56,59,64]),(50,[54,57,61,64]),(52,[56,59,61,64])]
for i,(root,ch) in enumerate(chords):
    b=4*i;pad(b,ch)
    bass(b+.05,root-12 if root>46 else root,1.3)
    bass(b+1.53,root,.72);bass(b+2.55,root-12 if root>46 else root,.87)
    for a in [0,1.5,2.52,3.83]:
        if i in (0,5) and a>2.5:continue
        if i==2 and a<1:continue
        kick(b+a,.36 if a<3 else .13)
    for a in [1.01,3.01]:
        if i==5 and a>2:continue
        snap(b+a,.079 if i!=2 else .035)
    for j in range(16):
        if i==2 and j<6:continue
        if i==5 and j>=14:break
        hat(b+j/4+.018*(j%2),[.023,.014,.052,.019][j%4],.42*(-1)**(j%3))
melody=[(0,81),(.75,78),(1.5,76),(2.5,73),(3.25,76),(4,80),(4.5,76),(5.5,71),(6.75,73),(7.5,76),(9.5,73),(10,76),(10.75,80),(11.5,81),(12,76),(13,73),(13.75,68),(14.5,71),(15.5,76),(16,81),(16.75,78),(17.5,76),(18.5,73),(19.25,76),(20,80),(21,83),(21.75,81),(22.5,80)]
for i,(p,m) in enumerate(melody):marimba(p,m,.109 if i%3 else .151,(-1)**i*.26)
foam(0,2.8,.034,False);foam(6.32,.93,.079,True);foam(7.96,1.02,.155,False)
bubbles(8,.095);foam(15.15,.59,.056,True);bubbles(19.94,.04)
foam(22,.965,.067,True)
x=np.arange(total)/sr/beat
# Filtered break for the first dive
weight=np.clip(np.minimum((x-7.9)*5,(9.67-x)*3),0,1)
smooth=np.stack([np.convolve(bus[:,i],np.ones(36)/36,mode='same') for i in range(2)],axis=1)
bus+=.84*weight[:,None]*(smooth-bus)
bus=np.tanh(1.38*bus)
bus*=.78/np.max(np.abs(bus))
with wave.open(str(Path(__file__).with_name('score.wav')),'wb') as w:
    w.setparams((2,2,sr,total,'NONE','PCM'))
    w.writeframes((32767*bus).round().astype('<i2').tobytes())
print('Lagon',total/sr,'s | stereo | peak',round(abs(bus).max(),3))
