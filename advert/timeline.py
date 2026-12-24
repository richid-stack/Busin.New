"""Every scene, in order. Frames are worked out from the lengths in seconds."""
FPS=24
def S(name,secs,head=None,sub=None,side=0,clips=(),sample=False): return dict(name=name,secs=secs,head=head,sub=sub,side=side,clips=clips,sample=sample)
# A clip: (share of the scene, recording, from s, to s, zoom areas). The recording is always shown whole;
# a zoom area (x, y, width) is measured on a 960 px wide copy of it and shown in a second card underneath.
def C(share,video,t0,t1,*zoom): return (share,video,t0,t1,zoom)
SCENES=[
 S('pile',4.0,'Too much for\none person?'),
 S('tell',3.5,'Just tell\nOpenLobs.'),
 S('build',8.5,'It builds it.','A real build: the page and its code',-1,[
    C(.38,'project-2',6,31.6,(275,190,575)), C(.32,'project-2',62.5,70,(600,140,360),(600,270,360)), C(.30,'project-2',73.4,77,(690,70,270),(690,160,270))]),
 S('design',7.0,'Make it\nyour own.','Design concept for Akosua’s Bakery',1),
 S('ask',6.5,'Ask in plain\nwords.','It works the sums and plans the week',-1,[
    C(.5,'chat',3,13,(252,140,636)), C(.5,'chat',19.6,24.3,(196,95,764),(196,100,764))],True),
 S('chart',3.5,'Numbers in.\nChart out.',None,1,[C(1,'sales',1.5,6.8,(196,115,750))],True),
 S('files',7.0,'It makes the\nfiles.','A slide deck for the bank',-1,[
    C(.33,'deck',42,55,(270,170,580)), C(.22,'deck',72,75,(185,300,440)), C(.45,'deck',97,106,(578,45,380),(578,215,380))]),
 S('tasks',5.0,'It checks its\nown work.','And tells you when a check fails',1,[
    C(.5,'tasks',4.4,7.6,(285,60,575)), C(.5,'tasks',10.6,13.3,(290,70,640),(285,100,610))],True),
 S('routine',4.5,'It runs your\nroutines.','On a canvas you can read',-1,[C(1,'workflow',7,14.5,(208,185,730))],True),
 S('approve',5.0,'It asks before\nit acts.','You approve. Then it runs.',1,[C(1,'approval',1.0,5.4,(205,110,735),(222,120,712))],True),
 S('apps',5.0,'Your apps.\nYour keys.','Bring your own model',-1,[
    C(.45,'integrations',2.3,4.4,(320,190,500)), C(.55,'models',6,11.8,(250,170,465))],True),
 S('install',6.0,'Install it\nyourself.','Open source, on your machine',1),
 S('bridge',6.0,'Connect your\ncomputer.','You choose what it may do',-1,[
    C(.34,'bridge',20,27,(201,150,557)), C(.33,'bridge',39,47,(201,140,557)), C(.33,'bridge',118.5,123,(75,105,620))]),
 S('memory',3.5,'It remembers\nwhat you allow.',None,1,[C(1,'agents',5.0,7.5,(290,325,560))],True),
 S('reef',4.5,'Share it on\nThe Reef.','Agents and projects others can fork',-1,[
    C(.5,'reef',0.8,4.0,(210,90,490)), C(.5,'reef',6.6,9.2,(210,85,490),(210,300,490))],True),
 S('end',6.5),
]
_f=0
for s in SCENES:
    s['a']=_f; _f+=round(s['secs']*FPS); s['b']=_f
TOTAL=_f
AT={s['name']:s for s in SCENES}
CUTS=[s['a'] for s in SCENES[2:]]
SEGMENTS=[]   # (first frame, end frame, recording, t0, t1, zoom areas)
for s in SCENES:
    f=s['a']; n=s['b']-s['a']; done=0
    for i,c in enumerate(s['clips']):
        done+=c[0]; e=s['b'] if i==len(s['clips'])-1 else s['a']+round(n*done)
        SEGMENTS.append((f,e)+tuple(c[1:])); f=e
ZOOM_W,ZOOM_H=4.4,2.2   # the zoom card, in scene units
