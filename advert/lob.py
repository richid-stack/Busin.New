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

def capsule(name,length,r0,r1,m,parent):
    return blob(name,[[(0,0,0,r0,r0,r0),(0,0,length,r1,r1,r1)]],m,parent,voxel=.017,smooth=3,steps=10)

FINGER=(.19,.16); THUMB=(.17,.14)
def hand(s,m,cuff,pad,root):
    """A cartoon human hand: palm faces the camera, fingers up, thumb on the inner side."""
    side='L' if s<0 else 'R'
    h=_empty('hand'+side,(s*1.2,-.2,.1),root); r={'root':h,'f':[],'s':s}
    blob('palm'+side,[[(0,0,-.1,.19,.13,.16),(0,0,.04,.27,.14,.2),(0,0,.13,.26,.12,.12)]],m,h,voxel=.02,smooth=5)
    blob('cuff'+side,[[(0,0,-.27,.155,.12,.06)]],cuff,h,voxel=.015,smooth=2)
    for i,dx in enumerate((-s*.165,0,s*.165)):        # index first (next to the thumb)
        k=(1,1.08,.92)[i]
        a=_empty(f'k{side}{i}',(dx,0,.17),h); capsule(f'fa{side}{i}',FINGER[0]*k,.09,.082,m,a)
        b=_empty(f'j{side}{i}',(0,0,FINGER[0]*k),a); capsule(f'fb{side}{i}',FINGER[1]*k,.082,.075,m,b)
        r['f'].append((a,b))
    a=_empty('tk'+side,(-s*.2,-.02,-.05),h); capsule('ta'+side,THUMB[0],.11,.095,m,a)
    b=_empty('tj'+side,(0,0,THUMB[0]),a); capsule('tb'+side,THUMB[1],.095,.082,m,b)
    r['t']=(a,b); return r

# gesture: curl of index, middle, last finger; thumb curl; thumb angle from upright; finger spread
G={'open':(0,0,0,0,.95,.16),'relax':(.35,.45,.55,.2,.8,.05),'point':(0,1.55,1.6,1.0,.25,0),
   'thumb':(1.6,1.65,1.7,-.12,.1,0),'fist':(1.55,1.6,1.65,.8,.5,0),'ok':(.95,.15,.05,.7,.7,.14)}

def set_hand(h,pos,roll=0.0,gest='open',pitch=0.0,yaw=0.0,wiggle=0.0,t=0.0):
    """gest is a name, or (name, name, mix)"""
    g=G[gest] if isinstance(gest,str) else tuple(a+(b-a)*gest[2] for a,b in zip(G[gest[0]],G[gest[1]]))
    s=h['s']; h['root'].location=pos; h['root'].rotation_euler=(pitch,roll,yaw)
    for i,(a,b) in enumerate(h['f']):
        c=g[i]+wiggle*max(0,math.sin(t*17+i*2.1+s))*.7
        dx=(-1,0,1)[i]*s
        a.rotation_euler=(c,dx*g[5],0); b.rotation_euler=(c*.95,0,0)
    a,b=h['t']
    up=1.0 if gest=='thumb' else (gest[2] if not isinstance(gest,str) and gest[1]=='thumb' else (1-gest[2] if not isinstance(gest,str) and gest[0]=='thumb' else 0.0))
    a.location=(-s*(.2+.02*up),-.02-.06*up,-.05+.19*up); a.scale=(1+.22*up,)*3
    a.rotation_euler=(g[3]*.6,-s*g[4],0); b.rotation_euler=(g[3],s*g[4]*.3,0)

