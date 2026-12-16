"""Build the two original stereo mixes and the mouth/level envelopes for the display."""
from pathlib import Path
import math, os, json
import numpy as np
from scipy.io.wavfile import read, write
from scipy.signal import butter,sosfilt
from scipy.ndimage import maximum_filter1d,gaussian_filter1d
R=48000
F=R//24
tau=math.tau
root=Path(__file__).resolve().parent
os.chdir(root)
original=Path(os.environ.get('DINO_SOURCE',root))
def wav(fn):
    sr,x=read(fn)
    assert sr==R and x.dtype==np.int16
    return x.astype(float)/32768.
def sec(n):return np.arange(int(n*R))/R
def smooth(x):
    u=np.clip(x,0,1)
    return u*u*(3-2*u)
def band(x,lo,hi):
    return sosfilt(butter(2,[lo,hi],fs=R,btype='bandpass',output='sos'),x,axis=0)
def norm(x):return x/max(1e-8,np.mean(x*x)**.5)
def tone(t,freq):
    return np.sin(tau*np.cumsum(freq+0*t)/R)
def gain(x,ms=5):
    return np.interp(np.arange(len(x)),np.arange(0,len(x),24),gaussian_filter1d(maximum_filter1d(np.abs(x),ms*48)[::24],ms*1.04))
def take(s):
    dry=wav('voice/'+s+'.wav')
    t=np.arange(len(dry))/R
    v=band(dry,112,8350)
    v+=band(dry,1320,4800)*.20
    # Subtle amplitude modulation and two short all-pass-like taps. Preserve the consonants.
    z=v*(1+.19*np.sin(tau*47*t))+.055*band(v,180,960)
    z*=1.22/(.79+gain(z,12))**.61
    out=[]
    for ph in [0,2.24]:
        d=np.interp(t-.011-.0017*np.sin(tau*2.9*t+ph),t,z,left=0)
        q=np.interp(t-.016-.0014*np.sin(tau*4.68*t+ph),t,z,left=0)
        out.append(np.tanh(z*1.52+.22*d+.21*q)*.80)
    return np.stack(out,axis=1)
