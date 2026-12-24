"""The OpenLobs advert, 1080x1920. python ad.py -- <first> <step> [--still f,f,f] [--size WxH]"""
import bpy, math, random, sys, os
from mathutils import Vector
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import lob
from lob import lin
from timeline import *

argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene

def link(o,parent=None):
    S.collection.objects.link(o)
    if parent: o.parent=parent
    return o
def empty(name,loc=(0,0,0),parent=None):
    o=bpy.data.objects.new(name,None); o.location=loc; return link(o,parent)
def mat(col,rough=.4,emit=0.,trans=0.,coat=0.,name='m'):
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=lin(col); b.inputs['Roughness'].default_value=rough
    b.inputs['Coat Weight'].default_value=coat
    if emit: b.inputs['Emission Color'].default_value=lin(col); b.inputs['Emission Strength'].default_value=emit
    if trans: b.inputs['Transmission Weight'].default_value=trans; b.inputs['IOR'].default_value=1.15
    return m
def flat(col,strength=1.0):
    m=bpy.data.materials.new('flat'); m.use_nodes=True; n=m.node_tree
    e=n.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value=lin(col); e.inputs['Strength'].default_value=strength
    n.links.new(e.outputs[0],n.nodes['Material Output'].inputs[0]); return m

def rbox(w,h,d,r,m,loc=(0,0,0),parent=None):
    pts=[]
    for cx,cz,a0 in ((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)):
        for i in range(9):
            a=math.radians(a0+i*90/8); pts.append((cx+r*math.cos(a),cz+r*math.sin(a)))
    n=len(pts)
    V=[(x,-d/2,z) for x,z in pts]+[(x,d/2,z) for x,z in pts]
    F=[list(range(n)),list(range(2*n-1,n-1,-1))]+[[i,i+n,(i+1)%n+n,(i+1)%n] for i in range(n)]
    me=bpy.data.meshes.new('rb'); me.from_pydata(V,[],F); me.materials.append(m)
    o=link(bpy.data.objects.new('rb',me),parent); o.location=loc
    b=o.modifiers.new('b','BEVEL'); b.width=min(d*.3,.035); b.segments=3; b.limit_method='ANGLE'
    return o

FB=bpy.data.fonts.load(HERE+'/geist700.ttf'); FM=bpy.data.fonts.load(HERE+'/geist500.ttf')
def text(t,size,m,loc,parent=None,font=None,align='CENTER',ext=.01):
    c=bpy.data.curves.new('t','FONT'); c.body=t; c.size=size; c.font=font or FB
    c.align_x=align; c.align_y='CENTER'; c.extrude=ext; c.materials.append(m); c.space_line=.95
    o=link(bpy.data.objects.new('t',c),parent); o.location=loc; o.rotation_euler=(math.pi/2,0,0)
    return o

white=flat('#FFFFFF',1.0); sky=flat('#8FE3FF',1.0); coraltx=flat('#FF8A7D',1.0); ink=flat('#0A1B2E')

# ---------- world, camera, lights ----------
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; nt=w.node_tree
tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); mr=nt.nodes.new('ShaderNodeMapRange'); rp=nt.nodes.new('ShaderNodeValToRGB')
nt.links.new(tc.outputs['Generated'],sp.inputs[0]); nt.links.new(sp.outputs['Z'],mr.inputs['Value'])
mr.inputs['From Min'].default_value=-.38; mr.inputs['From Max'].default_value=.42
nt.links.new(mr.outputs[0],rp.inputs[0])
el=rp.color_ramp.elements; el[0].position=0; el[0].color=lin('#04101F'); el[1].position=1; el[1].color=lin('#1A8FB4')
e=rp.color_ramp.elements.new(.52); e.color=lin('#0A3A63')
nt.links.new(rp.outputs[0],nt.nodes['Background'].inputs['Color'])
cam=link(bpy.data.objects.new('c',bpy.data.cameras.new('c'))); S.camera=cam
cam.rotation_euler=(math.pi/2,0,0); cam.data.lens=50
cam.data.dof.use_dof=True; cam.data.dof.focus_distance=12; cam.data.dof.aperture_fstop=.4
def light(loc,col,e,size):
    l=bpy.data.lights.new('l','AREA'); l.energy=e; l.color=lin(col)[:3]; l.size=size
    o=link(bpy.data.objects.new('l',l)); o.location=loc
    o.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler()
