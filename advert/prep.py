"""Cut the real recordings into per-frame screen textures: screens/NNNN.jpg. usage: prep.py <media> <films>"""
import subprocess, sys, os, json, glob, shutil
from PIL import Image
from timeline import *
media,films=sys.argv[1],sys.argv[2]; os.makedirs('screens',exist_ok=True)
build=json.load(open(f'{films}/build.json'))   # which take of the site build, and its key moments
seg_no=[i for i,s in enumerate(SEGMENTS) if s[2]=='BUILD']
for i,(a,b,video,t0,t1,c0,c1) in enumerate(SEGMENTS):
    n=b-a
    if video=='SITE':  # scroll down the page the app wrote
        im=Image.open(f'{films}/site.png').convert('RGB'); W,H=im.size; wh=int(W*1.45)
        for k in range(n):
            u=min(max((k/(n-1)-.08)/.84,0),1); u=u*u*(3-2*u); y=int((H-wh)*u)
            im.crop((0,y,W,y+wh)).resize((1000,1450),Image.LANCZOS).save(f'screens/{a+k:04d}.jpg',quality=93)
        continue
    src=f'{media}/{video}.mp4'
    if video=='BUILD':
        clip=build['clips'][seg_no.index(i)]; src=f"{films}/{build['video']}"; t0,t1,c0,c1=clip['t0'],clip['t1'],clip['c0'],clip['c1']
    d='tmp_seg'; shutil.rmtree(d,ignore_errors=True); os.makedirs(d)
    speed=(t1-t0)/(n/FPS)
    subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t0),'-i',src,'-vf',
        f'setpts=(PTS-STARTPTS)/{speed},fps={FPS},tpad=stop_mode=clone:stop_duration=3','-frames:v',str(n),'-q:v','2',f'{d}/%04d.jpg'],check=True)
    fr=sorted(glob.glob(f'{d}/*.jpg'))
    for k in range(n):
        im=Image.open(fr[min(k,len(fr)-1)]).convert('RGB'); sc=im.width/1280
        u=k/max(n-1,1); u=u*u*(3-2*u)
        x,y,w,h=[(p+(q-p)*u)*sc for p,q in zip(c0,c1)]
        im.crop((x,y,x+w,y+h)).resize((1400,round(1400*h/w)),Image.LANCZOS).save(f'screens/{a+k:04d}.jpg',quality=93)
    shutil.rmtree(d)
print('screens',len(os.listdir('screens')))
