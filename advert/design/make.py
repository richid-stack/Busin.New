items=[('sourdough','Country sourdough','Slow-proved 24 hours, deep crackling crust.',45,'Signature'),
('sugar','Sugar bread','Soft, golden and gently sweet. The Osu favourite.',25,'Best seller'),
('butter','Butter loaf','Rich crumb, made with real butter.',30,''),
('tea','Tea bread rolls','Four warm rolls for the morning cup.',20,''),
('croissant','Butter croissant','Layered by hand, baked till it shatters.',18,''),
('wheat','Whole wheat loaf','Nutty, hearty and full of grain.',32,'')]
cards=''.join(f'''<article class="card"><div class="pic"><img src="{k}.jpg">{f'<span class="tag">{t}</span>' if t else ''}</div>
<div class="row"><h3>{n}</h3><b>GHS {p}</b></div><p>{d}</p><button>Add to order <i>+</i></button></article>''' for k,n,d,p,t in items)
css='''
@font-face{font-family:Fr;src:url(fraunces-latin-600-normal.woff2)}@font-face{font-family:Fr;font-style:italic;src:url(fraunces-latin-500-italic.woff2)}
@font-face{font-family:In;src:url(inter-latin-400-normal.woff2)}@font-face{font-family:In;font-weight:600;src:url(inter-latin-600-normal.woff2)}
*{margin:0;padding:0;box-sizing:border-box}body{width:430px;background:#120905;color:#F6EBDA;font:15px/1.6 In}
h1,h2,h3,.logo{font-family:Fr;font-weight:600}em{font-style:italic;color:#F0B45C}
nav{position:absolute;top:0;left:0;right:0;display:flex;justify-content:space-between;align-items:center;padding:20px 24px;z-index:2}
.logo{font-size:21px}.logo small{display:block;font:600 9px In;letter-spacing:.32em;color:#C9A06B}
.pill{border:1px solid rgba(246,235,218,.35);border-radius:40px;padding:8px 16px;font:600 12px In}
header{position:relative;height:820px;overflow:hidden}header img{position:absolute;bottom:0;left:-78px;width:586px;-webkit-mask-image:linear-gradient(transparent,#000 24%)}
header:after{content:"";position:absolute;inset:0;background:linear-gradient(#120905 0,rgba(18,9,5,0) 46%,rgba(18,9,5,0) 80%,#120905)}
.hl{position:relative;z-index:1;padding:104px 24px 0}.kick{font:600 11px In;letter-spacing:.28em;color:#D99A4E;text-transform:uppercase}
h1{font-size:58px;line-height:1.02;letter-spacing:-.015em;margin:14px 0 16px}.sub{color:#CDBBA4;max-width:330px}
.cta{display:flex;gap:12px;margin-top:22px}.cta a{padding:13px 22px;border-radius:40px;font:600 14px In;background:#F0B45C;color:#2A1505}.cta a+a{background:none;color:#F6EBDA;border:1px solid rgba(246,235,218,.3)}
.strip{display:flex;justify-content:space-around;margin:0 16px;padding:18px 0;border:1px solid #3A2416;border-radius:18px;background:#1A0E07;text-align:center}
.strip b{display:block;font:600 22px Fr;color:#F0B45C}.strip span{font-size:11px;color:#B9A48B}
section{padding:56px 20px 0}h2{font-size:36px;line-height:1.1;margin:8px 0 24px}
.card{background:linear-gradient(#22130A,#1A0E07);border:1px solid #3A2416;border-radius:24px;overflow:hidden;margin-bottom:20px;padding-bottom:18px}
.pic{position:relative;height:272px}.pic img{width:100%;height:100%;object-fit:cover}.tag{position:absolute;top:14px;left:14px;background:#F0B45C;color:#2A1505;border-radius:30px;padding:4px 12px;font:600 11px In}
.row{display:flex;justify-content:space-between;align-items:baseline;padding:14px 20px 0}h3{font-size:22px}.row b{color:#F0B45C;font:600 17px Fr}
.card p{padding:2px 20px 14px;color:#B9A48B;font-size:13.5px}button{margin:0 20px;width:calc(100% - 40px);height:46px;border-radius:14px;border:1px solid #6B4423;background:none;color:#F6EBDA;font:600 14px In;display:flex;justify-content:space-between;align-items:center;padding:0 18px}button i{font-style:normal;color:#F0B45C;font-size:20px}
.story{background:#F4E7D0;color:#2A1505;border-radius:28px;margin:44px 14px 0;padding:36px 26px}.story em{color:#A45A14}.story .kick{color:#A45A14}
.story h2{margin-bottom:14px}.story p{color:#5C4330}.sig{font:italic 500 24px Fr;margin-top:18px;color:#2A1505}
.hours div{display:flex;justify-content:space-between;border-bottom:1px solid #2E1C10;padding:14px 4px}.hours span{color:#B9A48B}
.basket{margin:44px 14px 24px;background:#F0B45C;color:#2A1505;border-radius:24px;padding:22px}
.basket div{display:flex;justify-content:space-between;padding:5px 0;font-size:14px}.basket .t{border-top:1px solid rgba(42,21,5,.3);margin-top:8px;padding-top:12px;font:600 24px Fr}
.basket a{display:block;text-align:center;background:#2A1505;color:#F6EBDA;border-radius:40px;padding:15px;margin-top:14px;font:600 15px In}
footer{text-align:center;color:#7E6A55;font-size:12px;padding:8px 0 34px}
'''
html=f'''<!doctype html><meta charset="utf-8"><style>{css}</style>
<nav><div class="logo">Akosua’s<small>BAKERY · OSU</small></div><span class="pill">Order · 2</span></nav>
<header><img src="hero.jpg"><div class="hl"><div class="kick">Baked fresh in Accra</div><h1>Bread that<br>tastes like<br><em>home.</em></h1><p class="sub">Out of the oven before sunrise, ready for your table by breakfast.</p><div class="cta"><a>Order for tomorrow</a><a>See the menu</a></div></div></header>
<div class="strip"><div><b>5 am</b><span>first bake</span></div><div><b>6</b><span>daily breads</span></div><div><b>Osu</b><span>Accra</span></div></div>
<section><div class="kick">The menu</div><h2>Six things we<br>bake <em>well.</em></h2>{cards}</section>
<div class="story"><div class="kick">Our story</div><h2>One oven,<br>early <em>mornings.</em></h2><p>Akosua started with a single oven and her mother’s sugar bread recipe. The dough is still mixed by hand, proved overnight and baked while Osu is asleep.</p><div class="sig">— Akosua</div></div>
<section class="hours"><div class="kick">Visit</div><h2>Come while<br>it’s <em>warm.</em></h2><div>Monday to Friday<span>6 am – 7 pm</span></div><div>Saturday<span>6 am – 5 pm</span></div><div>Sunday<span>7 am – 1 pm</span></div><div>Find us<span>Osu, Accra</span></div></section>
<div class="basket"><h2 style="margin:0 0 10px">Your order</h2><div>1 × Sugar bread<span>GHS 25</span></div><div>1 × Country sourdough<span>GHS 45</span></div><div class="t">Total<span>GHS 70</span></div><a>Order for tomorrow</a></div>
<footer>A sample business, shown as a design concept.</footer>'''
open('index.html','w').write(html)
from playwright.sync_api import sync_playwright
import pathlib
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':430,'height':850},device_scale_factor=2.4)
    pg.goto(pathlib.Path('index.html').resolve().as_uri()); pg.wait_for_timeout(1500)
    pg.screenshot(path='site.png',full_page=True); b.close()
from PIL import Image
im=Image.open('site.png').convert('RGB'); print(im.size)
n=4; H=im.height//n+1; W=Image.new('RGB',(n*430,H*430//im.width),(255,255,255))
for i in range(n):
    c=im.crop((0,i*H,im.width,min((i+1)*H,im.height))); W.paste(c.resize((430,c.height*430//im.width)),(i*430,0))
W.save('view.jpg')
