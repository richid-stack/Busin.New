"""The film: one dive. Each station shows a finished result, then the real recording that proves it."""
FPS=24
FOOT=70      # frames of animation before the recording flies in
def S(name,secs,head=None,sub=None,side=0,clips=(),sample=False): return dict(name=name,secs=secs,head=head,sub=sub,side=side,clips=clips,sample=sample)
# A clip: (share, recording, from s, to s, zoom areas). Zoom area (x, y, width) is measured on a 960 px wide copy.
def C(share,video,t0,t1,*zoom): return (share,video,t0,t1,zoom)
SCENES=[
 S('pile',3.0,'Too much for\none person?'),
 S('tell',3.75,'Just tell\nOpenLobs.'),
 S('web',7.0,'A website,\nbuilt.','From one sentence',-1,[
    C(.45,'project-2',8,31.6,(275,190,575)), C(.55,'project-2',62.5,70,(578,166,380))]),
 S('sums',6.0,'The sums,\ndone.','12 chairs, delivery, total',1,[C(1,'chat',19.6,24.3,(196,95,764))],True),
 S('chart',5.75,'Numbers in.\nChart out.','Six months of sales',-1,[C(1,'sales',1.5,6.8,(196,115,750))],True),
 S('deck',7.0,'A pitch for\nthe bank.','Six slides, ready to send',1,[
    C(.4,'deck',73,75.5,(180,170,750)), C(.6,'deck',97,106,(578,45,380),(578,215,380))]),
 S('apps',6.25,'Your apps.\nOne circle.','Mail, calendar, files, chat, code',-1,[C(1,'integrations',2.3,4.4,(320,190,500))],True),
 S('approve',6.5,'Nothing leaves\nwithout your OK.',None,1,[C(1,'approval',1.0,5.4,(205,110,735),(222,120,712))],True),
 S('routine',6.25,'Set it once.\nIt runs.','Your routines, step by step',-1,[C(1,'workflow',7,14.5,(208,185,730))],True),
 S('checks',6.25,'It checks its\nown work.','And tells you what failed',1,[C(1,'tasks',10.6,13.3,(285,100,610))],True),
 S('computer',7.0,'On your own\ncomputer.','Open source. You choose what it may do',-1,[
    C(.45,'bridge',39,47,(201,140,557)), C(.55,'bridge',118.5,123,(75,105,885))]),
 S('memory',5.75,'It remembers\nwhat you allow.',None,1,[C(1,'agents',5.0,7.5,(290,325,560))],True),
 S('keys',5.75,'Your keys.\nYour model.',None,-1,[C(1,'models',6,11.8,(250,170,465))],True),
 S('reef',6.25,'Share it on\nThe Reef.','Agents and projects others can fork',1,[
    C(1,'reef',0.8,4.0,(210,90,490))],True),
 S('end',6.0),
]
_f=0
for s in SCENES:
    s['a']=_f; _f+=round(s['secs']*FPS); s['b']=_f
TOTAL=_f
AT={s['name']:s for s in SCENES}
STATIONS=[s['name'] for s in SCENES[2:-1]]
CUTS=[s['a'] for s in SCENES[2:]]     # the camera dives at these frames
SEGMENTS=[]   # (first frame, end frame, recording, t0, t1, zoom areas)
for s in SCENES:
    if not s['clips']: continue
    f=s['a']+FOOT; n=s['b']-f; done=0; first=f
    for i,c in enumerate(s['clips']):
        done+=c[0]; e=s['b'] if i==len(s['clips'])-1 else first+round(n*done)
        SEGMENTS.append((f,e)+tuple(c[1:])); f=e
ZOOM_W,ZOOM_H=4.4,2.2
