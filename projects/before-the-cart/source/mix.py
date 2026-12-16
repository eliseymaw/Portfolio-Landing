"""A short score written for the voiceover. All instrumental sounds and effects are synthesized here."""
from pathlib import Path
import numpy as np,math,os,json
from scipy.io.wavfile import read,write
from scipy.signal import butter,sosfilt
from scipy.ndimage import maximum_filter1d,gaussian_filter1d
P=Path(__file__).resolve().parent
os.chdir(P)
C=json.loads(Path('cue.json').read_text('utf8'))
R=48000;N=C['frames']*R//C['fps'];beat=N/R/32
t=np.arange(N)/R;tau=math.tau;rng=np.random.default_rng(45158)
vox=np.zeros(N);song=np.zeros((N,2));fx=np.zeros_like(song)
def time(d):return np.arange(int(d*R))/R
def smooth(v):
    u=np.clip(v,0,1)
    return u*u*(3-2*u)
def filt(a,lo,hi):
    return sosfilt(butter(2,[lo,hi],fs=R,btype='bandpass',output='sos'),a,axis=0)
def norm(x):return x/max(1e-10,np.mean(x*x)**.5)
def hz(n):return 440*2**((n-69)/12)
def samples(at,sound,gain,pan=0,track=song):
    i=round(at*R);n=min(len(sound),N-i)
    if n<=0:return
    track[i:i+n]+=sound[:n,None]*gain*np.sqrt([1-pan,1+pan])
