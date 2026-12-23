"""The OpenLobs lobster as a rigged 3D character. Faces -Y, up is +Z."""
import bpy, math
from mathutils import Vector

def lin(h):
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(((x/12.92) if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c)+(1,)

def _mat(name,col,rough=.3,coat=.5,emit=0,sss=0,col2=None):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree
    b=nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=lin(col); b.inputs['Roughness'].default_value=rough
    b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.08
    if sss:
        b.inputs['Subsurface Weight'].default_value=sss; b.inputs['Subsurface Scale'].default_value=.12
    if emit:
        b.inputs['Emission Color'].default_value=lin(col); b.inputs['Emission Strength'].default_value=emit
    if col2:  # soft speckle so the shell is not flat plastic
        tc=nt.nodes.new('ShaderNodeTexCoord'); nz=nt.nodes.new('ShaderNodeTexNoise'); rp=nt.nodes.new('ShaderNodeValToRGB')
        nz.inputs['Scale'].default_value=2.6; nz.inputs['Detail'].default_value=3
        nt.links.new(tc.outputs['Object'],nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'],rp.inputs[0])
        e=rp.color_ramp.elements; e[0].position=.42; e[0].color=lin(col2); e[1].position=.62; e[1].color=lin(col)
        nt.links.new(rp.outputs[0],b.inputs['Base Color'])
    return m

def _link(o,parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent: o.parent=parent
    return o

def _empty(name,loc,parent=None):
    o=bpy.data.objects.new(name,None); o.location=loc; return _link(o,parent)

def _ico(cache={}):
    import bmesh
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=3,radius=1)
    V=[v.co.copy() for v in bm.verts]; F=[[v.index for v in f.verts] for f in bm.faces]; bm.free()
    return V,F

def _cat(p,t):  # catmull-rom through control points (pos, radii)
    n=len(p)-1; i=min(int(t*n),n-1); u=t*n-i
    a,b,c,d=p[max(i-1,0)],p[i],p[i+1],p[min(i+2,n)]
    return [.5*((2*b[k])+(-a[k]+c[k])*u+(2*a[k]-5*b[k]+4*c[k]-d[k])*u*u+(-a[k]+3*b[k]-3*c[k]+d[k])*u**3) for k in range(len(b))]

def blob(name,chains,m,parent=None,voxel=.022,smooth=6,steps=22):
    """Seamless sculpted shape: ellipsoids strung along paths, then voxel-remeshed.
    chains = [[(x,y,z,rx,ry,rz), ...], ...]; positions are local to parent."""
    IV,IF=_ico(); V=[]; F=[]
    for ch in chains:
        m_=1 if len(ch)==1 else steps
        for s in range(m_):
            q=list(ch[0]) if len(ch)==1 else _cat(ch,s/(m_-1))
            base=len(V)
            V+=[(q[0]+v.x*q[3],q[1]+v.y*q[4],q[2]+v.z*q[5]) for v in IV]
            F+=[[base+i for i in f] for f in IF]
    me=bpy.data.meshes.new(name); me.from_pydata(V,[],F); me.materials.append(m)
    o=_link(bpy.data.objects.new(name,me),parent)
    r=o.modifiers.new('r','REMESH'); r.mode='VOXEL'; r.voxel_size=voxel; r.use_smooth_shade=True
    sm=o.modifiers.new('s','SMOOTH'); sm.iterations=smooth; sm.factor=.6
    return o

def tube(name,pts,m,parent=None,res=4):
    """pts = [(x,y,z,radius)] smooth tapered tube"""
    c=bpy.data.curves.new(name,'CURVE'); c.dimensions='3D'; c.bevel_depth=1; c.bevel_resolution=res; c.use_fill_caps=True; c.resolution_u=20
    s=c.splines.new('BEZIER'); s.bezier_points.add(len(pts)-1)
    for bp,p in zip(s.bezier_points,pts):
        bp.co=p[:3]; bp.radius=p[3]; bp.handle_left_type=bp.handle_right_type='AUTO'
    c.materials.append(m); return _link(bpy.data.objects.new(name,c),parent)

def ball(name,loc,r,m,parent=None,squash=(1,1,1)):
    o=blob(name,[[(0,0,0,r*squash[0],r*squash[1],r*squash[2])]],m,parent,voxel=max(r*.09,.008),smooth=2)
    o.location=loc; return o

def build(loc=(0,0,0),scale=1.0,rz=0.0):
    shell=_mat('shell','#F2463C',.26,.7,sss=.15,col2='#D92F38')
    deep=_mat('deep','#B81F36',.3,.6)
    belly=_mat('belly','#FF9C73',.34,.45,sss=.2)
    cheek=_mat('cheek','#FF7F96',.45,.2)
    white=_mat('eyew','#FFFFFF',.12,.8,emit=.18)
    ink=_mat('pupil','#06101F',.06,1)
    glint=_mat('glint','#FFFFFF',.2,0,emit=4)
    iris=_mat('iris','#1583A8',.15,.8,emit=.15)
    R=_empty('lob',loc); R.scale=(scale,)*3; R.rotation_euler=(0,0,rz)
    rig={'root':R}
    body=_empty('body',(0,0,0),R); rig['body']=body
    # carapace: one rounded head-and-chest
    blob('carapace',[[(0,0,.78,.56,.48,.5),(0,0,.42,.68,.56,.55),(0,.02,.02,.6,.5,.42),(0,.04,-.22,.47,.4,.3)]],shell,body,smooth=10)
    # nose horn
    tube('horn',[(0,-.12,1.2,.13),(0,-.2,1.42,.07),(0,-.3,1.56,.008)],deep,body)
    # pale belly: one smooth patch with fine creases
    blob('bib',[[(0,-.33,.2,.26,.2,.2),(0,-.35,-.04,.34,.2,.22),(0,-.28,-.3,.22,.17,.17)]],belly,body,voxel=.018,smooth=8)
    for i,(z,w,y) in enumerate([(.07,.25,-.548),(-.09,.27,-.55),(-.25,.21,-.485)]):
        tube(f'crease{i}',[(-w,y+.07,z+.035,.004),(0,y,z,.012),(w,y+.07,z+.035,.004)],deep,body)
    # tail: tight overlapping segments curling under, then a fan
    tail=_empty('tail',(0,.04,-.3),R); rig['tail']=tail
    for i,(z,y,r) in enumerate([(-.1,.03,.40),(-.27,.01,.355),(-.43,-.02,.31),(-.58,-.07,.265),(-.71,-.12,.215)]):
        blob(f'seg{i}',[[(0,y,z,r,r*.82,.135)]],shell,tail,voxel=.015,smooth=1)
    for i,a in enumerate((-64,-32,0,32,64)):
        a=math.radians(a); d=(math.sin(a),-math.cos(a))
        blob(f'fan{i}',[[(0,-.16,-.8,.07,.05,.07),(d[0]*.24,-.19,-.8+d[1]*.24,.15,.05,.14),(d[0]*.42,-.21,-.8+d[1]*.4,.12,.04,.11)]],shell if i%2==0 else deep,tail,voxel=.013,smooth=3)
    for s in (-1,1):
        side='L' if s<0 else 'R'
        # walking legs
        for i,(z,l) in enumerate([(.12,.0),(-.1,.05),(-.3,.1)]):
            tube(f'leg{side}{i}',[(s*(.46-i*.05),.02,z,.075),(s*(.8-i*.07),-.08,z-.04-l,.055),(s*(.88-i*.09),-.16,z-.3-l,.012)],deep,body)
        # eyes on short stalks
        eye=_empty('eye'+side,(s*.27,-.3,1.14),body); rig['eye'+side]=eye
        tube('stalk'+side,[(s*.22,-.22,.86,.14),(s*.27,-.3,1.06,.12)],shell,body)
        ball('white'+side,(0,0,.06),.265,white,eye)
        look=_empty('look'+side,(0,0,.06),eye); rig['look'+side]=look
        ball('iris'+side,(-s*.025,-.222,-.005),.14,iris,look,(1,.42,1.08))
        ball('pupil'+side,(-s*.028,-.262,-.008),.1,ink,look,(1,.42,1.1))
        ball('g1'+side,(-s*.028+.047,-.305,.05),.037,glint,look)
        ball('g2'+side,(-s*.028-.04,-.305,-.052),.017,glint,look)
        # eyebrow
        tube('brow'+side,[(s*.12,-.42,1.47,.012),(s*.29,-.45,1.54,.028),(s*.45,-.39,1.47,.012)],deep,body)
        ball('cheek'+side,(s*.42,-.45,.55),.11,cheek,body,(1,.35,.7))
        # antennae
        ant=_empty('ant'+side,(s*.12,-.02,1.2),R); rig['ant'+side]=ant
        tube('feeler'+side,[(0,0,0,.038),(s*.22,.05,.55,.028),(s*.68,.1,.78,.02),(s*1.05,.05,.55,.014)],deep,ant)
        ball('tip'+side,(s*1.05,.05,.55),.05,belly,ant)
        # arm + big claw
        sh=_empty('shoulder'+side,(s*.52,0,.3),R); rig['shoulder'+side]=sh
        blob('upper'+side,[[(0,0,0,.15,.15,.15),(s*.3,-.06,-.08,.115,.115,.115),(s*.52,-.14,.04,.14,.14,.14)]],shell,sh,voxel=.02)
        el=_empty('elbow'+side,(s*.52,-.14,.04),sh); rig['elbow'+side]=el
        blob('fore'+side,[[(0,0,0,.14,.14,.14),(s*.14,-.04,.2,.12,.12,.12),(s*.2,-.08,.38,.15,.15,.15)]],shell,el,voxel=.02)
        wr=_empty('wrist'+side,(s*.2,-.08,.38),el); rig['wrist'+side]=wr
        # palm and outer finger
        blob('palm'+side,[[(0,0,.04,.17,.15,.17),(s*.09,0,.27,.33,.23,.32),(s*.1,0,.45,.3,.21,.27)],
                          [(s*.2,0,.45,.22,.17,.22),(s*.27,0,.73,.16,.13,.18),(s*.15,0,.95,.085,.075,.1),(-s*.02,0,1.04,.02,.02,.025)]],shell,wr,voxel=.02,smooth=7)
        th=_empty('thumb'+side,(-s*.08,0,.4),wr); rig['thumb'+side]=th
        blob('finger'+side,[[(0,0,0,.15,.14,.15),(-s*.19,0,.18,.13,.11,.13),(-s*.2,0,.38,.075,.065,.085),(-s*.09,0,.5,.018,.018,.022)]],shell,th,voxel=.016,smooth=5)
        # pale knuckles
        for k,(dx,dz,r) in enumerate([(.24,.2,.05),(.31,.36,.04),(.33,.52,.03)]):
            ball(f'knob{side}{k}',(s*dx,-.14,dz),r,belly,wr)
    # smile with a little tongue
    mouth=_empty('mouth',(0,0,0),body); rig['mouth']=mouth
    tube('smile',[(-.17,-.545,.55,.014),(-.09,-.585,.47,.026),(0,-.6,.445,.028),(.09,-.585,.47,.026),(.17,-.545,.55,.014)],ink,mouth)
    return rig

def pose(rig,wave=0.0,open_=0.0,blink=0.0,look=(0,0),cheer=0.0):
    """wave: right arm swing, open_: claw gape, cheer: both arms up"""
    for s,side in ((-1,'L'),(1,'R')):
        rig['shoulder'+side].rotation_euler=(0,-s*(cheer*.45+(wave*.55 if s>0 else 0)),0)
        rig['elbow'+side].rotation_euler=(0,-s*cheer*.15,0)
        rig['wrist'+side].rotation_euler=(0,s*(.08-cheer*.1),0)
        rig['thumb'+side].rotation_euler=(0,-s*open_*.5,0)
        rig['eye'+side].scale=(1,1,max(1-blink,.08))
        rig['look'+side].rotation_euler=(look[1],0,look[0])