def mix(name,c):
    rng=np.random.default_rng(51512)
    total=c['length']*F
    speech=np.zeros((total,2))
    fx=np.zeros_like(speech)
    room=np.zeros_like(speech)
    call=np.zeros_like(speech)
    def place(track,f,x,k=1,pan=0):
        a=int(round(f*F))
        if x.ndim==1:x=x[:,None]*np.array([np.sqrt(1-pan),np.sqrt(1+pan)])
        track[a:min(total,a+len(x))]+=k*x[:min(len(x),total-a)]
    def chime(f,hz,k,decay=.073,pan=-.1):
        t=sec(decay*5)
        p=tau*t*hz
        env=smooth(t/.002)*np.exp(-t/decay)
        place(fx,f,env*(np.sin(p)+.28*np.sin(2.01*p)*np.exp(-t*14)+.18*np.sin(3.55*p)*np.exp(-t*68)),k,pan)
    def click(f,k,pitch,pan):
        t=sec(.18)
        n=norm(band(rng.normal(size=len(t)),1400,8000))
        v=.69*np.sin(tau*t*pitch)+.34*np.sin(tau*t*2.257*pitch)+.26*np.sin(tau*t*4.605*pitch)
        place(fx,f,smooth(t/.0009)*np.exp(-t*45)*(v+.22*n*np.exp(-t*105)),k,pan)
    def servo(f,k,length,b):
        t=sec(length)
        n=norm(band(rng.normal(size=len(t)),385,2900))
        a=np.sin(np.pi*t/length)
        s=tone(t,b*(.72+.41*a+.02*np.sin(tau*32*t)))
        place(fx,f,a**1.4*(s+.38*n+.24*s*np.sin(tau*113*t)),k,.16)
    for j in range(2):
        t=np.arange(total)/R
        hum=.40*np.sin(tau*100*t+.2*j)+.12*np.sin(tau*200*t+.5*j)
        room[:,j]=.0028*(norm(band(rng.normal(size=total),64,1190))+hum)+.00085*norm(band(rng.normal(size=total),400,6450))
    one,two=c['one'],c['two']
    place(speech,one,take('01-skazhite-raz'),1)
    place(speech,two,take('02-chut-pogromche'),1)
    start=c['dino']-c['trim']
    raw=wav(original/'Call.wav')
    # Add a pitched throat layer so the roar stays recognizable on narrow speakers.
    tr=np.arange(len(raw))/R
    freq=np.interp(tr,[1.34,1.52,1.6,1.79,1.94,2.24,2.41,2.55,2.83,3.10],[59,73,125,122,107,94,83,104,75,60])
    phase=tau*np.cumsum(freq*(1+.038*np.sin(tau*13.8*tr)+.017*np.sin(tau*24.4*tr)))/R
    v=phase+.48*np.sin(phase*.48)+.22*np.sin(phase*.77)
    throat=.4*np.sin(2*v)+.55*np.sin(3*v)+.62*np.sin(4*v)+.39*np.sin(6*v)+.13*np.sin(9*v)
    env=np.interp(tr,[0,1.36,1.54,1.618,1.9,2.23,2.38,2.55,2.8,3.12,3.27],[0,0,.2,1,.91,.72,.44,.79,.37,.09,0])
    rasp=.061*throat*env*(.81+.19*np.sin(tau*29*tr))
    place(call,start,.851*raw+rasp[:,None])
    click(.12,.124,496,-.20)
    chime(.45,659,.095,.044,.16)
    chime(1.82,988,.074,.071,.11)
    hot=c['shock']
    servo(hot+.2,.047,.416,403)
    click(hot+6.6,.165,319,.08)
    click(hot+8.05,.116,793,-.14)
    # The last ring of the mechanical head suspension. The quiet beat is intentional.
    n=c['blink']
    servo(n,.024,.22,285)
    click(n+3,.094,237,.11)
    t=sec(.95)
    bell=tone(t,966+80*np.exp(-t*17)+53*np.cos(2*tau*t*5.2)*np.exp(-t*9))
    place(fx,n+1,smooth(t/.005)*np.exp(-t*4)*bell,.027,.02)
    chime(c['recover']-1,493.88,.059,.059)
    chime(c['recover']+1.12,739.99,.062,.07,.07)
    servo(two+1,.014,.261,617)
    end=c['end']
    click(end+5.73,.226,371,.08)
    click(end+6.58,.152,628,.10)
    click(end+8.12,.059,472,.11)
    click(end+12.88,.045,314,.16)
    # A very small reply to a very big roar. Jaw opens in the new close shot.
    at=end+19+c['hold']
    t=sec(.305)
    f=np.interp(t,[0,.047,.089,.133,.182,.238,.305],[630,848,944,896,812,597,421])
    f*=1+.017*np.sin(tau*27*t)
    p=tau*np.cumsum(f)/R
    chirp=.70*np.sin(p+.27*np.sin(2*p))+.19*np.sin(2*p)+.14*np.sin(3*p)
    chirp+=.087*norm(band(rng.normal(size=len(t)),660,2380))+.065*np.sin(.5*p)
    env=smooth(t/.039)*(1-smooth((t-.155)/.117))
    place(fx,at,env*chirp,.213,.04)
    click(at+6.2,.054,490,.08)
    # Short studio reflections. Do not copy the existing tail of the dinosaur call.
    dry=speech+fx
    for channel in (0,1):
        for delay,level in [(.012,.065),(.027,.059),(.044,.045),(.061,.035),(.097,.024),(.141,.018),(.188,.013)]:
            k=round(R*(delay+rng.uniform(-.0021,.0021)))
            room[k:,channel]+=level*band(dry[:-k,1-channel],200,3800)
    stereo=speech+call+fx+room
    t=np.arange(total)/R
    stereo*= (smooth(t/.002)*smooth((total/R-t)/.14))[:,None]
    net=.862*np.tanh(1.50*stereo)
    def curve(track,power):
        x=np.mean(track.reshape(-1,F,2)**2,axis=(1,2))**.5
        a=np.clip(((x+.00003)/power)**.59-.053,0,1)
        return np.round(a,4).tolist()
    Path(name+'.json').write_text(json.dumps({'talk':curve(speech,.224),'level':curve(call,.185)}))
    write(name+'.wav',R,np.round(net*32767).astype('<i2'))
    print(name,len(net)/R,'peak',round(20*np.log10(abs(net).max()),3),'RMS',round(20*np.log10(np.mean(net**2)**.5),3))
for name,c in json.loads(Path('cuts.json').read_text()).items():mix(name,c)