for i,f in enumerate(C['voice']):
    r,x=read('narration/%02d.wav'%(i+1));assert r==R and x.ndim==1 and x.dtype==np.int16
    x=x/32768
    x=filt(x,82,12000)+.136*filt(x,1500,4400)
    envelope=np.interp(np.arange(len(x)),np.arange(0,len(x),24),gaussian_filter1d(maximum_filter1d(abs(x),R//32)[::24],31))
    x=1.41*x/(.41+envelope)**.485
    x=.134*norm(np.tanh(x*1.14))
    a=f*R//25
    assert not np.any(vox[a:a+len(x)])
    vox[a:a+len(x)]=x
def bass(b,n,d,v=1):
    a=time(d*beat)
    f=hz(n)
    p=tau*f*(a+.00083*(1-np.exp(-66*a)))
    pluck=np.sin(p+.21*np.sin(p*2))+.32*np.sin(p*2.004)+.27*np.sin(p*3.001)*np.exp(-5*a)
    env=smooth(a/.007)*np.exp(-a*3.2)*(1-smooth((a-d*beat+.05)/.05))
    samples(beat*b,pluck*env,.092*v,-.025)
def tine(b,n,d,pan,v):
    a=time(d*beat)
    p=hz(n)*tau*a
    y=np.sin(p+.93*np.sin(2.004*p)*np.exp(-a*6.4))+.22*np.sin(p*3.013)*np.exp(-a*7)
    env=smooth(a/.0035)*np.exp(-a*2.64)*(1-smooth((a-d*beat+.065)/.065))
    samples(beat*b,y*env,.0161*v,pan)
def top(b,v,pan,openhat=False):
    a=time(.147 if openhat else .068)
    n=norm(filt(rng.normal(size=len(a)),7200,14100))
    y=n+.34*np.sign(np.sin(tau*3959*a)*np.sin(tau*6119*a))
    samples(b*beat,y*smooth(a/.001)*np.exp(-a*(30 if openhat else 69)),.013*v,pan)
def kick(b,v):
    a=time(.284)
    y=np.sin(tau*(49*a+1.53*(1-np.exp(-54*a))))
    samples(b*beat,y*smooth(a/.0016)*np.exp(-a*17.4),.088*v)
def tick(at,v=.08,f=1000,pan=0,track=fx):
    a=time(.089)
    y=np.sin(tau*f*a)+.35*np.sin(tau*f*1.656*a)+.24*norm(filt(rng.normal(size=len(a)),2300,8000))
    samples(at,y*np.exp(-a*87)*smooth(a/.00078),v,pan,track)
def sweep(at,length,v,pan,low=320,high=3400):
    a=time(length)
    p=norm(filt(rng.normal(size=len(a)),low,high))
    env=np.sin(np.pi*a/length)**2.4
    samples(at,p*env,v,pan,fx)
keys=[[57,60,64,69],[55,60,64,67],[53,57,60,65],[52,56,59,64],[57,60,64,71],[53,57,60,65],[55,59,62,69],[57,60,64,69]]
for bar,(root,voicing) in enumerate(zip([33,36,29,28,33,29,31,33],keys)):
    p=4*bar
    for ofs,n,d,v in [(0,root,.78,1),(1.54,root+12,.314,.56),(2.03,root+7,.56,.81),(3.28,root+12,.49,.66)]:
        if bar==6 and ofs>2 or bar==7 and ofs>=2:continue
        bass(p+ofs,n,d,v)
    for j,key in enumerate(voicing):
        tine(p+j*.026,key,2.52,(j-1.6)*.23,.86 if bar!=7 else 1.19)
        if bar not in (0,6,7):tine(p+2.55+j*.016,key+12,1.076,(1.6-j)*.23,.53)
    if bar<7:
        for i in range(8):
            if bar==6 and i>3:continue
            top(p+i/2+(.044 if i%2 else 0),.61 if i%2 else .35,.34*(-1)**i,i==7 and bar%2==1)
        for i in (0,2):kick(p+i,.83)
        for i in (1,3):
            if bar==6 and i==3:continue
            tick((p+i)*beat,.046,490,.09,song)
            sweep((p+i)*beat-.014,.086,.009,.08,2300,7902)
    else:kick(p,1)
for b,k in [(6.27,76),(6.56,81),(13.51,76),(13.8,72),(14.16,69),(21.54,76),(22.04,69),(28.52,76),(29.03,81)]:
    tine(b,k,1.55,-.13,1.68)
# Wheel seams, rising card, percussive price counter, then the swipe at the renewal.
for a in [.19,.61,.981,1.277,1.51,1.735,1.91]:
    tick(a,.045,178+rng.uniform(-22,46),-.17);tick(a+.042,.028,329,.07)
sweep(.082,1.96,.008,.01,127,769)
for a,k in [(2.28,.014),(3.19,.041),(4.33,.024),(6.37,.024),(8.07,.037),(10.53,.022),(12.98,.034),(15.076,.020),(17.65,.018)]:
    sweep(a,.341,k,-.21,200,1900);sweep(a+.04,.29,k*.80,.30,420,5500)
for a in [3.58,4.683,6.646,8.398,10.825,13.395,15.419]:
    tick(a,.096,377,.13);tick(a+.024,.049,1570,-.14)
for i in range(13):
    tick(8.47+i*.072,.035,710+i*65,-.43+i/16)
for j in range(9):tick(15.388+.074*j,.056,hz(72+j*.63),-.55+.123*j)
# Crisp retail tone.
for at,n,amp in [(3.622,880,.067),(3.697,1174.66,.038),(15.998,880,.049),(16.084,1318.51,.045)]:
    a=time(.198)
    env=smooth(a/.003)*np.exp(-a*21.7)
    samples(at,np.sin(tau*n*a)*env,amp,.13,fx)
duck=np.interp(np.arange(N),np.arange(0,N,48),gaussian_filter1d(maximum_filter1d(abs(vox),R//8)[::48],73))
music=song*(1.12-.34*np.minimum(1,duck[:,None]*2.7))
mix=vox[:,None]+music+fx
for j in (0,1):
    for delay,vol in ((.024,.046),(.047,.031),(.068,.022),(.096,.019),(.146,.012)):
        n=round(R*(delay+.0021*j))
        mix[n:,j]+=vol*filt(vox[:-n],150,6400)
s=.86*np.tanh(1.47*mix)
s*=(smooth(t/.008)*(1-smooth((t-17.51)/.47)))[:,None]
write('mix.wav',R,np.round(s*32767).astype('<i2'))
print('duration',len(s)/R,'peak',20*np.log10(abs(s).max()),'rms',10*np.log10(np.mean(s*s)))
