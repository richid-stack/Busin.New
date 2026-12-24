"""The OpenLobs film, 1080x1920. python ad.py -- <first> <step> [--still f,f,f] [--size WxH]"""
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
def coral(parent,x,y,z,sc,ci,depth=3):
    root=empty('coral',(x,y,z),parent); branch(Vector((0,0,0)),Vector((random.uniform(-.2,.2),0,.85*sc)),.14*sc,depth,cm[ci%6],root)
    corals.append((root,random.uniform(0,6.3)))
rock=mat('#0C2741',.8)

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
HEADS=[(sc['a']+(6 if sc['a']==0 else 10),sc['b']-10,headline(sc['head'],sc['sub']),3.55) for sc in SCENES if sc['head']]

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
    wd=min(4.5,2.85*asp); ht=wd/asp
    cz=2.35-ht/2
    r=None
    if m['rect']:
        x,y,w,h=m['rect']; r=(-wd/2+(x+w/2)*wd, cz+ht/2-(y+h/2)*ht, w*wd, h*ht)
    return wd,ht,cz,r
def zoom_slot(f):
    wd,ht,cz,r=place(f); return (0.0, cz-ht/2-.14-ZOOM_H/2, ZOOM_W, ZOOM_H)

def clamp(x): return max(0.,min(1.,x))
def ramp(f,a,b): return clamp((f-a)/(b-a))
def out3(x): return 1-(1-x)**3
def inout(x): return x*x*(3-2*x)
def back(x):
    c=1.9; x-=1; return 1+(c+1)*x**3+c*x**2
def pop(f,a,d=12): return max(back(ramp(f,a,a+d)),.001)
# ---------- the dive: stations, the pearl, the lobster and the camera (appended to the base scene) ----------
GAP=13.0
pearl_m=mat('#FF8A5C',.12,emit=1.7,coat=1); gold=mat('#FFC857',.25,emit=.45,coat=.6); cream=mat('#FFF3DC',.45,emit=.25)
brown=mat('#7A3E1D',.5,emit=.1); coralm=mat('#FF6B5E',.3,emit=.35); white_m=mat('#F6FBFF',.3,emit=.45)
green=mat('#22D67B',.3,emit=.7); blue=mat('#2E8BFF',.25,emit=.8); teal=mat('#19C3B1',.3,emit=.4); violet=mat('#7B5CFF',.3,emit=.45)
red=mat('#FF3B47',.3,emit=.9); grey=mat('#7E93AC',.35,emit=.1); steel=mat('#BFD0E4',.2,emit=.15,coat=.8); wood=mat('#8A4B23',.55,emit=.08)
trail_m=flat('#FFC9A8',2.0); screen_m=mat('#0A1524',.25,coat=.8)
PAL=[coralm,gold,teal,violet,blue,green]

def cyl(r,d,m,loc,parent,seg=40):     # a coin or a disc facing the camera
    return rbox(r*2,r*2,d,r*.999,m,loc,parent)
def poly(pts,d,m,parent,loc=(0,0,0)):  # a flat shape in the x-z plane, with depth
    n=len(pts); V=[(x,-d/2,z) for x,z in pts]+[(x,d/2,z) for x,z in pts]
    F=[list(range(n)),list(range(2*n-1,n-1,-1))]+[[i,i+n,(i+1)%n+n,(i+1)%n] for i in range(n)]
    me=bpy.data.meshes.new('pg'); me.from_pydata(V,[],F); me.materials.append(m)
    o=link(bpy.data.objects.new('pg',me),parent); o.location=loc
    b=o.modifiers.new('b','BEVEL'); b.width=.025; b.segments=2; b.limit_method='ANGLE'
    return o
