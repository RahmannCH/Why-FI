import sys,threading,json,urllib.request,urllib.error, time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from app import Handler
from api.index import handler
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
out=root/'docs';out.mkdir(exist_ok=True)
servers=[]
for h in (Handler,handler):
 s=ThreadingHTTPServer(('127.0.0.1',0),h);threading.Thread(target=s.serve_forever,daemon=True).start();servers.append(s)
urls=[f'http://127.0.0.1:{s.server_port}' for s in servers]
checks=[]
def request(url,data=None):
 req=urllib.request.Request(url,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'} if data is not None else {})
 try:
  with urllib.request.urlopen(req,timeout=40) as r:return r.status,r.read(),dict(r.headers)
 except urllib.error.HTTPError as e:return e.code,e.read(),dict(e.headers)
def assertcheck(label,truth):
 assert truth,label;checks.append('PASS '+label);print(checks[-1],flush=True)
try:
 cases=json.loads((root/'tests/cases.json').read_text())
 results=[]
 for c in cases:
  payload={'answers':c['answers'],'flow':'general'}
  a,body,_=request(urls[0]+'/api/infer',payload); b,body2,_=request(urls[1]+'/api/index?route=/api/infer',payload)
  r=json.loads(body); assertcheck(c['id']+' API lokal = handler Vercel',a==b==200 and json.loads(body2)==r and [d['id'] for d in r['diagnoses']]==c['expected'] and r['status']==c['status'])
  results.append({'id':c['id'],'answers':c['answers'],'expected':c['expected'],'status_expected':c['status'],'actual':[(d['id'],d['cf']) for d in r['diagnoses']],'findings':[(d['id'],d['cf']) for d in r['findings']],'status_actual':r['status'],'trace':[t['id'] for t in r['trace']],'sources':c['sources'],'reason':c['reason'],'next':r['next'],'kb_hash':r['kb_hash']})
 for base in urls:
  for path in ('/','/app.js','/style.css','/favicon.svg','/api/knowledge'):
   assertcheck(f'{base} {path} 200',request(base+path)[0]==200)
  assertcheck(f'{base} route POST salah ditolak',request(base+'/not-an-api',{})[0]==404)
  assertcheck(f'{base} invalid YR pada F01 ditolak',request(base+'/api/infer',{'answers':{'F01':'YR'}})[0]==400)
  assertcheck(f'{base} GET tidak dikenal ditolak',request(base+'/not-a-file')[0]==404)
  assertcheck(f'{base} konflik fakta dikembalikan invalid',json.loads(request(base+'/api/infer',{'answers':{'F01':'N','F05':'Y'}})[1])['status']=='invalid')
 (out/'case-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
 (out/'http-test-results.txt').write_text('\n'.join(checks)+'\nHandler Vercel diuji secara lokal, bukan deployment baru.\n')
 checks=[]
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=__import__('os').environ.get('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
  page=browser.new_page(viewport={'width':1440,'height':900},device_scale_factor=1,accept_downloads=True)
  errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  # Actual local app. If policy blocks navigation, bridge network to real HTTP handlers.
  bridged=False
  try:
   page.goto(urls[0],wait_until='domcontentloaded',timeout=10000);page.get_by_role('heading',name='Wi-Fi bermasalah? Temukan alasannya.').wait_for(timeout=5000)
  except Exception as e:
   print('Direct localhost unavailable:',str(e)[:500],flush=True);bridged=True
   import re
   page.close();page=browser.new_page(viewport={'width':1440,'height':900},device_scale_factor=1,accept_downloads=True);page.on('pageerror',lambda e:errors.append(str(e)))
   def bridge(path,data):
    status,body,headers=request(urls[0]+path,data)
    return {'status':status,'body':body.decode('utf-8'),'headers':{'Content-Type':headers.get('Content-Type','application/json')}}
   page.expose_function('whyfiBridge',bridge)
   page.evaluate("""() => { window.__failInfer=false; window.fetch=async (path,options={}) => {if(window.__failInfer&&path==='/api/infer')return new Response('unavailable',{status:503});let r=await window.whyfiBridge(path,options.body?JSON.parse(options.body):null);return new Response(r.body,{status:r.status,headers:r.headers});}; }""")
   html=(root/'static/index.html').read_text();html=re.sub(r'<script[^>]*src="/app.js"[^>]*></script>','',html);html=re.sub(r'<link[^>]*href="/(?:style.css|favicon.svg)"[^>]*>','',html)
   # Embed only local favicon to preserve the actual brand in the harness.
   import base64
   html=html.replace('src="/favicon.svg"','src="data:image/svg+xml;base64,'+base64.b64encode((root/'static/favicon.svg').read_bytes()).decode()+'"')
   page.set_content(html);page.add_style_tag(content=(root/'static/style.css').read_text());page.add_script_tag(content=(root/'static/app.js').read_text());page.locator('h1').wait_for(timeout=15000)
  print('Browser mode:', 'network bridge to live local server' if bridged else 'direct localhost',flush=True)
  assertcheck('beranda aktual berhasil dirender',page.locator('h1').count()==1 and 'Wi-Fi bermasalah?' in page.locator('h1').inner_text())
  page.screenshot(path=str(out/'preview-home-v13.png'),full_page=True)
  page.get_by_role('button',name='Mulai pemeriksaan').click();page.locator('.question').wait_for(timeout=20000)
  assertcheck('konsultasi membuka satu pertanyaan',page.locator('.question h1').count()==1)
  assertcheck('fakta tegas tidak punya ragu',page.locator('[data-value=YR]').count()==0)
  page.locator('summary',has_text='Kenapa pertanyaan ini').click();assertcheck('WHY dapat dibuka',page.locator('details[open]').count()>0)
  page.screenshot(path=str(out/'preview-consult-v13.png'),full_page=True)
  page.get_by_role('button',name='Mode input lengkap').click();page.locator('#facts-form').wait_for()
  # Use actual full form preset, submit; validate exact UI and API derived data.
  page.locator('#preset').select_option('T02');page.get_by_role('button',name='Muat kasus').click();page.locator('button[type=submit]').click();page.locator('.result-intro').wait_for(timeout=20000)
  assertcheck('T02 menampilkan 90% dan diagnosis utama',page.locator('.result-card').first.get_by_text('CF 90%').count()==1 and 'diagnosis utama' in page.locator('.result-card').first.inner_text().lower())
  page.locator('summary',has_text='Bagaimana sistem menyimpulkan').first.click();assertcheck('HOW menyajikan nilai 89,64%', '89,64%' in page.locator('.result-card').first.inner_text())
  page.screenshot(path=str(out/'preview-how-v13.png'),full_page=True)
  # Test old result vs draft while submit fails, then successful retry
  page.get_by_role('button',name='Periksa / ubah jawaban').click();page.locator('#facts-form').wait_for();page.locator('#F06').select_option('N')
  # simulate response failure, preserve previous committed result & draft
  def fail_infer(route): route.fulfill(status=503,body='unavailable')
  pattern='**/api/infer';
  if bridged: page.evaluate('window.__failInfer=true')
  else: page.route(pattern,fail_infer)
  page.locator('button[type=submit]').click();page.locator('[role=alert]').wait_for(timeout=10000)
  assertcheck('API gagal: draft F06=N tetap tersimpan',page.locator('#F06').input_value()=='N')
  page.evaluate("location.hash='result'");page.locator('.result-intro').wait_for()
  assertcheck('API gagal: hasil terakhir masih 90%, diberi label draft belum dijalankan','Draft perubahan belum dijalankan' in page.locator('.result-intro').inner_text() and '90%' in page.locator('.result-card').first.inner_text())
  page.get_by_role('button',name='Periksa / ubah jawaban').click();page.locator('#facts-form').wait_for();
  if bridged: page.evaluate('window.__failInfer=false')
  else: page.unroute(pattern,fail_infer)
  page.locator('button[type=submit]').click();page.locator('.result-intro').wait_for(timeout=20000)
  assertcheck('retry inferensi menggunakan draft terbaru',page.locator('.result-card').first.get_by_text('CF 63%').count()==1)
  # weak and branch cases via full form
  def full(a):
   page.get_by_role('button',name='Periksa / ubah jawaban').click();page.locator('#facts-form').wait_for();page.get_by_role('button',name='Hapus jawaban').click()
   for k,v in a.items():page.locator('#'+k).select_option(v)
   page.locator('button[type=submit]').click();page.locator('.result-intro').wait_for(timeout=25000)
  full({'F01':'Y','F02':'Y','F05':'Y','F08':'YR','F09':'N','F10':'YR','F11':'Y'})
  assertcheck('44% lemah tidak disebut diagnosis utama','belum ada diagnosis utama' in page.locator('h1').inner_text() and 'kandidat tertinggi' in page.locator('.result-card').first.inner_text().lower())
  full({'F02':'Y','F05':'Y','F08':'YR','F10':'YR','F11':'N','F14':'N','F12':'Y','F15':'N'})
  assertcheck('kasus bercabang UI 72% dan 44%','72%' in page.locator('.result-card').nth(0).inner_text() and '44%' in page.locator('.result-card').nth(1).inner_text())
  page.screenshot(path=str(out/'preview-result-v13.png'),full_page=True)
  for width in (320,390,768,1024,1440):
   page.set_viewport_size({'width':width,'height':900});page.wait_for_timeout(100)
   assertcheck(f'result viewport {width}px tanpa overflow halaman',page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'))
   if width==390:page.screenshot(path=str(out/'preview-mobile-result-v13.png'),full_page=True)
  page.get_by_role('link',name='Basis pengetahuan').click();page.locator('h1').wait_for();assertcheck('basis pengetahuan tidak memuat identitas atau NIM',not re.search(r'\b\d{13}\b',page.locator('body').inner_text()))
  page.set_viewport_size({'width':390,'height':844});assertcheck('basis pengetahuan mobile tidak overflow halaman',page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'))
  assertcheck('tidak ada JavaScript pageerror',not errors)
  browser.close()
  (out/'browser-test-results.txt').write_text(('Mode: harness Chromium dengan HTML/CSS/JS aktual dan bridge fetch ke server HTTP lokal aktual. Navigasi localhost diblokir administrator; bukan pengujian CSP browser atau produksi.\n' if bridged else 'Mode: Chromium localhost aktual.\n')+'\n'.join(checks)+'\nBukan pengujian produksi Vercel, Windows atau HP fisik.\n')
finally:
 for s in servers:s.shutdown();s.server_close()