light((-4,-6,5),'#FFF2E6',520,4); light((5,-4,0),'#8FDCFF',180,3); light((4,3,2),'#37C8FF',700,2.5); light((-5,2,-1),'#FF9A8A',320,2.5); light((0,2,8),'#BDEFFF',600,5)

# ---------- reef and bubbles ----------
glass=mat('#CFF6FF',.02,trans=1)
def ico(r,loc,m,parent=None,sub=3):
    import bmesh
    me=bpy.data.meshes.new('s'); bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=r); bm.to_mesh(me); bm.free()
    me.materials.append(m)
    for p in me.polygons: p.use_smooth=True
    o=link(bpy.data.objects.new('s',me),parent); o.location=loc; return o
drift=[]
for i in range(55):
    y=random.uniform(1.2,13); k=1+y/13
    p=(random.uniform(-3.2,3.2)*k,y,random.uniform(-6,6)*k)
    drift.append((ico(random.uniform(.02,.1),p,glass),Vector(p),random.uniform(.25,.8),random.uniform(0,6.3)))
burst=[]
for i in range(50):
    o=ico(random.uniform(.04,.2),(0,0,-20),glass)
    burst.append((o,random.uniform(-2.6,2.6),random.uniform(.8,3.5),random.uniform(-1,1),random.uniform(.8,1.25)))