def wire(pts,r,m,parent,cyclic=False):
    c=bpy.data.curves.new('w','CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=4; c.use_fill_caps=True
    s=c.splines.new('POLY'); s.points.add(len(pts)-1); s.use_cyclic_u=cyclic
    for p,q in zip(s.points,pts): p.co=(q[0],q[1],q[2],1)
    c.materials.append(m); return link(bpy.data.objects.new('w',c),parent)
def circle(r,n=48,rz=None,a0=0,a1=6.2832):
    return [(r*math.cos(a0+(a1-a0)*i/(n-1)),0,(rz or r)*math.sin(a0+(a1-a0)*i/(n-1))) for i in range(n)]
def picimg(path,w,h,loc,parent,alpha=False):
    m=bpy.data.materials.new('pic'); m.use_nodes=True; n=m.node_tree
    tx=n.nodes.new('ShaderNodeTexImage'); tx.image=bpy.data.images.load(os.path.abspath(path))
    em=n.nodes.new('ShaderNodeEmission'); n.links.new(tx.outputs[0],em.inputs['Color']); out=n.nodes['Material Output'].inputs[0]
    if alpha:
        mx=n.nodes.new('ShaderNodeMixShader'); tr=n.nodes.new('ShaderNodeBsdfTransparent')
        n.links.new(tx.outputs[1],mx.inputs[0]); n.links.new(tr.outputs[0],mx.inputs[1]); n.links.new(em.outputs[0],mx.inputs[2]); n.links.new(mx.outputs[0],out)
    else: n.links.new(em.outputs[0],out)
    bpy.ops.mesh.primitive_plane_add(size=1); p=bpy.context.object; p.parent=parent; p.location=loc
    p.rotation_euler=(math.pi/2,0,0); p.scale=(w,h,1); p.data.materials.clear(); p.data.materials.append(m); return p
def V3(x,z,y=0): return Vector((x,y,z))
def fly(o,home,l,at,src,d=16):        # arrive from somewhere else, with a little overshoot
    u=back(ramp(l,at,at+d)); o.location=Vector(src).lerp(Vector(home),u); show(o,l>=at)
def grow(o,l,at,d=12):
    show(o,l>=at); o.scale=(pop(l,at,d),)*3
def group(parent,loc=(0,0,0)): return empty('g',loc,parent)

STATION={}   # name -> (root, animate(local frame, time), pearl path [(local frame, x, z, arc)])
def station(fn):
    i=STATIONS.index(fn.__name__); root=empty('st_'+fn.__name__,(0,0,-GAP*(i+1)))
    for side in (-1,1):   # coral on both walls of the drop
        coral(root,side*random.uniform(3.0,3.6),random.uniform(3,5),random.uniform(-6.6,-5.4),random.uniform(1.0,1.5),i+side)
        coral(root,side*random.uniform(3.6,4.4),random.uniform(6,8),random.uniform(-1.5,1.5),random.uniform(.8,1.1),i+side+2,2)
    anim,path=fn(root)
    STATION[fn.__name__]=(root,anim,path); return fn

@station
def web(g):
    s=group(g,(.15,0,-.35)); parts=[]
    def P(o,at,src): parts.append((o,o.location.copy(),at,src))
    P(rbox(3.6,2.6,.6,.08,cream,(0,.3,0),s),6,(0,.3,-7))
    for i in range(8):
        o=rbox(.44,.55,.18,.1,coralm if i%2==0 else white_m,(-1.58+i*.45,-.15,1.05),s); o.rotation_euler=(-.55,0,0); P(o,14+i*2,(-1.58+i*.45,-1,5))
    sign=group(s,(0,-.14,1.62)); rbox(3.1,.5,.16,.12,brown,(0,0,0),sign); text('Akosua’s Bakery',.29,white,(0,-.11,0),sign); P(sign,30,(0,-.14,6))
    for x,pic,at,sx in ((-.85,'sourdough',34,-6),(.85,'croissant',40,6)):
        w_=group(s,(x,-.06,.12)); rbox(1.5,1.12,.1,.06,brown,(0,.05,0),w_); picimg(HERE+f'/bread/{pic}.jpg',1.36,1.0,(0,-.02,0),w_); P(w_,at,(sx,-.5,.12))
    b=group(s,(0,-.12,-.85)); rbox(1.5,.42,.12,.2,green,(0,0,0),b); text('Order for tomorrow',.14,white,(0,-.09,0),b); P(b,46,(0,-2,-5))
    bits=[]
    for i in range(16):
        o=rbox(.2,.2,.14,.04,PAL[i%6],(0,-.4,0),g); a=i*6.283/16
        bits.append((o,V3(2.5*math.cos(a),2.3*math.sin(a)-.35,-.4),i))
    def anim(l,t):
        for o,home,at,src in parts: fly(o,home,l,at,src)
        sign.rotation_euler=(0,.09*math.sin((l-40)*.6)*max(0,1-(l-40)/26) if l>=40 else 0,0)
        for o,dst,i in bits:
            u=out3(ramp(l,48,66)); show(o,l>=48); o.location=V3(0,-.35,-.4).lerp(dst,u); o.rotation_euler=(t*3+i,t*2,i)
    return anim,[(4,0,3.0,0),(20,-2.0,1.0,.5),(40,0,1.55,1.4),(52,0,1.95,.2),(64,2.1,.4,.9)]

@station
def sums(g):
    a=group(g,(-.55,-.1,1.55)); rbox(3.0,.78,.14,.3,white_m,(0,0,0),a); text('12 chairs × GHS 350',.24,ink,(0,-.1,0),a)
    b=group(g,(.6,-.2,.55)); rbox(2.7,.78,.14,.3,coralm,(0,0,0),b); text('+ GHS 120 delivery',.23,white,(0,-.1,0),b)
    tot=group(g,(0,-.3,-.55)); rbox(3.9,1.05,.18,.42,screen_m,(0,0,0),tot); num=text('GHS 0',.55,white,(0,-.13,0),tot)
    coins=[]
    for k,(x,n_) in enumerate(((-1.6,3),(-.8,5),(0,4),(.8,7),(1.6,9))):
        for j in range(n_):
            c=group(g,(x,-.3,-2.55+j*.16)); rbox(.66,.14,.6,.069,gold,(0,0,0),c); coins.append((c,c.location.copy(),18+k*5+j*3))
    def anim(l,t):
        fly(a,(-.55,-.1,1.55),l,4,(-7,-.1,1.55)); fly(b,(.6,-.2,.55),l,13,(7,-.2,.55))
        grow(tot,l,20)
        v=int(round(4320*out3(ramp(l,24,60))/10)*10); num.data.body=f'GHS {v:,}'
        if l>=60: tot.scale=(1+.14*math.sin(math.pi*ramp(l,60,70)),)*3
        for c,home,at in coins: fly(c,home,l,at,(home.x,home.y,home.z+1.1),12)
    return anim,[(4,-2.2,2.6,0),(14,-1.6,2.1,.3),(26,1.7,1.1,.6),(40,-2.1,.1,.5),(60,1.9,-1.3,1.2),(68,1.6,-.95,.4)]

@station
def chart(g):
    months=['Jan','Feb','Mar','Apr','May','Jun']; vals=[12,15,14,19,23,27]; bars=[]
    rbox(4.6,.14,.8,.06,screen_m,(0,0,-2.15),g)
    for i,(m_,v) in enumerate(zip(months,vals)):
        x=-1.85+i*.74; h=v*.125
        o=rbox(.56,h,.56,.09,PAL[(i+2)%6],(x,0,-2.08+h/2),g); n_=text(str(v),.24,white,(x,-.35,-2.08+h+.3),g)
        text(m_,.17,sky,(x,-.45,-2.4),g,FM); bars.append((o,n_,x,h,6+i*8))
    line=[(-1.85+i*.74,-.45,-2.08+v*.125+.72) for i,v in enumerate(vals)]
    segs=[wire([line[i],line[i+1]],.04,white_m,g) for i in range(5)]
    def anim(l,t):
        for i,(o,n_,x,h,at) in enumerate(bars):
            u=max(back(ramp(l,at,at+12)),.02); o.scale=(1,1,u); o.location.z=-2.08+h*u/2; show(o,l>=at); grow(n_,l,at+8)
        for i,s_ in enumerate(segs): show(s_,l>=bars[i+1][4]+8)
    top=lambda i:-2.08+vals[i]*.125+.95
    return anim,[(6,-2.5,1.5,0)]+[(14+i*8,-1.85+i*.74,top(i),.55) for i in range(6)]+[(68,2.05,2.35,.3)]

@station
def deck(g):
    bank=group(g,(0,.5,-1.7))
    rbox(3.5,.28,.7,.06,cream,(0,0,-.95),bank)
    for i in range(5): rbox(.3,1.3,.3,.12,white_m,(-1.4+i*.7,0,-.16),bank)
    rbox(3.4,.24,.6,.05,cream,(0,0,.6),bank); poly([(-1.85,.72),(1.85,.72),(0,1.6)],.55,coralm,bank); text('BANK',.3,white,(0,-.32,1.0),bank)
    heads=['A second\noven','Orders\n120 to 190','Best seller:\nsugar bread','Two shops:\nOsu, Labone','GHS 60,000\nloan','GHS 2,750\nfor 24 months']
    homes=[(-1.5,1.75),(0,1.9),(1.5,1.75),(-1.5,.2),(0,.3),(1.5,.2)]; cards=[]
    for i,(h,(x,z)) in enumerate(zip(heads,homes)):
        c=group(g,(x,-.15,z)); rbox(1.3,1.34,.08,.09,white_m,(0,0,0),c); rbox(1.3,.26,.1,.09,PAL[i],(0,0,.54),c)
        text(h,.155,ink,(0,-.09,.08),c)
        for k in range(2): rbox(.85-.2*k,.06,.02,.028,teal,(-.08*k,-.06,-.3-k*.17),c)
        cards.append((c,V3(x,z,-.15),12+i*4,i))
    def anim(l,t):
        fly(bank,(0,.5,-1.7),l,2,(0,.5,-7))
        for c,home,at,i in cards:
            u=back(ramp(l,at,at+14)); v=inout(ramp(l,54+i*2,66+i*2))
            p=V3(0,2.5,-.3).lerp(home,u).lerp(V3(0,-1.8,.2),v)
            c.location=p; c.scale=(max(u*(1-.93*v),.01),)*3; c.rotation_euler=(0,(1-u)*6+(home.x*.05)+v*3,0); show(c,at<=l<66+i*2)
        bank.scale=(1+.07*math.sin(math.pi*ramp(l,66,76)),)*3
    return anim,[(4,0,3.0,0),(12,0,2.5,.1),(30,-2.2,1.0,.6),(46,2.2,.9,1.0),(58,0,-.25,1.3),(70,0,-1.75,.1)]

@station
def apps(g):
    names=['google-gmail','google-calendar','google-drive','slack-icon','notion-icon','github-icon']
    cz=-.3; tiles=[]
    for i,n_ in enumerate(names):
        t_=group(g); rbox(.92,.92,.2,.23,white_m,(0,0,0),t_); picimg(HERE+f'/{n_}.png',.56,.56,(0,-.13,0),t_,True)
        tiles.append((t_,i,wire([(0,.1,cz),(0,.1,cz+1)],.022,trail_m,g)))
    core=group(g,(0,.05,cz)); cyl(.85,.2,screen_m,(0,0,0),core); wire(circle(.95),.035,coralm,core,True); text('OpenLobs',.27,white,(0,-.13,0),core)
    orbit=wire(circle(1.85,72,1.95),.012,grey,g,True); orbit.location=(0,.2,cz)
    def anim(l,t):
        grow(core,l,4)
        spin=max(l-10,0)*.012
        for t_,i,beam in tiles:
            a=math.pi/2-i*6.283/6-spin; p=V3(1.85*math.cos(a),cz+1.95*math.sin(a),-.2)
            grow(t_,l,8+i*5); t_.location=p; t_.rotation_euler=(0,0,-p.x*.14)
            lit=14+i*9
            if l>=lit: t_.scale=(1+.22*math.sin(math.pi*ramp(l,lit,lit+10)),)*3
            sp=beam.data.splines[0]; u=out3(ramp(l,lit,lit+8))
            q0=V3(p.x*.5,cz+(p.z-cz)*.5,.1); q1=V3(p.x*.73,cz+(p.z-cz)*.73,.1)
            sp.points[0].co=(*q0,1); sp.points[1].co=(*q0.lerp(q1,max(u,.01)),1); show(beam,l>=lit)
    ringp=[(14+i*9,2.05*math.cos(math.pi/2-i*1.047-(4+i*9)*.012),cz+2.15*math.sin(math.pi/2-i*1.047-(4+i*9)*.012),.15) for i in range(6)]
    return anim,[(4,0,3.1,0)]+ringp+[(68,0,cz+1.2,.3)]

TAP_L=50
@station
def approve(g):
    for x in (-1.9,1.9):
        rbox(.5,4.0,.5,.15,coralm,(x,.2,-.2),g); ico(.34,(x,.2,1.95),gold,g)
    bars=[rbox(.2,3.0,.2,.09,teal,(-1.35+i*.54,.3,-.6),g) for i in range(6)]
    rail=rbox(3.4,.2,.26,.09,gold,(0,.25,.3),g)
    c=group(g,(0,-.4,1.15)); rbox(3.3,1.2,.16,.22,white_m,(0,0,0),c); picimg(HERE+'/google-calendar.png',.5,.5,(-1.2,-.11,.12),c,True)
    text('Stock count',.29,ink,(-.8,-.11,.22),c,FB,'LEFT'); text('Friday 10:00, the whole team',.15,ink,(-.8,-.11,-.14),c,FM,'LEFT')
    btn=group(g,(-.75,-.8,-2.4)); rbox(1.9,.68,.26,.3,green,(0,0,0),btn); text('Approve',.32,white,(0,-.16,0),btn)
    sent=group(g,(0,-.7,.2)); rbox(2.4,.6,.14,.29,green,(0,0,0),sent); text('Invites sent',.27,white,(0,-.1,0),sent)
    conf=[(rbox(.13,.13,.06,.02,PAL[i%6],(0,-.6,0),g),random.uniform(-2.6,2.6),random.uniform(-.5,3.0),random.random()*6) for i in range(36)]
    def anim(l,t):
        fly(c,(0,-.4,1.15),l,6,(0,-.4,5)); grow(btn,l,14)
        press=math.sin(math.pi*ramp(l,TAP_L-3,TAP_L+6)); btn.scale=(btn.scale.x*(1-.18*press),)*3
        o_=inout(ramp(l,TAP_L+3,TAP_L+16))
        for i,b_ in enumerate(bars): b_.location.z=-.6-o_*3.6
        rail.location.z=.3-o_*3.6
        c.location.z+=o_*.25+.05*math.sin(t*2)
        grow(sent,l,TAP_L+8)
        for o,x,z,ph in conf:
            u=out3(ramp(l,TAP_L+4,TAP_L+22)); show(o,l>=TAP_L+4); o.location=V3(x*u,-1.2+(z+1.2)*u-ramp(l,TAP_L+22,TAP_L+50)*.8,-.6); o.rotation_euler=(t*4+ph,t*3,ph)
    return anim,[(4,-2.9,-1.4,0),(20,-.5,-1.45,.8),(TAP_L,-.35,-1.45,.0),(TAP_L+6,-.1,-1.5,.6),(TAP_L+18,0,-.55,.5),(68,2.3,-.3,.5)]

def gear(r,teeth,m,parent,loc):
    pts=[]
    for i in range(teeth):
        a=i*6.283/teeth; w=6.283/teeth
        for da,rr in ((0,r*.82),(.18,r),(.45,r),(.62,r*.82)):
            pts.append((rr*math.cos(a+da*w),rr*math.sin(a+da*w)))
    e=group(parent,loc); poly(pts,.22,m,e); cyl(r*.34,.3,screen_m,(0,-.03,0),e); return e

@station
def routine(g):
    steps=[('Every Monday',-.7,1.6,gold),('Read the page',.75,.45,teal),('Write the brief',-.75,-.75,violet),('Email it to me',.6,-1.95,coralm)]
    nodes=[]
    for i,(n_,x,z,m_) in enumerate(steps):
        e=group(g,(x,-.15,z)); rbox(2.3,.62,.2,.3,white_m,(0,0,0),e); cyl(.2,.24,m_,(-.86,-.04,0),e); text(n_,.2,ink,(.18,-.13,0),e)
        nodes.append((e,V3(x,z,-.15),6+i*7))
    ramps=[wire([(steps[i][1],.25,steps[i][2]-.3),((steps[i][1]+steps[i+1][1])/2,.25,(steps[i][2]+steps[i+1][2])/2),(steps[i+1][1],.25,steps[i+1][2]+.3)],.05,steel,g) for i in range(3)]
    g1=gear(.8,12,grey,g,(1.75,.55,1.75)); g2=gear(.55,9,gold,g,(-1.9,.55,.2)); g3=gear(.7,11,blue,g,(1.8,.55,-.95))
    def anim(l,t):
        for e,home,at in nodes: fly(e,home,l,at,(home.x*5,home.y,home.z))
        for i,(e,home,at) in enumerate(nodes):
            hit=26+i*13
            if l>=hit: e.scale=(1+.2*math.sin(math.pi*ramp(l,hit,hit+9)),)*3
            else: e.scale=(1,1,1)
        for i,r_ in enumerate(ramps): show(r_,l>=14+i*7)
        g1.rotation_euler=(0,t*1.3,0); g2.rotation_euler=(0,-t*1.9,0); g3.rotation_euler=(0,t*1.6,0)
    return anim,[(4,-2.4,3.0,0),(26,-.7,2.05,.5),(39,.75,.9,.7),(52,-.75,-.3,.7),(65,.6,-1.5,.7)]

@station
def checks(g):
    def hoop(z,x,label,sub,at):
        h=group(g,(x,0,z)); ringo=wire(circle(1.0,56,.34),.085,grey,h,True); good=wire(circle(1.0,56,.34),.095,green if sub=='Passed' else red,h,True)
        tag_=group(g,(-x*1.3,-.3,z+.45)); rbox(2.35,.82,.14,.3,white_m,(0,0,0),tag_); text(label,.17,ink,(0,-.1,.14),tag_)
        rbox(.95,.28,.1,.13,green if sub=='Passed' else red,(0,-.08,-.19),tag_); text(sub,.15,white,(0,-.17,-.19),tag_)
        return (h,ringo,good,tag_,at)
    hs=[hoop(1.4,-.75,'Fits a phone screen','Passed',24),hoop(-.15,.75,'Prices are shown','Passed',42),hoop(-1.75,-.75,'Buy button visible','Failed',60)]
    def anim(l,t):
        for i,(h,ringo,good,tag_,at) in enumerate(hs):
            grow(h,l,4+i*5)
            if l>=4+i*5: show(ringo,l<at); show(good,l>=at)
            if l>=at: h.scale=(1+.18*math.sin(math.pi*ramp(l,at,at+9)),)*3
            grow(tag_,l,at+1)
            if i==2 and l>=at: h.location.x=-.75+.14*math.sin((l-at)*1.7)*max(0,1-(l-at)/14)
    return anim,[(4,-.75,3.1,0),(16,-.75,2.3,.1),(24,-.75,1.4,.1),(42,.75,-.15,.8),(60,-.75,-1.75,.8),(68,-.75,-2.45,.1)]

LINES=['git clone …/richid-stack/Busin.New','npm install','add your model key to .env','gcloud auth application-default login','npm run dev']
@station
def computer(g):
    rbox(4.7,.22,1.7,.1,steel,(0,-.2,-1.75),g); rbox(1.0,.05,.2,.02,grey,(0,-1.06,-1.68),g)
    lid=group(g,(0,.3,-1.62)); rbox(4.35,2.9,.14,.14,steel,(0,0,1.45),lid); rbox(4.1,2.65,.04,.08,screen_m,(0,-.09,1.45),lid)
    rows=[]
    for i,ln in enumerate(LINES):
        z=2.45-i*.4
        rows.append((text('$',.19,flat('#28C840'),(-1.9,-.13,z),lid,FB,'LEFT'),text('',.17,white,(-1.65,-.13,z),lid,FM,'LEFT')))
    rdy=group(lid,(0,-.14,.4)); rbox(3.2,.44,.08,.21,green,(0,0,0),rdy); text('OpenLobs is on localhost:3000',.18,white,(0,-.07,0),rdy)
    def anim(l,t):
        fly(lid,(0,.3,-1.62),l,0,(0,.3,-6),10)
        lid.rotation_euler=(math.pi/2*(1-inout(ramp(l,8,22))),0,0)
        s_=18
        for (d_,row),ln in zip(rows,LINES):
            dur=max(5,int(len(ln)*.2)); show(d_,l>=s_); show(row,l>=s_); row.data.body=ln[:int(len(ln)*ramp(l,s_,s_+dur))]; s_+=dur+2
        grow(rdy,l,58)
    return anim,[(4,2.6,2.8,0),(18,2.3,1.6,.3),(58,2.3,.2,.2),(68,0,-1.2,.9)]

@station
def memory(g):
    rbox(3.0,1.35,1.1,.14,wood,(0,.1,-1.75),g)
    for x in (-1.15,1.15): rbox(.22,1.38,1.16,.05,gold,(x,.1,-1.75),g)
    lid=group(g,(0,.65,-1.05)); rbox(3.1,.42,1.14,.18,wood,(0,-.55,.14),lid)
    for x in (-1.15,1.15): rbox(.22,.45,1.2,.05,gold,(x,-.55,.14),lid)
    rbox(2.75,.03,.86,.012,screen_m,(0,.1,-1.065),g); rbox(2.75,.03,.86,.012,screen_m,(0,-.55,-.09),lid)
    notes=[]
    for i,(n_,x,z) in enumerate((('I run a furniture shop',-.55,1.75),('Invoices go out in cedis',.5,.95),('Keep replies short',-.35,.15))):
        e=group(g,(x,-.3,z)); rbox(3.0,.62,.1,.14,[white_m,cream,white_m][i],(0,0,0),e); text(n_,.2,ink,(0,-.07,0),e); notes.append((e,V3(x,z,-.3),6+i*9,i))
    lock=group(g,(0,-.55,-1.35)); rbox(.62,.52,.2,.12,gold,(0,0,0),lock); wire(circle(.2,20,.26,0,3.1416),.055,steel,lock).location=(0,0,.24); cyl(.08,.1,screen_m,(0,-.1,0),lock)
    def anim(l,t):
        o_=inout(ramp(l,4,16))*(1-inout(ramp(l,48,58))); lid.rotation_euler=(-1.85*o_,0,0)
        for e,home,at,i in notes:
            u=back(ramp(l,at,at+12)); v=inout(ramp(l,34+i*4,48+i*3))
            p=V3(home.x+(-6 if i%2==0 else 6)*(1-u),home.z,-.3).lerp(V3(0,-1.5,.1),v)
            e.location=p; e.scale=(1-.75*v,)*3; e.rotation_euler=(0,v*(.6 if i%2 else -.6),0); show(e,at<=l<50+i*3)
        grow(lock,l,58,10)
    return anim,[(4,2.3,2.9,0),(20,2.2,1.5,.3),(34,-2.1,.5,1.2),(50,0,-.2,.9),(62,0,-.65,.4),(68,1.9,-.4,.4)]

@station
def keys(g):
    box=group(g,(.95,0,-.9)); rbox(1.9,1.7,.7,.2,violet,(0,.1,0),box)
    shack=wire(circle(.55,28,.7,0,3.1416),.13,steel,box); shack.location=(0,.1,.82)
    cyl(.27,.12,screen_m,(-.3,-.28,0),box); rbox(.14,.36,.12,.05,screen_m,(-.3,-.28,-.26),box)
    key=group(g,(-.8,-.5,-.9)); wire(circle(.45,36),.13,gold,key,True).location=(-.95,0,0); rbox(1.2,.2,.2,.09,gold,(.02,0,0),key)
    for x,h in ((.4,.34),(.62,.24)): rbox(.13,h,.16,.04,gold,(x,0,-h/2),key)
    chips=[]
    for i,n_ in enumerate(('OpenAI','Anthropic','Google','Groq','Mistral','DeepSeek')):
        e=group(g); rbox(1.45,.5,.12,.24,white_m,(0,0,0),e); text(n_,.21,ink,(0,-.08,0),e)
        x,z=[(-1.35,1.85),(.2,2.05),(1.5,1.4),(-1.45,.8),(-.15,1.05),(-1.3,-2.3)][i]; chips.append((e,V3(x,z,-.4),i))
    def anim(l,t):
        grow(box,l,2)
        u=inout(ramp(l,8,26)); key.location=V3(-5,-.9,-.5).lerp(V3(.03,-.9,-.5),u)
        key.rotation_euler=(inout(ramp(l,28,36))*math.pi,0,0); show(key,l>=8)
        shack.location.z=.82+inout(ramp(l,36,44))*.4
        for e,home,i in chips:
            v=back(ramp(l,40+i*3,54+i*3)); show(e,l>=40+i*3); e.location=V3(.95,-.9,-.2).lerp(home,v); e.scale=(max(v,.01),)*3; e.rotation_euler=(0,.07*math.sin(t*2+i),0)
    return anim,[(4,-2.4,2.8,0),(18,-2.2,.6,.3),(36,-.6,.2,.6),(46,.95,.55,.5),(62,2.3,.3,.8),(68,2.0,-.4,.2)]

@station
def reef(g):
    for k,(x,y,sc) in enumerate([(-2.0,.8,1.25),(-1.0,2.2,1.0),(.2,3.2,1.3),(1.2,1.6,.9),(2.1,.9,1.15),(-2.8,3.0,1.4),(2.9,3.5,1.3)]):
        coral(g,x,y,-3.3,sc,k)
    pearls=[]
    for i in range(34):
        o=ico(random.uniform(.06,.12),(random.uniform(-2.5,2.5),random.uniform(-.3,1.5),random.uniform(-2.4,1.0)),pearl_m,g,2); pearls.append((o,16+i,o.location.z,i))
    cards=[]
    for i,(n_,w_) in enumerate((('Agents',-1.35),('Projects',1.3),('Workflows',0))):
        e=group(g,(w_,-.4,[1.0,1.35,2.15][i])); rbox(1.9,.7,.14,.24,white_m,(0,0,0),e); cyl(.17,.18,PAL[i],(-.62,-.04,0),e); text(n_,.22,ink,(.2,-.1,0),e); cards.append((e,e.location.copy(),20+i*9))
    def anim(l,t):
        for o,at,z,i in pearls: grow(o,l,at,8); o.location.z=z+.08*math.sin(t*2+i)
        for e,home,at in cards: fly(e,home,l,at,(home.x,home.y,-4))
    return anim,[(4,0,3.0,0),(18,0,-.2,.2),(32,-1.3,.4,1.0),(46,1.3,.6,1.2),(60,0,1.55,1.0),(68,0,.3,.3)]

bottom=empty('bottom',(0,0,-GAP*(len(STATIONS)+1)))
for k,(x,y,sc) in enumerate([(-2.5,.8,1.0),(-1.5,4,.9),(-3.5,5,1.4),(2.4,1.2,1.05),(1.4,4.5,.9),(3.6,6,1.5),(-.6,8,1.1),(1,10,1.0)]):
    coral(bottom,x,y,-4.9-y*.3,sc,k)
for i in range(24):
    y=random.uniform(0,10); o=ico(random.uniform(.25,.7),(random.uniform(-4.5,4.5),y,-5.3-y*.3),rock,bottom); o.scale.z=.5

# ---------- camera depth ----------
view=empty('view')
ZS=[(0,0.0)]+[(s['a'],-GAP*(i+1)) for i,s in enumerate(SCENES[2:])]
def camz(f):
    z=0.0
    for (a,zz),(pa,pz) in zip(ZS[1:],ZS):
        if f>=a-11: z=pz+(zz-pz)*inout(ramp(f,a-11,a+9))
    return z

# ---------- the pearl's journey ----------
T0=AT['tell']['a']; E0=AT['end']['a']
KP=[(T0+68,Vector((1.62,-.8,.58)),0),(AT['tell']['b']-16,Vector((0,-.8,1.0)),.5),(AT['tell']['b']-4,Vector((0,-.8,-2.2)),0)]
for i,n_ in enumerate(STATIONS):
    sc=AT[n_]; z0=-GAP*(i+1); side=sc['side'] or 1
    for l,x,z,arc in STATION[n_][2]: KP.append((sc['a']+l,Vector((x,-.85,z+z0)),arc))
    KP.append((sc['a']+FOOT+14,Vector((side*1.9,-.7,z0-3.5)),.5)); KP.append((sc['b']-12,Vector((side*1.9,-.7,z0-3.5)),0))
ZE=-GAP*(len(STATIONS)+1)
KP+=[(E0+16,Vector((0,-.8,ZE+3.3)),0),(E0+44,Vector((0,-.8,ZE+2.75)),.9),(TOTAL,Vector((0,-.8,ZE+2.75)),0)]
def pearl_pos(f):
    if f<KP[0][0]: return None
    for (fa,a,_),(fb,b,arc) in zip(KP,KP[1:]):
        if fa<=f<=fb:
            u=(f-fa)/max(fb-fa,1); v=inout(u) if arc==0 else u
            p=a.lerp(b,v); p.z+=arc*math.sin(math.pi*u)
            if (a-b).length<.01: p.z+=abs(math.sin((f-fa)/9))*.42
            return p
    return KP[-1][1].copy()
pearl=empty('pearl'); ico(.2,(0,0,0),pearl_m,pearl,4); wire(circle(.29,32),.012,trail_m,pearl,True)
trail=wire([(0,0,0)]*18,.075,trail_m,None)
def draw_pearl(f):
    p=pearl_pos(f); show(pearl,p is not None); trail.hide_render=p is None
    if p is None: return
    pearl.location=p; pearl.scale=(pop(f,KP[0][0],10),)*3
    sp=trail.data.splines[0]
    for k,pt in enumerate(sp.points):
        q=pearl_pos(f-k*.75) or p; pt.co=(q.x,q.y+.02,q.z,1); pt.radius=max(0,1-k/17)*.85

# ---------- lobster ----------
def clamp4(v): return max(-.4,min(.4,v))
KEYS=[(0,0,-3.1,.7,0),(T0,0,-3.1,.7,0),(T0+24,0,-2.35,.95,0),(AT['tell']['b']-12,0,-2.35,.95,0)]
for n_ in STATIONS:
    sc=AT[n_]; x=sc['side']*1.2; p_=(x,-3.74,.54,-.2*sc['side'])
    KEYS+=[(sc['a']+10,)+p_,(sc['b']-10,)+p_]
KEYS+=[(E0+24,0,.95,1.05,0),(TOTAL,0,.95,1.09,0)]
def lobkey(f):
    for a,b in zip(KEYS,KEYS[1:]):
        if a[0]<=f<=b[0]:
            u=inout((f-a[0])/max(b[0]-a[0],1)); return [a[i]+(b[i]-a[i])*u for i in range(1,5)]
    return list(KEYS[-1][1:])
IDLE={'L':((-1.18,-.25,-.02),.18,'relax'),'R':((1.18,-.25,-.02),-.18,'relax')}
def H(x,z,roll,g,y=-.3): return ((x,y,z),roll,g)
EV=[]
def ev(a,b,L=None,R=None,**kw): EV.append((int(a),int(b),{'L':L,'R':R},kw))
def one(sc,a,b,x,z,roll,g,y=-.3,**kw):
    s='L' if sc['side']>0 else 'R'; m=-1 if s=='L' else 1
    ev(a,b,**{s:H(m*x,z,-m*roll,g,y)},**kw)
def both(a,b,x,z,roll,g,y=-.3,**kw): ev(a,b,H(-x,z,roll,g,y),H(x,z,-roll,g,y),**kw)
def point(sc,a,b,**kw): one(sc,a,b,1.12,1.2,.55,'point',-.45,**kw)
def thumb(sc,a,b,**kw): one(sc,a,b,1.22,.35,.05,'thumb',**kw)
def clap(a,b,**kw): both(a,b,.62,-.1,.5,'open',-.75,clap=True,**kw)
def typing(a,b,**kw): both(a,b,.62,-.28,.25,'relax',-.8,wiggle=1.0,pitch=.55,**kw)
def surprise(a,b,**kw): both(a,b,1.15,.55,-.12,'open',mouth='open',brow=1.0,**kw)
ev(0,14,R=H(1.25,.75,.3,'open'),wave=True,mouth='open')
both(14,T0,.98,.12,.2,'open',-.55,mouth='o',brow=1.0)
typing(T0+29,T0+60)
ev(T0+61,T0+78,R=((1.55,-.6,2.55),-.15,'point'),mouth='o',brow=.6)
thumb(dict(side=-1),T0+79,AT['tell']['b']-8,mouth='open',say='On it!')
def at(n_): sc=AT[n_]; return sc,sc['a'],sc['b'],sc['a']+FOOT
s,a,b,F_=at('web'); surprise(a+40,a+F_-a-6+a-a,mouth='open') if False else surprise(a+34,a+64,say='Ta-da!'); point(s,F_+20,b-34); thumb(s,b-32,b-10,mouth='open')
s,a,b,F_=at('sums'); point(s,a+12,a+52,sweep=True,say='Counting…'); surprise(a+58,a+70,say='4,320!'); point(s,F_+20,b-30); thumb(s,b-28,b-10,say='Done.',mouth='open')
s,a,b,F_=at('chart'); point(s,a+12,a+54,sweep=True); surprise(a+56,a+70,say='Up we go!'); point(s,F_+20,b-10)
s,a,b,F_=at('deck'); surprise(a+20,a+50,say='Six slides!'); clap(a+68,a+F_-a+14,say='To the bank!',mouth='open'); point(s,F_+24,b-10)
s,a,b,F_=at('apps'); one(s,a+14,a+F_-a-6,1.2,.7,.3,'open',wave=True,mouth='open'); point(s,F_+20,b-34); thumb(s,b-32,b-10,say='Your apps.')
s,a,b,F_=at('approve'); TAP=a+TAP_L
both(a+12,a+34,.9,-.05,.6,'open',-.55,mouth='o',brow=1.0,say='Your OK?')
ev(TAP-13,TAP+7,L=((-3.6,-2.3,2.05),-.1,'point'),mouth='o',brow=.5,tap=TAP)
thumb(s,TAP+10,F_+8,mouth='open',say='Sent!'); point(s,F_+24,b-10)
s,a,b,F_=at('routine'); point(s,a+14,a+66,sweep=True,say='Every Monday.'); point(s,F_+20,b-10)
s,a,b,F_=at('checks'); thumb(s,a+28,a+48,say='Passed.',mouth='open'); one(s,a+62,F_+10,.95,.05,.7,'ok',-.6,brow=-.8,mouth='o',say='One failed.'); point(s,F_+24,b-10)
s,a,b,F_=at('computer'); typing(a+18,a+56,say='git clone…'); clap(a+60,F_+8,say='Running!',mouth='open'); point(s,F_+22,b-52); one(s,b-48,b-10,1.2,.3,.1,'ok',say='Only what you tick.')
s,a,b,F_=at('memory'); one(s,a+18,a+56,.98,.72,.75,'point',-.75,brow=.5,say='Noted.'); surprise(a+58,a+68); point(s,F_+20,b-10)
s,a,b,F_=at('keys'); one(s,a+38,F_,1.2,.35,.1,'ok',mouth='open',say='Your keys.'); point(s,F_+20,b-10)
s,a,b,F_=at('reef'); one(s,a+18,a+60,1.25,.75,.3,'open',wave=True,mouth='open',say='Share it!'); point(s,F_+20,b-10)
ev(E0+22,E0+66,R=H(1.25,.7,.3,'open'),wave=True,mouth='open')
both(E0+74,TOTAL+20,1.2,.3,0,'thumb',mouth='open',brow=.6,wink=(E0+90,E0+102))

bubbles_={}
def bubble(t):
    if t not in bubbles_:
        g=empty('say',parent=view); w=max(.9,len(t)*.11+.4)
        rbox(w,.5,.1,.24,card_m,parent=g); text(t,.2,ink,(0,-.07,0),g); bubbles_[t]=g
    return bubbles_[t]
SAYS=[(a,b,bubble(kw['say'])) for a,b,_,kw in EV if 'say' in kw]

def act(f,t):
    x,z,s,turn=lobkey(f)
    R=rig['root']; R.location=(x,-.3,z+math.sin(t*2.3)*.04); R.scale=(s,)*3; R.rotation_euler=(0,0,turn+math.sin(t*1.2)*.06)
    mouth='smile'; brow=0.0; wiggle=0.0; wink=False; nod=math.sin(t*1.9)*.04; tilt=math.sin(t*1.5)*.05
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
            if kw.get('tap'): pos.y+=-.25*math.sin(math.pi*ramp(f,kw['tap']-3,kw['tap']+4))
            h[0]=h[0].lerp(pos,w); h[1]+=(roll-h[1])*w; h[2]=(h[2],v[2],w) if isinstance(h[2],str) else v[2]; h[3]=kw.get('pitch',0.0)*w
        if w>.5:
            mouth=kw.get('mouth',mouth); brow=kw.get('brow',brow); wiggle=kw.get('wiggle',wiggle)
            if 'wink' in kw: wink=kw['wink'][0]<=f<kw['wink'][1]
    p=pearl_pos(f)
    if f<T0:
        arrived=[c for c in CARDS if c[3]<=f]
        look=((.35 if arrived[-1][1][0]>0 else -.35) if arrived else 0, -.22 if arrived else 0); nod+=-.08 if arrived else 0
    elif p is not None:
        dx=p.x-x; dz=p.z-camz(f)-z
        look=(clamp4(dx*.2),-.25-clamp4(dz*.07)*.5); tilt+=-clamp4(dx*.03)
    else: look=(0,-.3)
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

# ---------- ending and labels ----------
end=empty('end',parent=view)
text('OpenLobs',.86,white,(0,0,0),end,FB,ext=.09); text('Delegate the work.\nStay in control.',.33,sky,(0,0,-1.05),end,FM)
by=empty('by',(0,0,-5.0),view); rbox(3.9,.62,.14,.31,dark_m,parent=by); text('brought to you by Mensah Labs',.215,white,(0,-.1,0),by,FM)
tag=text('Real app, sample data',.13,sky,(0,-.1,-4.16),view,FM)
for o in [screen['g'],zoomc['g'],pill,rig['root']]+marks+[g_ for _,_,g_,_ in HEADS]+[c[0] for c in CARDS]+[b_[0] for b_ in burst]: o.parent=view
for o in list(S.collection.objects):
    if o.type=='LIGHT': o.parent=view
cam.parent=view

def update(f):
    t=f/FPS; cz_=camz(f); view.location=(0,0,cz_)
    moving=abs(camz(f+1)-camz(f-1))
    cam.location=(math.sin(t*.45)*.05,-12,0); cam.rotation_euler=(math.pi/2,math.sin(f*.5)*min(moving,1.0)*.012,0)
    for o,p,sp,ph in drift:
        z=(p.z+sp*t-cz_+7)%14-7+cz_; o.location=(p.x+math.sin(t*.8+ph)*.12,p.y,z)
    for root,ph in corals: root.rotation_euler=(0,math.sin(t*1.1+ph)*.05,0)
    for o,x,y,off,k in burst:       # bubbles stream past while diving (behind everything)
        near=[c for c in CUTS if abs(f-c)<=12]
        if near:
            u=(f-near[0]+12)/24; o.hide_render=False; o.location=(x+math.sin(u*7+off*3)*.15,y,-7+15*clamp(u*k+off*.12))
        else: o.hide_render=True
    cur=next((c for c in SCENES if c['a']<=f<c['b']),SCENES[-1])
    for i,n_ in enumerate(STATIONS):
        root,anim,_=STATION[n_]; sc=AT[n_]; l=f-sc['a']; D=sc['b']-sc['a']
        near=abs(cz_-root.location.z)<11.5 and not (FOOT+14<=l<D-11)
        show(root,near)
        if near:
            root.location.y=5.0*inout(ramp(l,FOOT-4,FOOT+12))
            anim(min(l,D),t)
    show(bottom,cz_<ZE+11.5)
    act(f,t); draw_pearl(f)
    for i,(g,p,tilt,a) in enumerate(CARDS):
        on=a<=f<T0+28; show(g,on)
        if not on: continue
        u=back(ramp(f,a,a+13)); side=-1 if i%2==0 else 1; v=inout(ramp(f,T0+i*3,T0+20+i*2))
        pos=Vector((p[0]+side*4.5*(1-u),p[1],p[2]+math.sin(t*2.6+i)*.09))
        g.location=pos.lerp(Vector((0,-.4,1.0)),v); g.scale=(max(1-.96*v,.02),)*3
        g.rotation_euler=(0,tilt*(2-u)+v*side*1.6+math.sin(t*1.8+i)*.025,side*.12*(1-v))
    on=T0+22<=f<AT['tell']['b']-12; show(pill,on)
    if on:
        pill.location=(0,-.4,1.0); shrink=1-inout(ramp(f,AT['tell']['b']-22,AT['tell']['b']-12))*.98
        pill.scale=(pop(f,T0+22)*shrink,)*3; pill.rotation_euler=(0,0,math.sin(t*1.5)*.05)
        n_=int(len(msg)*ramp(f,T0+29,T0+62)); typed.data.body=msg[:n_]+('|' if (f//6)%2==0 and n_<len(msg) else '')
        press=1-.28*math.sin(math.pi*ramp(f,T0+64,T0+74)); send.scale=(press,)*3
    for a,b,g,z0 in HEADS:
        on=a<=f<b; show(g,on)
        if on:
            u=pop(f,a,12); g.location=(0,-.5,z0+(1-u)*.5); g.scale=(max(u,.001),)*3
    # the recording: whole window first, then the zoom card grows out of the marked area
    on=f in META; show(screen['g'],on); zon=False
    if on:
        wd,ht,cz,r=place(f); put(screen,f'screens/{f:04d}.jpg',wd,ht,frame_m)
        first=cur['a']+FOOT; side=cur['side'] or 1
        u=out3(ramp(f,first,first+11)); out=inout(ramp(f,cur['b']-10,cur['b']))
        screen['g'].location=((out)*-side*6,0,cz-(1-u)*7)
        zon=r is not None and f>=first+13 and f<cur['b']-8
    show(zoomc['g'],zon)
    for mk in marks: mk.hide_render=not zon
    if zon:
        put(zoomc,f'zooms/{f:04d}.jpg',ZOOM_W,ZOOM_H,coral_m)
        first=cur['a']+FOOT; u=inout(ramp(f,first+13,first+25)); sx,sz,sw,sh=zoom_slot(f)
        x=r[0]+(sx-r[0])*u; z=r[1]+(sz-r[1])*u; k=r[2]/sw+(1-r[2]/sw)*u
        zoomc['g'].location=(x,-.22,z); zoomc['g'].scale=(k,k,k)
        cx,czz,cw,chh=r; t_=.028
        for mk,(mx,mz,mw,mh) in zip(marks,((cx,czz+chh/2,cw+t_,t_),(cx,czz-chh/2,cw+t_,t_),(cx-cw/2,czz,t_,chh),(cx+cw/2,czz,t_,chh))):
            mk.location=(mx,-.13,mz); mk.scale=(mw,1,mh)
    tag.hide_render=not (cur['sample'] and FOOT+cur['a']+8<=f<cur['b']-10)
    show(end,f>=E0+8); show(by,f>=E0+36)
    if f>=E0+8:
        u=pop(f,E0+8,16); end.location=(0,-.4,-.85-(1-u)*.6); end.scale=(max(u,.001),)*3
    if f>=E0+36:
        u=pop(f,E0+36,16); by.location=(0,-.6,-3.1-(1-u)*.8); by.scale=(max(u,.001),)*3

# ---------- render ----------
S.view_settings.view_transform='Standard'; S.render.engine='CYCLES'
S.cycles.samples=24; S.cycles.use_denoising=True; S.render.use_persistent_data=True
def opt(name,d):
    return argv[argv.index(name)+1] if name in argv else d
W_,H_=map(int,opt('--size','1080x1920').split('x'))
S.render.resolution_x=W_; S.render.resolution_y=H_
S.render.image_settings.file_format='JPEG'; S.render.image_settings.quality=94
if '--still' in argv: frames=[int(x) for x in opt('--still','0').split(',')]
else:
    first,step=int(argv[0]),int(argv[1]); frames=range(first,TOTAL,step)
os.makedirs('frames',exist_ok=True)
for f in frames:
    update(f); S.render.filepath=os.path.abspath(f'frames/{f:04d}.jpg'); bpy.ops.render.render(write_still=True); print('DONE',f,flush=True)
