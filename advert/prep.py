"""Cut the real app recordings into per-frame screen textures: screens/NNNN.jpg."""
import subprocess, sys, os
from timeline import SEGMENTS, FPS
media=sys.argv[1]; os.makedirs('screens',exist_ok=True)
for a,b,video,t0,t1,(x,y,w,h) in SEGMENTS:
    speed=(t1-t0)/((b-a)/FPS)
    vf=f'setpts=(PTS-STARTPTS)/{speed},fps={FPS},crop={w}:{h}:{x}:{y},scale=1400:-2:flags=lanczos,tpad=stop_mode=clone:stop_duration=2'
    subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t0),'-i',f'{media}/{video}.mp4','-vf',vf,
                    '-frames:v',str(b-a),'-q:v','2','-start_number',str(a),'screens/%04d.jpg'],check=True)
print('screens',len(os.listdir('screens')))
