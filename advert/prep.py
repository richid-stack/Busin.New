"""prep.py <films> : whole-window frames in screens/, the zoomed card in zooms/, the zoomed area in meta.json."""
import sys, os, json, glob, shutil, subprocess
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from timeline import *
films=sys.argv[1]
os.makedirs('screens',exist_ok=True); os.makedirs('zooms',exist_ok=True)
META={}
def mix(a,b,u): return [a[i]+(b[i]-a[i])*u for i in range(len(a))]
for k,(a,b,video,t0,t1,zoom) in enumerate(SEGMENTS):
    n=b-a; tmp=f'tmp{k}'; os.makedirs(tmp,exist_ok=True)
    subprocess.run(['ffmpeg','-y','-v','error','-ss',str(t0),'-t',str(t1-t0),'-i',f'{films}/{video}.mp4',
        '-vf',f'setpts=(PTS-STARTPTS)*{n/FPS/(t1-t0)},fps={FPS},tpad=stop_mode=clone:stop_duration=2','-frames:v',str(n),'-q:v','2',f'{tmp}/%04d.jpg'],check=True)
    got=sorted(glob.glob(f'{tmp}/*.jpg')); assert got, (video,t0)
    for i in range(n):
        im=Image.open(got[min(i,len(got)-1)]).convert('RGB'); W,H=im.size; s=W/960
        # hold the first area, glide to the next, hold it
        u=min(max((i/max(n-1,1)-.3)/.45,0),1); u=u*u*(3-2*u)
        x,y,w=mix(zoom[0],zoom[-1],u)
        x*=s; y*=s; w*=s; h=w*ZOOM_H/ZOOM_W
        x=min(max(x,0),W-w); y=min(max(y,0),H-h)
        f=a+i
        im.resize((1400,round(1400*H/W)),Image.LANCZOS).save(f'screens/{f:04d}.jpg',quality=93)
        im.resize((1400,round(1400*ZOOM_H/ZOOM_W)),Image.LANCZOS,box=(x,y,x+w,y+h)).save(f'zooms/{f:04d}.jpg',quality=93)
        META[f]=dict(asp=W/H,rect=[x/W,y/H,w/W,h/H])
    shutil.rmtree(tmp)
# the design concept: one tall window scrolling down the page, seen at full width
D=AT['design']; im=Image.open(f'{films}/site.png').convert('RGB'); W,H=im.size; wh=int(W*1.45); n=D['b']-D['a']
for i in range(n):
    u=min(max((i/(n-1)-.12)/.8,0),1); u=u*u*(3-2*u); y=int((H-wh)*u)
    im.crop((0,y,W,y+wh)).resize((1000,1450),Image.LANCZOS).save(f'screens/{D["a"]+i:04d}.jpg',quality=93)
    META[D['a']+i]=dict(asp=1000/1450,rect=None)
json.dump(META,open('meta.json','w'))
print(len(META),'frames prepared')
