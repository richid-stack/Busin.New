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
for i in range(90):
    o=ico(random.uniform(.05,.32),(0,0,-20),glass)
    burst.append((o,random.uniform(-2.6,2.6),random.uniform(-3.2,-.6),random.uniform(-1,1),random.uniform(.8,1.25)))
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
HEADS=[(sc['a']+(6 if sc['a']==0 else 4),sc['b'],headline(sc['head'],sc['sub']),3.2) for sc in SCENES if sc['head']]

# ---------- the single request ----------
pill=empty('pill')
rbox(4.3,1.7,.2,.42,card_m,parent=pill)
msg="Build a website for\nAkosua’s Bakery."
typed=text('',.31,ink,(-1.85,-.13,.22),pill,FB,'LEFT')
send=empty('send',(1.62,-.16,-.42),pill)
rbox(.62,.5,.16,.25,mat('#2E8BFF',.25,emit=1.2),parent=send)
text('↑',.34,white,(0,-.1,0),send)

# ---------- recording screen ----------
screen=empty('screen')
frame_m=mat('#2E8BFF',.2,emit=1.5)
bezel=empty('bezel',parent=screen); frames={}
sm=bpy.data.materials.new('scr'); sm.use_nodes=True; n=sm.node_tree
tx=n.nodes.new('ShaderNodeTexImage'); em=n.nodes.new('ShaderNodeEmission')
n.links.new(tx.outputs[0],em.inputs['Color']); n.links.new(em.outputs[0],n.nodes['Material Output'].inputs[0])
bpy.ops.mesh.primitive_plane_add(size=1); glassp=bpy.context.object; glassp.parent=screen
glassp.rotation_euler=(math.pi/2,0,0); glassp.location=(0,-.1,0); glassp.data.materials.append(sm)
def size_of(asp):
    wd=min(4.45,4.25*asp); return wd,wd/asp
ASPECT={}
def aspect(path):
    if path not in ASPECT:
        im=bpy.data.images.load(path); ASPECT[path]=im.size[0]/im.size[1]; bpy.data.images.remove(im)
    return ASPECT[path]
unit=rbox(1,1,.16,.035,frame_m,parent=bezel)   # the bezel, rebuilt when the shape changes
last=[None]
def bezel_to(wd,ht):
    global unit
    key=(round(wd,2),round(ht,2))
    if last[0]==key: return
    last[0]=key; me=unit.data; bpy.data.objects.remove(unit); bpy.data.meshes.remove(me)
    unit=rbox(wd+.14,ht+.14,.16,.12,frame_m,parent=bezel)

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
KEYS=[(0,0,-3.05,.7,0),(AT['tell']['a'],0,-3.05,.7,0),(AT['tell']['a']+24,0,-2.35,.95,0),(AT['tell']['b']-8,0,-2.35,.95,0)]
for sc in SCENES[2:-1]:
    x=sc['side']*1.42; pose_=(x,-3.1,.6,-.42*sc['side'])
    KEYS+=[(sc['a']+16,)+pose_,(sc['b']-8,)+pose_]
E0=AT['end']['a']
KEYS+=[(E0+24,0,1.35,1.0,0),(TOTAL,0,1.35,1.04,0)]
def lobkey(f):
    for a,b in zip(KEYS,KEYS[1:]):
        if a[0]<=f<=b[0]:
            u=inout((f-a[0])/max(b[0]-a[0],1)); return [a[i]+(b[i]-a[i])*u for i in range(1,5)]
    return list(KEYS[-1][1:])
def bump(f,a,d=26): return out3(ramp(f,a,a+10))*(1-ramp(f,a+d,a+d+10))
CHEERS=[AT['tell']['a']+56, AT['design']['b']-40, AT['files']['a']+60, AT['tasks']['a']+55, AT['approve']['a']+72,
        AT['install']['b']-34, AT['reef']['a']+52, E0+22]
WAVES=[AT['research']['a']+20, AT['routine']['a']+24, AT['apps']['a']+22, AT['bridge']['a']+40, AT['memory']['a']+20, E0+90]

