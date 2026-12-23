"""Original Afrobeats-style bed plus sound effects, synthesised from scratch -> audio.wav."""
import numpy as np, wave
from timeline import FPS, TOTAL, CUTS, AT

SR=48000; DUR=TOTAL/FPS; N=int(SR*DUR); rng=np.random.default_rng(3)
music=np.zeros((N,2)); sfx=np.zeros((N,2))
def add(buf,t,sig,gain=1.0,pan=0.0):
    i=int(t*SR)
    if i>=N or i<0: return
    s=sig[:N-i]*gain
    buf[i:i+len(s),0]+=s*(1-max(pan,0)); buf[i:i+len(s),1]+=s*(1+min(pan,0))
def tt(d): return np.arange(int(d*SR))/SR
def env(t,a,d): return np.minimum(t/a,1)*np.exp(-t/d)
def noise(d): return rng.standard_normal(int(d*SR))
def hp(x,k=1):
    for _ in range(k): x=np.diff(x,prepend=0)
    return x
def lp(x,n): return np.convolve(x,np.ones(n)/n,mode='same')
def hz(m): return 440*2**((m-69)/12)

def kick():
    t=tt(.35); f=48+95*np.exp(-t/.035); return np.sin(2*np.pi*np.cumsum(f)/SR)*env(t,.002,.13)
def rim():
    t=tt(.09); return (np.sin(2*np.pi*1750*t)*.5+hp(noise(.09))*.4)*env(t,.001,.018)
def shaker(acc):
    t=tt(.08); return hp(noise(.08),2)*env(t,.012,.022)*(.18 if acc else .09)
def clap():
    t=tt(.22); x=hp(lp(noise(.22),3))
    e=sum(np.where(t>=o,np.exp(-(t-o)/.02),0) for o in (0,.012,.026)); return x*e*.35
def logdrum(m,d=.45):
    t=tt(d); f=hz(m)*(1+.5*np.exp(-t/.02)); p=2*np.pi*np.cumsum(f)/SR
    return (np.sin(p)+.35*np.sin(2*p)+.12*np.sin(3*p))*env(t,.004,.16)
def marimba(m,d=.6):
    t=tt(d); f=hz(m); return (np.sin(2*np.pi*f*t)+.3*np.sin(2*np.pi*f*4*t)*np.exp(-t/.03))*env(t,.003,.17)
def pad(ms,d):
    t=tt(d); x=sum(np.sin(2*np.pi*hz(m)*t*(1+dv)) for m in ms for dv in (-.002,.002))
    return x/len(ms)*np.minimum(t/.4,1)*np.minimum((d-t)/.4,1)

BPM=104; B=60/BPM; S16=B/4; BAR=4*B
CHORDS=[([57,60,64,67],33),([53,57,60,64],29),([48,52,55,59],36),([55,59,62,64],31)]  # Am7 Fmaj7 Cmaj7 G6
END=(AT['end']['a']+12)/FPS
bar=0
while bar*BAR<END:
    t0=bar*BAR; notes,root=CHORDS[bar%4]; full=t0>=AT['build']['a']/FPS-.1 and not (AT['memory']['a']/FPS-1<t0<AT['memory']['b']/FPS-1); intro=not full
    add(music,t0,pad(notes,BAR+.1),.07 if full else .11)
    for s in range(16):
        t=t0+s*S16+(.018 if s%2 else 0)
        if t>=END: break
        add(music,t,shaker(s%4==2),.9 if full else .5,.35)
        if full:
            if s in (0,4,8,12): add(music,t,kick(),.62)
            if s in (3,6,11,14): add(music,t,rim(),.3,-.3)
            if s in (4,12): add(music,t,clap(),.5,.1)
            if s in (0,3,7,10,14): add(music,t,logdrum(root+(12 if s in (7,14) else 0)),.34)
        if s in (0,3,6,10,12):
            k=[0,2,1,3,2][(0,3,6,10,12).index(s)]
            add(music,t,marimba(notes[k]+12),.13 if full else .09,.25 if s%6 else -.25)
    bar+=1
# final chord and sparkle
add(music,END,kick(),.8); add(music,END,pad([57,60,64,67,71],DUR-END),.22); add(music,END,logdrum(33,1.4),.45)
for i,m in enumerate([69,72,76,79,83,88]): add(music,END+.12+i*.09,marimba(m,1.4),.16,(-1)**i*.4)

def bloop(a=420,b=900):
    t=tt(.14); f=a+(b-a)*np.minimum(t/.08,1); return np.sin(2*np.pi*np.cumsum(f)/SR)*env(t,.004,.05)
def whoosh(d=.75):
    t=tt(d); x=lp(noise(d),7)-lp(noise(d),60); return x*np.sin(np.pi*t/d)**3
def tick():
    t=tt(.03); return hp(noise(.03))*env(t,.001,.006)
def ding():
    t=tt(1.1); return (np.sin(2*np.pi*1318*t)+.6*np.sin(2*np.pi*1976*t))*env(t,.002,.3)
T0=AT['tell']['a']; E0=AT['end']['a']
for i,f in enumerate((3,13,23,33)): add(sfx,(f+6)/FPS,bloop(380+i*60,820+i*120),.33,(-1)**i*.5)
add(sfx,(T0-2)/FPS,whoosh(1.0),.5)
for f in range(T0+30,T0+62,2): add(sfx,f/FPS,tick(),.2)
add(sfx,(T0+68)/FPS,bloop(600,1400),.4)
for c in CUTS:
    add(sfx,c/FPS-.4,whoosh(.8),.55)
    for k in range(6): add(sfx,c/FPS-.1+k*.055,bloop(500+rng.integers(500),1200+rng.integers(600)),.07,rng.uniform(-.7,.7))
for f in range(AT['install']['a']+14,AT['install']['b']-40,3): add(sfx,f/FPS,tick(),.16,rng.uniform(-.3,.3))
add(sfx,(AT['install']['b']-34)/FPS,ding(),.2)
add(sfx,(AT['approve']['a']+72)/FPS,ding(),.28)
add(sfx,(E0+10)/FPS,whoosh(1.0),.5); add(sfx,(E0+57)/FPS,bloop(300,700),.35)

mix=music*.8+sfx*.8
fade=np.ones(N); n=int(.8*SR); fade[-n:]=np.linspace(1,0,n); mix*=fade[:,None]
mix=np.tanh(mix*1.1); mix*=.89/np.abs(mix).max()
with wave.open('audio.wav','wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype('<i2').tobytes())
print('audio ok',DUR)
