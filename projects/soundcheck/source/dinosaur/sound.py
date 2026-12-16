"""Synthesize a short, fictional low bellow. No samples or recordings."""
from pathlib import Path
import numpy as np
import wave
rate=48000
T=4
n=rate*T
t=np.arange(n)/rate
rng=np.random.default_rng(411)
tau=2*np.pi
freq=np.fft.rfftfreq(n,1/rate)
def noise(mid,width):
    band=np.exp(-.5*((freq-mid)/width)**2)*(1-np.exp(-freq/25))
    result=np.fft.irfft(np.fft.rfft(rng.standard_normal(n))*band,n)
    return result/max(1e-12,float(result.std()))
def ramp(*values):
    return np.interp(t,[v[0] for v in values],[v[1] for v in values])
def env(x,a=0,w=.013):
    return (np.clip((x-a)/w,0,1)**2)*(3-2*np.clip((x-a)/w,0,1))
def resonator(x,centers):
    curve=sum(k*np.exp(-.5*((freq-f)/w)**2) for f,w,k in centers)
    return np.fft.irfft(np.fft.rfft(x)*curve,n)
def voice(delta,pitch):
    f0=ramp((0,35),(1.38,34),(1.53,54),(1.62,79),(1.77,85),(2.09,67),
            (2.31,50),(2.41,47),(2.55,66),(2.76,47),(3.10,33),(3.35,27))
    f0*=pitch*(1+.029*noise(4,4)+.036*noise(17,9)+.032*np.sin(tau*t*11.3+delta))
    p=tau*np.cumsum(f0)/rate+delta
    edge=np.clip(.61+.29*noise(8,3)+.19*noise(47,24),.03,1)
    g=np.exp(5.5*(np.cos(p)-1))*np.maximum(.05,(1+.27*np.sin(.501*p)+.34*np.sin(.253*p+.8)))
    g=g*(1+.45*noise(650,370))+.055*noise(352,349)+.041*noise(1240,486)
    ph=.135*np.sin(p)+.118*np.sin(.51*p+.041*noise(19,5))
    v=resonator(g,[(149,80,1.04),(295,56,.98),(431,90,.63),(847,120,.35),(1154,230,.31),(2087,359,.17),(3208,450,.065)])
    return edge*(v+ph)
swell=ramp((0,0),(1.37,0),(1.47,.16),(1.565,.32),(1.624,1),(1.715,.86),
       (1.885,.95),(2.18,.79),(2.282,.63),(2.412,.5),(2.56,.75),(2.75,.48),
       (2.85,.30),(3.1,.195),(3.28,.032),(3.43,0))
vocals=swell*(voice(0,1)+.64*voice(.81,.784)+.28*voice(.1,1.43))
air=swell*(.06*noise(1220,386)+.025*noise(2416,580)+.012*noise(3540,450))
growl=ramp((0,48),(1.54,107),(1.73,173),(1.96,194),(2.31,134),(2.51,170),(2.76,104),(3.1,70))
gphase=tau*np.cumsum(growl*(1+.029*noise(17,8)+.051*noise(6,5)))/rate
rasp=swell*(.45+.23*noise(24,16))*(.21*np.sin(gphase)+.17*np.sin(2*gphase+.35*np.sin(gphase))+.068*np.sin(5.07*gphase))
vocals=np.tanh(vocals*1.58+air+rasp)
breath=(.033*noise(611,286)+.013*noise(2138,681)+.052*noise(171,65))
breath*=ramp((0,0),(.5,0),(.85,.21),(1.23,.9),(1.38,.26),(1.48,0),(2.91,0),(3.12,.54),(3.34,.32),(3.58,0))
bed=(.007*noise(49,16)+.002*noise(89,36))*(env(t,0,.33)-env(t,3.32,.68))
fx=np.zeros(n)
for a,v,b in [(.523,.34,261),(.632,.46,341),(.706,.245,467),(1.087,.168,453),(1.371,.43,208),(1.511,.33,304),(2.996,.36,193)]:
    dt=np.clip(t-a,0,4)
    burst=np.exp(-dt*38)*env(t,a,.002)
    v0=(.43*np.sin(tau*b*dt)+.31*np.sin(tau*2.7*b*dt)+.16*np.sin(tau*4.29*b*dt))
    fx+=v*burst*(v0+.18*noise(2180,1106)+.28*noise(648,221))
hit=np.maximum(t-1.602,0.)
fx+=.47*np.exp(-hit*5.2)*env(t,1.602,.015)*np.sin(tau*(38*hit+.59*(1-np.exp(-54*hit))))
mix=vocals+.89*breath+.78*fx+bed
def reflect(x):
    arr=.92*x.copy()
    for delay,k in [(.022,.16),(.049,.119),(.073,.111),(.12,.117),(.147,.093),(.221,.081),(.296,.07),(.357,.048),(.498,.021),(.56,.012)]:
        i=int(rate*(delay+rng.uniform(-.002,.002)))
        arr[i:]+=x[:-i]*k
    return arr
m=np.stack([reflect(mix),reflect(mix)],axis=1)
m=m-np.mean(m,axis=0)
m*=((env(t,0,.067)-env(t,3.696,.28))[:,None])
m*=.812/np.max(np.abs(m))
print('peak dB',20*np.log10(abs(m).max()),'RMS dB',20*np.log10(np.mean(m*m)**.5))
f=Path(__file__).parent/'build'/'Call.wav'
with wave.open(str(f),'wb') as out:
    out.setnchannels(2);out.setsampwidth(2);out.setframerate(rate)
    out.writeframes(np.rint(m*32767).astype('<i2').tobytes())
