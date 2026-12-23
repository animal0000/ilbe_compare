"""새 디자인을 더하는 방법
1. 완성한 HTML 한 개를 versions/ 폴더에 넣는다(파일 이름은 영문 소문자, 숫자, 하이픈).
2. 그 HTML의 <head>에 아래 네 줄을 적는다.
   <meta name="viewer-name" content="신문 한 면형">
   <meta name="viewer-note" content="한 줄 설명">
   <meta name="viewer-use" content="읽기 자료">      학생 활동, 교사용, 학부모용, 토의, 읽기 자료, 수업 슬라이드 가운데 하나
   <meta name="viewer-edition" content="2027 판">
3. python viewer/build.py 를 돌리면 목록 그림과 compare.html이 새로 만들어진다.
   python viewer/build.py --all 은 그림을 모두 다시 찍는다."""
import asyncio,html,json,pathlib,re,sys
from PIL import Image,ImageFilter
R=pathlib.Path(__file__).resolve().parent.parent; T=R/'viewer/thumbs'; USES=['학생 활동','교사용','학부모용','토의','읽기 자료','수업 슬라이드']
items=[dict(id=i,use=u,name=n,note=t,src=s,edition='처음 판') for i,u,n,t,s in json.loads((R/'viewer/first.json').read_text(encoding='utf-8'))]
def meta(h,k,f):
    m=re.search(rf'<meta\s+name="viewer-{k}"\s+content="([^"]+)"',h)
    if not m: sys.exit(f'{f.name}: viewer-{k} 줄이 없습니다. build.py 맨 위의 방법을 보세요.')
    return html.unescape(m.group(1)).strip()
for f in sorted((R/'versions').glob('*.html')):
    if not re.fullmatch(r'[a-z0-9-]+',f.stem): sys.exit(f'{f.name}: 파일 이름은 영문 소문자, 숫자, 하이픈만 씁니다.')
    h=f.read_text(encoding='utf-8'); x=dict(id='v-'+f.stem,src='versions/'+f.name,**{k:meta(h,k,f) for k in('use','name','note','edition')})
    if x['use'] not in USES: sys.exit(f'{f.name}: 쓰임은 {", ".join(USES)} 가운데 하나입니다.')
    items.insert(0,x)
for x in items: assert (R/x['src']).is_file(),x['src']
for f in [R/'index.html']+[R/x['src'] for x in items]:  # 검색 결과에 나오지 않게 한다. 자료 내용은 건드리지 않는다
    b=f.read_bytes()
    if not re.search(rb'<meta\s+name=["\']robots',b,re.I):
        n,k=re.subn(rb'(<head[^>]*>)',rb'\1<meta name="robots" content="noindex,nofollow">',b,count=1,flags=re.I); assert k==1,f.name; st=f.stat(); f.write_bytes(n); import os; os.utime(f,ns=(st.st_atime_ns,st.st_mtime_ns))
async def shoot(todo):
    from playwright.async_api import async_playwright
    lim=asyncio.Semaphore(5)
    async def one(b,x):
        async with lim:
            p=await b.new_page(viewport={'width':1200,'height':750},reduced_motion='reduce'); await p.goto((R/x['src']).as_uri(),wait_until='domcontentloaded'); await p.wait_for_timeout(2500); tmp=T/(x['id']+'.png'); await p.screenshot(path=str(tmp)); await p.close()
            im=Image.open(tmp).convert('RGB').resize((640,400),Image.LANCZOS)
            if x['id'] in('ACT','QZ'): im=im.filter(ImageFilter.GaussianBlur(4))  # 첫 화면에 비하 표현이 보여 흐리게 둔다
            im.save(T/(x['id']+'.webp'),quality=80); tmp.unlink()
    async with async_playwright() as w:
        b=await w.chromium.launch(channel='chrome'); await asyncio.gather(*[one(b,x) for x in todo]); await b.close()
T.mkdir(exist_ok=True); todo=[x for x in items if '--all' in sys.argv or not (T/(x['id']+'.webp')).exists() or (R/x['src']).stat().st_mtime>(T/(x['id']+'.webp')).stat().st_mtime]
if todo: asyncio.run(shoot(todo))
t=(R/'viewer/template.html').read_text(encoding='utf-8'); assert '/*ITEMS*/[]' in t
(R/'compare.html').write_text(t.replace('/*ITEMS*/[]',json.dumps(items,ensure_ascii=False).replace('<','\\u003c')),encoding='utf-8',newline='\n'); print(len(items),'개, 새로 찍은 그림',len(todo))