def update(f):
    t=f/FPS
    cam.location=(math.sin(t*.45)*.14,-12+.3*math.sin(t*.3),math.sin(t*.37)*.1)
    for o,p,sp,ph in drift:
        z=(p.z+sp*t+7)%14-7; o.location=(p.x+math.sin(t*.8+ph)*.12,p.y,z)
    for root,ph in corals: root.rotation_euler=(0,math.sin(t*1.1+ph)*.05,0)
    for o,x,y,off,k in burst:
        near=[c for c in CUTS if abs(f-c)<=12]
        if near:
            u=(f-near[0]+12)/24
            o.hide_render=False; o.location=(x+math.sin(u*7+off*3)*.15,y,-7+15*clamp(u*k+off*.12))
        else: o.hide_render=True
    x,z,s,turn=lobkey(f)
    hop=sum(math.sin(math.pi*ramp(f,c,c+14))*.22 for c in CHEERS)
    R=rig['root']; R.location=(x,-.3,z+math.sin(t*2.3)*.07+hop); R.scale=(s,)*3
    R.rotation_euler=(0,math.sin(t*1.7)*.05,turn+math.sin(t*1.2)*.09)
    blink=max(0,1-abs((f%67)-3)/3)
    cheer=max(bump(f,c,22) for c in CHEERS)
    wave=(math.sin(t*9)*.35+.35)*max(bump(f,w,34) for w in WAVES)
    gape=.25+.25*math.sin(t*3.1)
    if 40<=f<80: gape=.5+.5*math.sin(t*14)
    if AT['install']['a']<=f<AT['install']['b']-40: gape=.5+.5*math.sin(t*16)   # typing along
    if f<AT['tell']['a']: look=(math.sin(t*2.6)*.35, math.sin(t*1.9)*.18)
    elif AT['build']['a']<=f<E0: look=(.3 if x<0 else -.3, -.28)
    else: look=(0,0)
    lob.pose(rig,wave=wave,open_=gape,blink=blink,look=look,cheer=cheer)
    rig['antL'].rotation_euler=(0,math.sin(t*2.7)*.11,0); rig['antR'].rotation_euler=(0,-math.sin(t*2.7+.8)*.11,0)
    rig['tail'].rotation_euler=(math.sin(t*2.1)*.12,0,math.sin(t*1.6)*.08)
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
    # recordings
    idx=next((i for i,sg in enumerate(SEGMENTS) if sg[0]<=f<sg[1]),None)
    show(screen,idx is not None)
    if idx is not None:
        a,b=SEGMENTS[idx][:2]
        path=os.path.abspath(f'screens/{f:04d}.jpg')
        wd,ht=size_of(aspect(path)); bezel_to(wd,ht); unit.hide_render=False; glassp.scale=(wd,ht,1)
        old=tx.image; tx.image=bpy.data.images.load(path)
        if old: bpy.data.images.remove(old)
        u=out3(ramp(f,a,a+12)); side=1 if idx%2==0 else -1
        screen.location=((1-u)*side*5.5, 0, -.1+math.sin(t*1.4)*.05)
        screen.rotation_euler=(0, 0, side*((1-u)*.9+.11-.17*ramp(f,a,b)))
        screen.scale=(.97,)*3
    # install terminal
    I=AT['install']; on=I['a']<=f<I['b']; show(term,on)
    if on:
        u=out3(ramp(f,I['a'],I['a']+14))
        term.location=((1-u)*5.5,0,.0+math.sin(t*1.4)*.05); term.rotation_euler=(0,0,(1-u)*.9+.08-.13*ramp(f,I['a'],I['b']))
        start=I['a']+12
        for ln,row in zip(LINES,rows):
            dur=max(10,int(len(ln)*.6)); n_=int(len(ln)*ramp(f,start,start+dur)); row.data.body=ln[:n_]; start+=dur+5
        if f<start: show(ready,False)
        else: ready.scale=(pop(f,start,10),)*3
    A=AT['approve']['a']+72; on=A<=f<AT['approve']['b']; show(okpill,on)
    if on: okpill.location=(-.2,-1.2,-1.75); okpill.scale=(pop(f,A,10),)*3; okpill.rotation_euler=(0,-.07,0)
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