cols=['#FF6B5E','#FF9F6E','#7B5CFF','#19C3B1','#F04F9A','#FFC857']
cm=[mat(c,.5,emit=.06) for c in cols]
corals=[]
def branch(p,d,r,depth,m,root):
    q=p+d
    c=bpy.data.curves.new('b','CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=3; c.use_fill_caps=True
    s=c.splines.new('BEZIER'); s.bezier_points.add(1)
    a,b=s.bezier_points; a.co=p; b.co=q
    for bp in (a,b): bp.handle_left_type=bp.handle_right_type='AUTO'
    b.radius=.75; c.materials.append(m); link(bpy.data.objects.new('b',c),root); ico(r*.82,q,m,root,2)
    if depth>0:
        for _ in range(2):
            v=Vector((random.uniform(-.6,.6),random.uniform(-.3,.3),random.uniform(.35,.75)))
            branch(q,v*(.5+.14*depth),r*.72,depth-1,m,root)
for x,y,sc,ci in [(-2.5,.8,1.0,0),(-1.5,4,.9,2),(-3.5,5,1.4,3),(2.4,1.2,1.05,4),(1.4,4.5,.9,5),(3.6,6,1.5,0),(-.6,8,1.1,3),(1,10,1.0,2)]:
    base=Vector((x,y,-4.7-y*.3)); root=empty('coral',base)
    branch(Vector((0,0,0)),Vector((random.uniform(-.2,.2),0,.85*sc)),.14*sc,3,cm[ci],root)
    corals.append((root,random.uniform(0,6.3)))
rock=mat('#0C2741',.8)
for i in range(30):
    y=random.uniform(0,11); o=ico(random.uniform(.25,.8),(random.uniform(-4.5,4.5),y,-5.1-y*.3),rock); o.scale.z=.5

# ---------- groups ----------
def kids(o):
    yield o
    for c in o.children: yield from kids(c)
def show(group,on):
    for o in kids(group):
        o.hide_render=not on

# ---------- the lobster ----------
rig=lob.build((0,0,0),1.0)
def bake():
    dg=bpy.context.evaluated_depsgraph_get()
    for o in list(kids(rig['root'])):
        if o.type=='MESH' and o.modifiers:
            me=bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            o.modifiers.clear(); o.data=me
            for p in me.polygons: p.use_smooth=True
bake()

# ---------- request cards ----------
card_m=mat('#F6FBFF',.3,emit=.45); hot_m=mat('#FF6B5E',.3,emit=.35); dark_m=mat('#0B1F35',.22,coat=.8)
def card(who,t,m,tm,wm):
    g=empty('card'); wdt=3.0
    rbox(wdt,1.04,.16,.36,m,parent=g)
    text(who,.17,wm,(-wdt/2+.28,-.11,.24),g,FM,'LEFT'); text(t,.245,tm,(-wdt/2+.28,-.11,-.12),g,FB,'LEFT')
    return g
CARDS=[ # object, resting place, tilt, arrival frame
 (card('Akosua','Build my website?',card_m,ink,ink),(-.62,0,1.95),.10,3),
 (card('Kwame','Cheapest invoicing app?',dark_m,white,sky),(.66,.3,.95),-.11,13),
 (card('Ama','Send the morning brief.',hot_m,ink,ink),(-.66,-.1,-.05),.07,23),
 (card('Yaw','Loan slides today!',card_m,ink,ink),(.62,-.2,-1.05),-.08,33),
]

# ---------- headlines ----------
def headline(t,sub=None,size=.50):
    g=empty('head'); lines=t.count('\n')+1
    text(t,size,white,(0,0,0),g)
    if sub: text(sub,.23,sky,(0,0,-size*.62*lines-.22),g,FM)
    return g
HEADS=[(sc['a']+(6 if sc['a']==0 else 4),sc['b'],headline(sc['head'],sc['sub']),3.55) for sc in SCENES if sc['head']]

# ---------- the single request ----------
pill=empty('pill')
rbox(4.3,1.7,.2,.42,card_m,parent=pill)
msg="Build a website for\nAkosua’s Bakery."
typed=text('',.31,ink,(-1.85,-.13,.22),pill,FB,'LEFT')
send=empty('send',(1.62,-.16,-.42),pill)
rbox(.62,.5,.16,.25,mat('#2E8BFF',.25,emit=1.2),parent=send)
text('↑',.34,white,(0,-.1,0),send)

# ---------- the recording: the whole window, and a zoom card under it ----------
import json
META={int(k):v for k,v in json.load(open('meta.json')).items()}
frame_m=mat('#2E8BFF',.2,emit=1.5); coral_m=mat('#FF6B5E',.3,emit=2.2)
def picture(name):
    g=empty(name)
    sm=bpy.data.materials.new('scr'); sm.use_nodes=True; n=sm.node_tree
    tx=n.nodes.new('ShaderNodeTexImage'); em=n.nodes.new('ShaderNodeEmission')
    n.links.new(tx.outputs[0],em.inputs['Color']); n.links.new(em.outputs[0],n.nodes['Material Output'].inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=1); p=bpy.context.object; p.parent=g
    p.rotation_euler=(math.pi/2,0,0); p.location=(0,-.09,0); p.data.materials.append(sm)
    return dict(g=g,plane=p,tx=tx,unit=None,key=None)
def put(P,path,wd,ht,edge_m):
    key=(round(wd,2),round(ht,2))
    if P['key']!=key:
        P['key']=key
        if P['unit']:
            me=P['unit'].data; bpy.data.objects.remove(P['unit']); bpy.data.meshes.remove(me)
        P['unit']=rbox(wd+.1,ht+.1,.14,.08,edge_m,parent=P['g'])
    P['plane'].scale=(wd,ht,1)
    if path!=P.get('path'):
        P['path']=path; old=P['tx'].image; P['tx'].image=bpy.data.images.load(os.path.abspath(path))
        if old: bpy.data.images.remove(old)
screen=picture('screen'); zoomc=picture('zoomc')
marks=[rbox(1,1,.04,.001,coral_m) for _ in range(4)]
def place(f):
    """page size and centre, and the zoomed area on it (scene units)"""
    m=META[f]; asp=m['asp']
    if m['rect'] is None: ht=5.0; wd=ht*asp
    else: wd=min(4.5,2.85*asp); ht=wd/asp
    cz=2.35-ht/2
    r=None
    if m['rect']:
        x,y,w,h=m['rect']; r=(-wd/2+(x+w/2)*wd, cz+ht/2-(y+h/2)*ht, w*wd, h*ht)
    return wd,ht,cz,r
def zoom_slot(f):
    wd,ht,cz,r=place(f); return (0.0, cz-ht/2-.14-ZOOM_H/2, ZOOM_W, ZOOM_H)

okpill=empty('ok'); rbox(2.5,.72,.18,.36,mat('#22C55E',.25,emit=.9),parent=okpill); text('Approved',.34,white,(0,-.12,0),okpill)

# ---------- install, typed out (the commands in the README) ----------
term=empty('term')
rbox(4.4,3.5,.2,.22,mat('#0A1524',.25,coat=.8),parent=term)
for i,c_ in enumerate(('#FF5F57','#FEBC2E','#28C840')): ico(.075,(-1.92+i*.23,-.13,1.47),flat(c_),term,2)
text('Terminal',.17,sky,(0,-.13,1.47),term,FM)
LINES=['git clone https://github.com/\n   richid-stack/Busin.New','npm install','add your model key to .env','gcloud auth application-\n   default login','npm run dev']
rows=[]; z=1.0
for ln in LINES:
    text('$',.21,flat('#28C840'),(-1.95,-.13,z),term,FB,'LEFT')
    t_=text('',.21,white,(-1.7,-.13,z),term,FM,'LEFT'); t_.data.align_y='TOP_BASELINE'; t_.location.z=z-.07
    rows.append(t_); z-=.56 if '\n' in ln else .4
ready=empty('ready',(0,0,-1.42),term)
rbox(3.6,.46,.12,.23,mat('#22C55E',.3,emit=.8),parent=ready); text('OpenLobs is on localhost:3000',.21,white,(0,-.09,0),ready)

# ---------- ending ----------
end=empty('end')
text('OpenLobs',.86,white,(0,0,.0),end,FB,ext=.09)
text('Delegate the work.\nStay in control.',.33,sky,(0,0,-1.05),end,FM)
by=empty('by',(0,0,-5.0))
rbox(3.9,.62,.14,.31,dark_m,parent=by)
text('brought to you by Mensah Labs',.215,white,(0,-.1,0),by,FM)

# ---------- animation ----------
def clamp(x): return max(0.,min(1.,x))
def ramp(f,a,b): return clamp((f-a)/(b-a))
def out3(x): return 1-(1-x)**3
def inout(x): return x*x*(3-2*x)
def back(x):
    c=1.9; x-=1; return 1+(c+1)*x**3+c*x**2
def pop(f,a,d=12): return max(back(ramp(f,a,a+d)),.001)
# lobster positions, scene by scene: frame -> x, z, scale, turn
KEYS=[(0,0,-3.1,.7,0),(AT['tell']['a'],0,-3.1,.7,0),(AT['tell']['a']+24,0,-2.35,.95,0),(AT['tell']['b']-8,0,-2.35,.95,0)]
for sc in SCENES[2:-1]:
    x=sc['side']*1.2; pose_=(x,-3.74,.54,-.2*sc['side'])
    KEYS+=[(sc['a']+16,)+pose_,(sc['b']-8,)+pose_]
E0=AT['end']['a']
KEYS+=[(E0+24,0,.95,1.05,0),(TOTAL,0,.95,1.09,0)]
def lobkey(f):
    for a,b in zip(KEYS,KEYS[1:]):
        if a[0]<=f<=b[0]:
            u=inout((f-a[0])/max(b[0]-a[0],1)); return [a[i]+(b[i]-a[i])*u for i in range(1,5)]
    return list(KEYS[-1][1:])
# ---------- acting: what the lobster does, frame by frame ----------
T0=AT['tell']['a']
TAP=AT['approve']['a']+66
IDLE={'L':((-1.18,-.25,-.02),.18,'relax'),'R':((1.18,-.25,-.02),-.18,'relax')}
def H(x,z,roll,g,y=-.3): return ((x,y,z),roll,g)
EV=[]   # (from, to, hands, extras)
def ev(a,b,L=None,R=None,**kw): EV.append((int(a),int(b),{'L':L,'R':R},kw))
def inner(sc):   # the hand nearer the middle of the screen
    return 'L' if sc['side']>0 else 'R'
def one(sc,a,b,x,z,roll,g,y=-.3,**kw):
    s=inner(sc); m=-1 if s=='L' else 1
    ev(a,b,**{s:H(m*x,z,-m*roll,g,y)},**kw)
def both(a,b,x,z,roll,g,y=-.3,**kw): ev(a,b,H(-x,z,roll,g,y),H(x,z,-roll,g,y),**kw)
def point(sc,a,b,**kw): one(sc,a,b,1.12,1.2,.55,'point',-.45,**kw)
def thumb(sc,a,b,**kw): one(sc,a,b,1.22,.35,.05,'thumb',**kw)
def clap(a,b,**kw): both(a,b,.62,-.1,.5,'open',-.75,clap=True,**kw)
def typing(a,b,**kw): both(a,b,.62,-.28,.25,'relax',-.8,wiggle=1.0,pitch=.55,**kw)
def surprise(a,b,**kw): both(a,b,1.15,.55,-.12,'open',mouth='open',brow=1.0,**kw)

# hello, then buried in requests
ev(0,14,R=H(1.25,.75,.3,'open'),wave=True,mouth='open')
both(14,T0,.98,.12,.2,'open',-.55,mouth='o',brow=1.0)
# types the request, then presses send with a finger
typing(T0+29,T0+60,mouth='smile')
ev(T0+61,T0+78,R=((1.55,-.6,2.55),-.15,'point'),mouth='o',brow=.6)
thumb(dict(side=-1),T0+79,AT['tell']['b'],mouth='open',say='On it!')
B=AT['build']; P1=SEGMENTS[1][0]
typing(B['a']+20,P1-4,say='On it!',saying=(B['a']+10,B['a']+40))
surprise(P1+4,P1+40,say='Ta-da!')
point(B,P1+48,B['b']-6)
D=AT['design']; point(D,D['a']+24,D['a']+86); thumb(D,D['a']+92,D['b']-6,mouth='open',say='Nice.')
A=AT['ask']; typing(A['a']+22,A['a']+66); point(A,A['a']+80,A['b']-50,say='Adding it up'); thumb(A,A['b']-46,A['b']-6,say='4,320. Done.',mouth='open')
C_=AT['chart']; surprise(C_['a']+20,C_['a']+52,say='Look at that!'); point(C_,C_['a']+56,C_['b']-4)
F=AT['files']; typing(F['a']+22,F['a']+54); point(F,F['a']+62,F['a']+112,say='Your deck.'); clap(F['a']+120,F['b']-8,say='Six slides!',mouth='open')
K=AT['tasks']; thumb(K,K['a']+28,K['a']+58,say='Passed.',mouth='open')
one(K,K['a']+70,K['b']-6,.95,.05,.7,'ok',-.6,brow=-.8,mouth='o',say='One failed.')
R_=AT['routine']; point(R_,R_['a']+24,R_['b']-10,say='Every Monday.',sweep=True)
P=AT['approve']
both(P['a']+14,P['a']+50,.9,-.05,.6,'open',-.55,mouth='o',brow=1.0,say='Your OK?')
ev(TAP-14,TAP+8,R=((1.17,-.6,3.45),.05,'point'),mouth='o',brow=.5,tap=TAP)
thumb(P,TAP+12,P['b']-6,mouth='open',say='Sent!')
W=AT['apps']; point(W,W['a']+22,W['a']+54); one(W,W['a']+62,W['b']-8,1.2,.35,.1,'ok',say='Your keys.')
I=AT['install']; typing(I['a']+14,I['b']-42,say='git clone...',saying=(I['a']+16,I['a']+56)); clap(I['b']-36,I['b']-4,say='Running!',mouth='open')
G_=AT['bridge']; point(G_,G_['a']+24,G_['a']+80); one(G_,G_['a']+88,G_['b']-8,1.2,.3,.1,'ok',say='Only what you tick.')
M=AT['memory']; one(M,M['a']+20,M['b']-6,.98,.72,.75,'point',-.75,say='Noted.',brow=.5)
V=AT['reef']; ev(V['a']+22,V['a']+52,L=H(-1.25,.75,-.3,'open'),R=None,wave=True,mouth='open',say='Share it!'); point(V,V['a']+58,V['b']-6)
E0=AT['end']['a']
ev(E0+22,E0+70,R=H(1.25,.7,.3,'open'),wave=True,mouth='open')
both(E0+80,TOTAL+20,1.2,.3,0,'thumb',mouth='open',brow=.6,wink=(E0+96,E0+108))

bubbles_={}
def bubble(t):
    if t not in bubbles_:
        g=empty('say'); w=max(.9,len(t)*.118+.4)
        rbox(w,.5,.1,.24,card_m,parent=g); text(t,.21,ink,(0,-.07,0),g)
        bubbles_[t]=g
    return bubbles_[t]
SAYS=[]
for a,b,_,kw in EV:
    if 'say' in kw:
        a2,b2=kw.get('saying',(a,b)); SAYS.append((a2,b2,bubble(kw['say'])))

def act(f,t):
    x,z,s,turn=lobkey(f)
    R=rig['root']; R.location=(x,-.3,z+math.sin(t*2.3)*.04); R.scale=(s,)*3; R.rotation_euler=(0,0,turn+math.sin(t*1.2)*.06)
    mouth='smile'; brow=0.0; wiggle=0.0; tap=0; wink=False; nod=math.sin(t*1.9)*.04; tilt=math.sin(t*1.5)*.05
    hands={k:[Vector(v[0]),v[1],v[2],0.0] for k,v in IDLE.items()}
    for a,b,hh,kw in EV:
        if not a<=f<b+6: continue
        w=inout(ramp(f,a,a+7))*(1-inout(ramp(f,b-1,b+6)))
        if w<=0: continue
        for k,v in hh.items():
            if v is None: continue
            h=hands[k]; m=-1 if k=='L' else 1
            pos=Vector(v[0]); roll=v[1]
            if kw.get('wave'): roll+=math.sin(t*13)*.35
            if kw.get('clap'): pos.x+=m*abs(math.sin(t*11))*.34; roll*=abs(math.cos(t*11))*.6+.4
            if kw.get('sweep'): pos.x+=math.sin((f-a)/FPS*2.4)*.22
            if kw.get('wiggle'): pos.z+=math.sin(t*19+m*1.6)*.05
            if kw.get('tap'): pos.y+=-.25*math.sin(math.pi*ramp(f,kw['tap']-3,kw['tap']+4))
            h[0]=h[0].lerp(pos,w); h[1]+=(roll-h[1])*w; h[2]=(h[2],v[2],w) if isinstance(h[2],str) else v[2]; h[3]=kw.get('pitch',0.0)*w
        if w>.5:
            mouth=kw.get('mouth',mouth); brow=kw.get('brow',brow); wiggle=kw.get('wiggle',wiggle)
            if 'wink' in kw: wink=kw['wink'][0]<=f<kw['wink'][1]
    # eyes follow what is happening
    if f<T0:
        arrived=[c for c in CARDS if c[3]<=f]
        look=((.35 if arrived[-1][1][0]>0 else -.35) if arrived else 0, -.22 if arrived else 0)
        nod+=-.08 if arrived else 0
    elif f in META and META[f]['rect']:
        wd,ht,cz,r=place(f); tx_,tz=(r[0],r[1])
        look=(max(-.4,min(.4,(tx_-x)*.22)), -.3)
        tilt+=-.06 if x>0 else .06
    elif AT['build']['a']<=f<E0: look=(.3 if x<0 else -.3,-.28)
    elif T0+22<=f<AT['tell']['b']: look=(0,-.3)
    else: look=(0,0)
    blink=max(0,1-abs((f%61)-3)/3)
    lob.pose(rig,blink=blink,look=look,mouth=mouth,brow=brow,tilt=tilt,nod=nod,ant=math.sin(t*2.7)*.1+(.2 if mouth=='o' else 0))
    if wink: rig['eyeR'].scale=(1,1,.1)
    for k in 'LR':
        h=hands[k]; pos=h[0]+Vector((0,0,math.sin(t*2.6+(0 if k=='L' else 1.7))*.035))
        lob.set_hand(rig['hand'+k],pos,h[1],h[2],pitch=h[3],wiggle=wiggle,t=t)
    for g in bubbles_.values(): show(g,False)
    for a,b,g in SAYS:
        if a<=f<b:
            show(g,True); side=-1 if x>0 else 1
            if abs(x)<.3: g.location=(1.35,-.6,z+1.25*s)
            else: g.location=(side*.82,-.5,-3.55)
            g.scale=(pop(f,a,9),)*3; g.rotation_euler=(0,math.sin(t*3)*.03,0)
    ring.hide_render=not (TAP<=f<TAP+12)
    if not ring.hide_render: ring.scale=(.2+(f-TAP)*.09,)*3

def ring_mesh():
    c=bpy.data.curves.new('ring','CURVE'); c.dimensions='3D'; c.bevel_depth=.03
    sp=c.splines.new('POLY'); sp.points.add(31); sp.use_cyclic_u=True
    for i,p in enumerate(sp.points): p.co=(math.cos(i*math.pi/16)*.4,0,math.sin(i*math.pi/16)*.4,1)
    c.materials.append(white); return link(bpy.data.objects.new('ring',c))
ring=ring_mesh()
tag=text('Real app, sample data',.13,sky,(0,-.1,-4.16),None,FM)

def update(f):
    t=f/FPS
    still_=.12 if (f in META or AT['install']['a']<=f<AT['install']['b']) else 1.0
    cam.location=(math.sin(t*.45)*.14*still_,-12+.3*math.sin(t*.3)*still_,math.sin(t*.37)*.1*still_)
    for o,p,sp,ph in drift:
        z=(p.z+sp*t+7)%14-7; o.location=(p.x+math.sin(t*.8+ph)*.12,p.y,z)
    for root,ph in corals: root.rotation_euler=(0,math.sin(t*1.1+ph)*.05,0)
    for o,x,y,off,k in burst:
        near=[c for c in CUTS if abs(f-c)<=12]
        if near:
            u=(f-near[0]+12)/24
            o.hide_render=False; o.location=(x+math.sin(u*7+off*3)*.15,y,-7+15*clamp(u*k+off*.12))
        else: o.hide_render=True
    act(f,t)
    # cards arrive, then get pulled into one
    T0=AT['tell']['a']
    for i,(g,p,tilt,a) in enumerate(CARDS):
        on=a<=f<T0+28; show(g,on)
        if not on: continue
        u=back(ramp(f,a,a+13)); side=-1 if i%2==0 else 1
        v=inout(ramp(f,T0+i*3,T0+20+i*2))
        pos=Vector((p[0]+side*4.5*(1-u), p[1], p[2]+math.sin(t*2.6+i)*.09))
        g.location=pos.lerp(Vector((0,-.4,1.0)),v); g.scale=(max(1-.96*v,.02),)*3
        g.rotation_euler=(0,tilt*(2-u)+v*side*1.6+math.sin(t*1.8+i)*.025,side*.12*(1-v))
    on=T0+22<=f<AT['tell']['b']; show(pill,on)
    if on:
        pill.location=(0,-.4,1.0+inout(ramp(f,AT['tell']['b']-8,AT['tell']['b']))*5); pill.scale=(pop(f,T0+22),)*3
        pill.rotation_euler=(0,0,math.sin(t*1.5)*.05)
        n_=int(len(msg)*ramp(f,T0+29,T0+62)); typed.data.body=msg[:n_]+('|' if (f//6)%2==0 and n_<len(msg) else '')
        press=1-.28*math.sin(math.pi*ramp(f,T0+64,T0+74)); send.scale=(press,)*3
    for a,b,g,z0 in HEADS:
        on=a<=f<b; show(g,on)
        if on:
            u=pop(f,a,12); g.location=(0,-.5,z0+(1-u)*.5); g.scale=(max(u,.001),)*3
    # recordings: whole window first, then the zoom card grows out of the marked area
    sc=next((c for c in SCENES if c['a']<=f<c['b']),None)
    on=f in META
    show(screen['g'],on)
    zon=False
    if on:
        wd,ht,cz,r=place(f); put(screen,f'screens/{f:04d}.jpg',wd,ht,frame_m)
        u=out3(ramp(f,sc['a'],sc['a']+12)); side=sc['side'] or 1
        screen['g'].location=((1-u)*side*6,0,cz)
        zon=r is not None and f>=sc['a']+18
    show(zoomc['g'],zon)
    for mk in marks: mk.hide_render=not zon
    if zon:
        put(zoomc,f'zooms/{f:04d}.jpg',ZOOM_W,ZOOM_H,coral_m)
        u=inout(ramp(f,sc['a']+20,sc['a']+34)); sx,sz,sw,sh=zoom_slot(f)
        x=r[0]+(sx-r[0])*u; z=r[1]+(sz-r[1])*u; k=r[2]/sw+(1-r[2]/sw)*u
        zoomc['g'].location=(x,-.22,z); zoomc['g'].scale=(k,k,k)
        cx,czz,cw,chh=r; t_=.028
        for mk,(mx,mz,mw,mh) in zip(marks,((cx,czz+chh/2,cw+t_,t_),(cx,czz-chh/2,cw+t_,t_),(cx-cw/2,czz,t_,chh),(cx+cw/2,czz,t_,chh))):
            mk.location=(mx,-.13,mz); mk.scale=(mw,1,mh)
    tag.hide_render=not (sc and sc['sample'] and f>=sc['a']+10)
    # install terminal
    I=AT['install']; on=I['a']<=f<I['b']; show(term,on)
    if on:
        u=out3(ramp(f,I['a'],I['a']+14))
        term.location=((1-u)*5.5,0,.0+math.sin(t*1.4)*.05); term.rotation_euler=(0,0,(1-u)*.9+.08-.13*ramp(f,I['a'],I['b']))
        start=I['a']+12
        for ln,row in zip(LINES,rows):
            dur=max(8,int(len(ln)*.45)); n_=int(len(ln)*ramp(f,start,start+dur)); row.data.body=ln[:n_]; start+=dur+5
        if f<start: show(ready,False)
        else: ready.scale=(pop(f,start,10),)*3
    A=TAP; on=A<=f<AT['approve']['b']; show(okpill,on)
    if on: okpill.location=(-.85,-.6,-3.45); okpill.scale=(pop(f,A,10)*.75,)*3; okpill.rotation_euler=(0,-.07,0)
    # ending
    on=f>=E0+8; show(end,on); show(by,f>=E0+52)
    if on:
        u=pop(f,E0+12,18); end.location=(0,-.3,-.85+math.sin(t*2)*.03); end.scale=(max(u,.001),)*3
        end.rotation_euler=(0,0,.35*(1-out3(ramp(f,E0+12,E0+50))))
    if f>=E0+52: by.location=(0,-.4,-3.0-(1-out3(ramp(f,E0+52,E0+70)))*2.5)

S.view_settings.view_transform='Standard'
S.render.engine='CYCLES'; c=S.cycles
c.samples=24; c.use_denoising=True; c.max_bounces=5; c.use_adaptive_sampling=True; c.adaptive_threshold=.03
S.render.use_persistent_data=True
size=(1080,1920); still=None
if '--size' in argv: size=tuple(int(v) for v in argv[argv.index('--size')+1].split('x'))
if '--still' in argv: still=[int(v) for v in argv[argv.index('--still')+1].split(',')]
S.render.resolution_x,S.render.resolution_y=size
S.render.image_settings.file_format='JPEG'; S.render.image_settings.quality=94
os.makedirs('frames',exist_ok=True)
todo=still if still else range(int(argv[0]),TOTAL,int(argv[1]))
for f in todo:
    update(f)
    S.render.filepath=os.path.abspath(f'frames/{f:04d}.jpg')
    bpy.ops.render.render(write_still=True)
    print('DONE',f,flush=True)
