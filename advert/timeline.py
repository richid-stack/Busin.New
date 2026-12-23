"""Every scene, in order. Frames are worked out from the lengths in seconds."""
FPS=24
def S(name,secs,head=None,sub=None,side=0,clips=()): return dict(name=name,secs=secs,head=head,sub=sub,side=side,clips=clips)
# a clip: (share of the scene, recording, from s, to s, crop at start, crop at end)  crop = x,y,w,h in a 1280x720 frame
def C(share,video,t0,t1,c0,c1=None):
    if c1 is None:  # gentle push in
        x,y,w,h=c0; c1=(x+w*.035,y+h*.035,w*.93,h*.93)
    return (share,video,t0,t1,c0,c1)
SCENES=[
 S('pile',4.0,'Too much for\none person?'),
 S('tell',3.5,'Just tell\nOpenLobs.'),
 S('build',8.0,'It builds it.','A real build: the page and its code',-1,[
    C(.38,'BUILD',0,0,(0,0,0,0)), C(.32,'BUILD',0,0,(0,0,0,0)), C(.30,'BUILD',0,0,(0,0,0,0))]),
 S('design',8.0,'Make it\nyour own.','Design concept for Akosua’s Bakery',1,[C(1,'SITE',0,0,(0,0,0,0))]),
 S('research',4.0,'It researches.','Answers come back with links',1,[
    C(.4,'specialist-work',7.8,10.6,(152,30,720,560)), C(.6,'specialist-work',12.4,14.6,(155,80,940,500),(170,140,600,320))]),
 S('files',4.5,'It makes the\nfiles.','A slide deck for the bank',-1,[
    C(.5,'reef-tour',36.0,39.0,(712,40,410,550)), C(.5,'reef-tour',43.5,47.5,(622,36,490,540))]),
 S('tasks',4.0,'It checks its\nown work.','You set the checks',1,[
    C(1,'feature-tasks',13.2,17.6,(370,20,760,500),(385,30,730,480))]),
 S('routine',4.0,'It runs your\nroutines.','On a canvas you can read',-1,[
    C(1,'automation-run',45.6,50.2,(330,215,700,300))]),
 S('approve',4.5,'It asks before\nit acts.','You approve. Then it runs.',1,[
    C(1,'ad-main',10.6,13.6,(205,155,880,305),(380,215,720,250))]),
 S('apps',4.0,'Your apps.\nYour keys.','Bring your own model',-1,[
    C(.5,'feature-integrations',0.3,2.2,(515,170,540,430)), C(.5,'feature-integrations',3.0,5.2,(450,60,540,520))]),
 S('install',6.0,'Install it\nyourself.','Open source, on your machine',1),
 S('bridge',5.5,'Connect your\ncomputer.','You choose what it may do',-1,[
    C(.36,'bridge-install',2.0,7.0,(372,100,540,420)), C(.36,'bridge-install',9.5,12.5,(228,60,820,470)), C(.28,'bridge-install',24.0,27.0,(560,390,490,250))]),
 S('memory',3.5,'It remembers\nwhat you allow.',None,1,[
    C(1,'feature-agents-reef',2.55,3.6,(420,50,660,540))]),
 S('reef',4.0,'Share it on\nThe Reef.','Agents and projects others can fork',-1,[
    C(.5,'feature-agents-reef',4.0,5.7,(390,30,720,590)), C(.5,'feature-agents-reef',6.2,7.8,(390,30,720,590))]),
 S('end',6.5),
]
_f=0
for s in SCENES:
    s['a']=_f; _f+=round(s['secs']*FPS); s['b']=_f
TOTAL=_f
AT={s['name']:s for s in SCENES}
CUTS=[s['a'] for s in SCENES[2:]]
SEGMENTS=[]   # (first frame, end frame, recording, t0, t1, crop0, crop1)
for s in SCENES:
    f=s['a']; n=s['b']-s['a']; done=0
    for i,c in enumerate(s['clips']):
        done+=c[0]; e=s['b'] if i==len(s['clips'])-1 else s['a']+round(n*done)
        SEGMENTS.append((f,e)+tuple(c[1:])); f=e