def build(loc=(0,0,0),scale=1.0,rz=0.0):
    shell=_mat('shell','#F2463C',.26,.7,sss=.15,col2='#D92F38')
    deep=_mat('deep','#B81F36',.3,.6)
    belly=_mat('belly','#FF9C73',.34,.45,sss=.2)
    cheek=_mat('cheek','#FF7F96',.45,.2)
    white=_mat('eyew','#FFFFFF',.12,.8,emit=.18)
    ink=_mat('pupil','#06101F',.06,1)
    glint=_mat('glint','#FFFFFF',.2,0,emit=4)
    iris=_mat('iris','#1583A8',.15,.8,emit=.15)
    tongue=_mat('tongue','#FF6F7D',.35,.4)
    hands=_mat('handm','#F9584A',.3,.6,sss=.2)
    R=_empty('lob',loc); R.scale=(scale,)*3; R.rotation_euler=(0,0,rz)
    rig={'root':R}
    head=_empty('headg',(0,0,0),R); rig['head']=head
    # one big round head: no body, no tail
    blob('skull',[[(0,0,.56,.66,.54,.5),(0,0,.24,.84,.64,.56),(0,.01,-.04,.72,.56,.4)]],shell,head,smooth=10)
    tube('horn',[(0,-.14,.98,.13),(0,-.22,1.2,.07),(0,-.32,1.34,.008)],deep,head)
    for s in (-1,1):
        side='L' if s<0 else 'R'
        eye=_empty('eye'+side,(s*.3,-.34,.98),head); rig['eye'+side]=eye
        tube('stalk'+side,[(s*.24,-.24,.72,.15),(s*.3,-.34,.92,.13)],shell,head)
        ball('white'+side,(0,0,.06),.285,white,eye)
        look=_empty('look'+side,(0,0,.06),eye); rig['look'+side]=look
        ball('iris'+side,(-s*.025,-.238,-.005),.152,iris,look,(1,.42,1.08))
        ball('pupil'+side,(-s*.028,-.282,-.008),.108,ink,look,(1,.42,1.1))
        ball('g1'+side,(-s*.028+.05,-.328,.055),.04,glint,look)
        ball('g2'+side,(-s*.028-.043,-.328,-.055),.019,glint,look)
        br=_empty('brow'+side,(s*.31,-.47,1.36),head); rig['brow'+side]=br
        tube('browt'+side,[(-s*.18,.04,-.01,.013),(0,0,.07,.031),(s*.17,.06,-.01,.013)],deep,br)
        ball('cheek'+side,(s*.55,-.5,.22),.13,cheek,head,(1,.35,.7))
        ant=_empty('ant'+side,(s*.13,-.02,1.02),head); rig['ant'+side]=ant
        tube('feeler'+side,[(0,0,0,.04),(s*.24,.05,.55,.029),(s*.72,.1,.76,.02),(s*1.08,.05,.5,.014)],deep,ant)
        ball('tip'+side,(s*1.08,.05,.5),.058,belly,ant)
        # a few pale freckles
        for k,(x,z,r) in enumerate([(.6,.55,.035),(.68,.45,.024),(.55,.66,.022)]):
            ball(f'frk{side}{k}',(s*x,-.4 if k else -.43,z),r,belly,head,(1,.6,1))
        rig['hand'+side]=hand(s,hands,belly,belly,R)
    for s in (-1,1):   # little feelers by the mouth
        tube(f'whisk{s}',[(s*.3,-.6,.12,.018),(s*.52,-.6,.04,.013),(s*.62,-.55,-.14,.006)],deep,head)
    # three mouths, one shown at a time
    sm=_empty('m_smile',(0,0,0),head); rig['m_smile']=sm
    tube('smile',[(-.22,-.59,.24,.014),(-.11,-.645,.14,.029),(0,-.665,.11,.031),(.11,-.645,.14,.029),(.22,-.59,.24,.014)],ink,sm)
    op=_empty('m_open',(0,0,0),head); rig['m_open']=op
    blob('gape',[[(0,-.6,.17,.23,.075,.06),(0,-.6,.08,.19,.08,.11)]],ink,op,voxel=.012,smooth=3)
    ball('tng',(0,-.665,.035),.085,tongue,op,(1.25,.35,.7))
    oo=_empty('m_o',(0,0,0),head); rig['m_o']=oo
    ball('oh',(0,-.625,.11),.12,ink,oo,(.9,.55,1.1))
    return rig

def pose(rig,blink=0.0,look=(0,0),mouth='smile',brow=0.0,tilt=0.0,nod=0.0,ant=0.0):
    rig['head'].rotation_euler=(nod,tilt,0)
    for s,side in ((-1,'L'),(1,'R')):
        rig['eye'+side].scale=(1,1,max(1-blink,.08))
        rig['look'+side].rotation_euler=(look[1],0,look[0])
        rig['brow'+side].location.z=1.36+brow*.11
        rig['brow'+side].rotation_euler=(0,-s*brow*.12,0)
        rig['ant'+side].rotation_euler=(0,s*(ant-brow*.12),0)
    for k in ('smile','open','o'):
        for c in _walk(rig['m_'+k]): c.hide_render=(k!=mouth); c.hide_viewport=False

def _walk(o):
    yield o
    for c in o.children: yield from _walk(c)
