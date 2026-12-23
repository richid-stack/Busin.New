import bpy, math, random, sys
from mathutils import Vector, noise
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in (1,3,5)]
    return [((x/12.92) if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c]
def mix(a,b,t): t=max(0,min(1,t)); return [a[i]+(b[i]-a[i])*t for i in range(3)]
def smooth(a,b,x): t=max(0,min(1,(x-a)/(b-a))); return t*t*(3-2*t)
def ramp(stops,t):
    t=max(0,min(1,t))
    for (p,a),(q,b) in zip(stops,stops[1:]):
        if t<=q: return mix(lin(a),lin(b),(t-p)/(q-p))
    return lin(stops[-1][1])
CRUST=[(0,'#E9B872'),(.3,'#C97F34'),(.6,'#9A4E17'),(.85,'#6A2F0C'),(1,'#3E1A06')]
SOFT=[(0,'#F4D69A'),(.35,'#E2A44E'),(.7,'#B86A22'),(1,'#7C3D10')]
def mesh(name,V,F,C,mat):
    me=bpy.data.meshes.new(name); me.from_pydata(V,[],F)
    a=me.attributes.new('col','FLOAT_COLOR','POINT')
    for i,c in enumerate(C): a.data[i].color=(*c,1)
    for p in me.polygons: p.use_smooth=True
    me.materials.append(mat); o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o
def mat(rough,coat,bump):
    m=bpy.data.materials.new('b'); m.use_nodes=True; n=m.node_tree; b=n.nodes['Principled BSDF']
    at=n.nodes.new('ShaderNodeAttribute'); at.attribute_name='col'
    tc=n.nodes.new('ShaderNodeTexCoord'); nz=n.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=9; nz.inputs['Detail'].default_value=8
    mx=n.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=.55
    rp=n.nodes.new('ShaderNodeValToRGB'); e=rp.color_ramp.elements; e[0].position=.38; e[0].color=(.45,.4,.35,1); e[1].position=.68; e[1].color=(1.35,1.3,1.2,1)
    n.links.new(tc.outputs['Object'],nz.inputs['Vector']); n.links.new(nz.outputs['Fac'],rp.inputs[0])
    n.links.new(at.outputs['Color'],mx.inputs[6]); n.links.new(rp.outputs[0],mx.inputs[7]); n.links.new(mx.outputs[2],b.inputs['Base Color'])
    bp=n.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.04
    n2=n.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=34; n2.inputs['Detail'].default_value=6
    n.links.new(tc.outputs['Object'],n2.inputs['Vector']); n.links.new(n2.outputs['Fac'],bp.inputs['Height']); n.links.new(bp.outputs[0],b.inputs['Normal'])
    b.inputs['Roughness'].default_value=rough; b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.2
    b.inputs['Subsurface Weight'].default_value=.1; b.inputs['Subsurface Scale'].default_value=.1
    return m
def loaf(size,m,at=(0,0,0),rz=0,pe=(1,1),scores=(),seed=1,lumps=.05,stops=CRUST,flour=0,segs=0,N=(360,220)):
    """superellipsoid loaf: flat bottom, domed top; scores = [(x0,y0,x1,y1,width)] in unit coords"""
    a,b,c=size; NU,NV=N; V=[];C=[];F=[]
    sp=lambda w,e: math.copysign(abs(w)**e,w)
    for j in range(NV+1):
        v=-math.pi/2+math.pi*j/NV
        for i in range(NU):
            u=2*math.pi*i/NU
            cx=sp(math.cos(v),pe[1])*sp(math.cos(u),pe[0]); cy=sp(math.cos(v),pe[1])*sp(math.sin(u),pe[0]); cz=sp(math.sin(v),pe[1])
            ux,uy,uz=cx,cy,cz
            z=cz*c if cz>0 else cz*c*.45
            p=Vector((cx*a,cy*b,z))
            nrm=Vector((cx/a,cy/b,cz/c)).normalized() if (cx or cy or cz) else Vector((0,0,1))
            q=p*1.7+Vector((seed*7.1,seed*3.3,0))
            d=noise.noise(q)*lumps+noise.noise(q*3.1)*lumps*.45+noise.noise(q*9)*lumps*.14
            cut=0; lip=0
            if uz>0:
                for x0,y0,x1,y1,w in scores:
                    ax,ay=ux-x0,uy-y0; bx,by=x1-x0,y1-y0; L=bx*bx+by*by
                    t=max(0,min(1,(ax*bx+ay*by)/L)); side=(bx*ay-by*ax)/math.sqrt(L)
                    dist=math.hypot(ax-bx*t,ay-by*t)
                    wt=w*(.35+.65*math.sin(math.pi*max(.04,min(.96,t))))*(1+.25*noise.noise(q*4))
                    cut=max(cut,1-smooth(wt*.7,wt*1.15,dist))
                    if side>0: lip=max(lip,math.exp(-((dist-wt*1.25)/(w*.5))**2))
            if segs and uz>-.1: d-=.09*c*math.exp(-((math.sin(ux*math.pi*segs/2))/.22)**2)
            d+=lip*.09*c - cut*.1*c
            p+=nrm*d
            tone=smooth(-.15,1,uz)*.78+noise.noise(q*1.3)*.22+noise.noise(q*5)*.08+lip*.3
            if segs: tone-=.25*math.exp(-((math.sin(ux*math.pi*segs/2))/.25)**2)
            col=ramp(stops,tone)
            if cut>0: col=mix(col,ramp([(0,'#F6DFB0'),(1,'#D79A52')],.5+noise.noise(q*6)),cut)
            if flour: col=mix(col,lin('#F7EEDD'),flour*smooth(.35,.95,uz)*smooth(-.05,.45,noise.noise(q*2.2)+noise.noise(q*11)*.5)*(1-cut))
            V.append((p.x,p.y,p.z+c*.45)); C.append(col)
    for j in range(NV):
        for i in range(NU):
            k=j*NU+i; n=j*NU+(i+1)%NU; F.append((k,n,n+NU,k+NU))
    o=mesh('loaf',V,F,C,m); o.location=at; o.rotation_euler=(0,0,rz); return o
def croissant(m,at=(0,0,0),rz=0,s=1.0):
    NU,NV=420,120; V=[];C=[];F=[]
    for i in range(NU+1):
        t=i/NU; ang=math.radians(-115+230*t)
        ctr=Vector((math.sin(ang)*1.15,-math.cos(ang)*.8+.45,0))
        tan=Vector((math.cos(ang)*1.15,math.sin(ang)*.8,0)).normalized(); side=Vector((-tan.y,tan.x,0))
        prof=max(math.sin(math.pi*t),0)**.75
        band=(t*9)%1; ridge=math.sin(math.pi*band)**.35
        r=.06+.52*prof*(.82+.18*ridge)
        for j in range(NV):
            a=2*math.pi*j/NV+t*1.2
            d=side*math.cos(a)*r+Vector((0,0,math.sin(a)*r*.82))
            p=ctr+d; n=noise.noise(p*3)*.025+noise.noise(p*11)*.008; p+=d.normalized()*n
            p.z=max(p.z,-.3+ .02*noise.noise(p*5))
            tone=.25+.55*smooth(-.2,.9,math.sin(a))*ridge+.18*noise.noise(p*2.5)+(1-ridge)*-.25+.2*(1-prof)
            V.append((p.x*s,p.y*s,(p.z+.32)*s)); C.append(ramp(CRUST,tone))
    for i in range(NU):
        for j in range(NV):
            k=i*NV+j; n=i*NV+(j+1)%NV; F.append((k,n,n+NV,k+NV))
    o=mesh('croissant',V,F,C,m); o.location=at; o.rotation_euler=(0,0,rz); return o
def pie(m,at=(0,0,0),rz=0,s=1.0):
    NU,NV=300,90; V=[];C=[];F=[]
    for i in range(NU+1):
        a=math.pi*i/NU
        for j in range(NV+1):
            r=j/NV
            x=math.cos(a)*1.3*r; y=math.sin(a)*1.05*r-.45
            h=.5*max(0,1-((r-0)/.84)**2)**.55 if r<.84 else .0
            rim=0
            if r>=.82: rim=(.09+.07*abs(math.sin(a*19)))*math.sin(math.pi*min(1,(r-.82)/.18))**.6
            z=(h*(math.sin(a)**.35 if a not in(0,math.pi) else 0))+rim+.03
            p=Vector((x,y,z)); z+=noise.noise(p*4)*.02*(1 if r<.84 else .5)
            tone=.22+z*.75+.22*noise.noise(p*2.6)+(.18 if r>.9 else 0)
            V.append((x*s,y*s,z*s)); C.append(ramp(CRUST,tone))
    for i in range(NU):
        for j in range(NV):
            k=i*(NV+1)+j; F.append((k,k+1,k+NV+2,k+NV+1))
    o=mesh('pie',V,F,C,m); o.location=at; o.rotation_euler=(0,0,rz); return o

def scene(name,W,H,build,dist,look_z,samples=64):
    bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; random.seed(4)
    build()
    w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; bg=w.node_tree.nodes['Background']; bg.inputs['Color'].default_value=(.05,.03,.02,1); bg.inputs['Strength'].default_value=.6
    cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); S.collection.objects.link(cam); S.camera=cam; cam.data.lens=85
    el=math.radians(30); cam.location=(0,-dist*math.cos(el),look_z+dist*math.sin(el)); cam.rotation_euler=(math.pi/2-el,0,0)
    cam.data.dof.use_dof=True; cam.data.dof.focus_distance=dist-.3; cam.data.dof.aperture_fstop=.9
    def light(loc,col,e,size):
        l=bpy.data.lights.new('l','AREA'); l.energy=e; l.color=lin(col); l.size=size
        o=bpy.data.objects.new('l',l); S.collection.objects.link(o); o.location=loc; o.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    light((-4,-1.5,3.2),'#FFDDAA',330,1.6); light((3.5,2.5,2.5),'#FF9F45',230,1.6); light((2,-4,2),'#FFF4E4',60,4); light((0,1,5),'#FFE9C8',90,3)
    bpy.ops.mesh.primitive_plane_add(size=40,location=(0,0,-.02)); g=bpy.context.object
    wm=bpy.data.materials.new('wood'); wm.use_nodes=True; n=wm.node_tree; b=n.nodes['Principled BSDF']
    tc=n.nodes.new('ShaderNodeTexCoord'); mp=n.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.5,6,1)
    nz=n.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=1.4; nz.inputs['Detail'].default_value=9
    rp=n.nodes.new('ShaderNodeValToRGB'); e=rp.color_ramp.elements; e[0].position=.35; e[0].color=(*lin('#140A05'),1); e[1].position=.7; e[1].color=(*lin('#3C2112'),1)
    n.links.new(tc.outputs['Object'],mp.inputs[0]); n.links.new(mp.outputs[0],nz.inputs['Vector']); n.links.new(nz.outputs['Fac'],rp.inputs[0]); n.links.new(rp.outputs[0],b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=.42; g.data.materials.append(wm)
    fm=mat(.9,0,0)
    for i in range(200):
        r=abs(random.gauss(0,1.3)); a=random.uniform(0,6.3)
        loaf((.004+random.random()*.008,)*2+(.003,),fm,(math.cos(a)*r*1.5,math.sin(a)*r,0),stops=[(0,'#EFE3CB'),(1,'#EFE3CB')],lumps=0,N=(6,4))
    S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=.25
    S.render.engine='CYCLES'; S.cycles.samples=samples; S.cycles.use_denoising=True
    S.render.resolution_x=W; S.render.resolution_y=H; S.render.image_settings.file_format='JPEG'; S.render.image_settings.quality=90
    S.render.filepath=f'{name}.jpg'; bpy.ops.render.render(write_still=True)

DIAG=[(-.55,-.35,-.2,.45,.085),(-.12,-.4,.23,.42,.085),(.3,-.36,.62,.33,.08)]
def sourdough(): loaf((1.25,1.05,.82),mat(.55,.15,.9),scores=[(-.6,-.1,.55,.25,.12),(-.3,.45,.3,.6,.05)],flour=.85,lumps=.07,rz=.3)
def butter(): loaf((1.5,.8,.9),mat(.4,.35,.5),pe=(.45,.7),scores=[(-.8,0,.8,.02,.13)],lumps=.035,stops=SOFT,rz=.25)
def sugar(): loaf((1.65,.75,.68),mat(.33,.5,.35),pe=(.7,.85),segs=5,lumps=.03,stops=SOFT,rz=.2)
def tea():
    m=mat(.34,.5,.35)
    for i,(x,y,z) in enumerate([(-.78,.35,0),(.75,.45,0),(0,-.45,0),(.05,.55,0)]):
        loaf((.68,.65,.52),m,(x,y,z),rz=i,seed=i+2,lumps=.025,stops=SOFT,scores=[(-.4,0,.4,.05,.06)],N=(200,120))
def crois(): croissant(mat(.36,.4,.55),rz=.12)
def meat():
    m=mat(.4,.35,.6); pie(m,(-.25,.15,0),.18); pie(m,(.55,-.6,0),-.45,.72)
def hero():
    loaf((1.25,1.05,.85),mat(.55,.15,.9),(-.55,.55,0),.55,scores=[(-.6,-.1,.55,.25,.12),(-.3,.45,.3,.6,.05)],flour=.9,lumps=.07)
    loaf((1.35,.62,.55),mat(.33,.5,.35),(.95,.2,0),-.55,pe=(.7,.85),segs=4,lumps=.03,stops=SOFT,seed=3)
    croissant(mat(.36,.4,.55),(.05,-.95,0),.25,.62)
    loaf((.45,.43,.36),mat(.34,.5,.35),(-1.45,-.65,0),seed=5,lumps=.025,stops=SOFT,N=(200,120))
def wheat():
    loaf((1.55,.82,.72),mat(.6,.1,.9),pe=(.75,.9),scores=[(-.6,-.35,-.35,.4,.09),(-.15,-.4,.1,.42,.09),(.3,-.4,.55,.38,.09)],flour=.5,lumps=.055,rz=.25,seed=9,stops=[(0,'#C79457'),(.35,'#96602C'),(.7,'#663816'),(1,'#341A09')])
JOBS={'wheat':(wheat,10,.35),'sourdough':(sourdough,9.6,.45),'butter':(butter,10,.45),'sugar':(sugar,10,.3),'tea':(tea,10.5,.25),'croissant':(crois,9.2,.25),'pie':(meat,9.6,.15),'hero':(hero,11.5,.35)}
for n in sys.argv[1:]:
    fn,d,z=JOBS[n]
    if n=='hero': scene(n,1080,1000,fn,d,z,96)
    else: scene(n,720,560,fn,d,z)
    print('DONE',n,flush=True)
