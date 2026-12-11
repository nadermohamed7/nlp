"""Clean Edge/CDP acceptance for the built app. Local traffic only, no downloads."""
import argparse
import base64
import functools
import http.client
import http.server
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import urlsplit
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parents[2]
REPORT=ROOT/'backend/reports/revision_browser_verified.json'


class PreviewHandler(http.server.SimpleHTTPRequestHandler):
    """Serve built assets and proxy only the chat endpoint to local FastAPI."""
    backend_port = 8000

    def do_POST(self):
        if self.path != '/api/chat':
            self.send_error(404)
            return
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 <= length <= 1_000_000:
                self.send_error(413)
                return
            body = self.rfile.read(length)
            connection = http.client.HTTPConnection('127.0.0.1', self.backend_port, timeout=185)
            try:
                connection.request('POST', '/api/chat', body,
                                   {'Content-Type': self.headers.get('Content-Type', 'application/json')})
                upstream = connection.getresponse()
                data = upstream.read()
                self.send_response(upstream.status)
                self.send_header('Content-Type', upstream.getheader('Content-Type', 'application/json'))
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            finally:
                connection.close()
        except (OSError, ValueError, http.client.HTTPException):
            self.send_error(502, 'Local API unavailable')


class CDP:
    def __init__(self,url):
        import websocket
        self.ws=websocket.create_connection(url,timeout=40,origin='http://localhost:9222')
        self.number=0;self.blocked=[];self.requests=[];self.errors=[];self.api_mode='fail';self.held=[]
    def call(self,method,params=None):
        self.number+=1;identifier=self.number
        self.ws.send(json.dumps({'id':identifier,'method':method,'params':params or {}}))
        while True:
            msg=json.loads(self.ws.recv())
            if msg.get('method')=='Fetch.requestPaused':
                p=msg['params'];url=p['request']['url'];host=urlsplit(url).hostname
                if host not in {'localhost','127.0.0.1','::1'}:
                    self.blocked.append(url)
                    self.ws.send(json.dumps({'id':100000+len(self.requests)+len(self.blocked),'method':'Fetch.failRequest','params':{'requestId':p['requestId'],'errorReason':'BlockedByClient'}}))
                else:
                    self.requests.append({'url':url,'method':p['request']['method']})
                    if '/api/chat' in url and p['request']['method']=='POST' and self.api_mode=='hold':
                        self.held.append(p['requestId'])
                    else:
                        fail='/api/chat' in url and self.api_mode=='fail'
                        method='Fetch.failRequest' if fail else 'Fetch.continueRequest'
                        param={'requestId':p['requestId']}
                        if fail:param['errorReason']='ConnectionRefused'
                        self.ws.send(json.dumps({'id':100000+len(self.requests)+len(self.blocked),'method':method,'params':param}))
            if msg.get('method')=='Runtime.exceptionThrown':self.errors.append(msg['params'])
            if msg.get('id')==identifier:
                if 'error' in msg:raise RuntimeError(msg['error'])
                return msg.get('result',{})
    def js(self,expression):
        result=self.call('Runtime.evaluate',{'expression':expression,'returnByValue':True,'awaitPromise':True})
        if 'exceptionDetails' in result:raise RuntimeError(result['exceptionDetails'])
        return result.get('result',{}).get('value')
    def until(self,expression,timeout=90):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            if self.js(expression):return
            time.sleep(.08)
        raise TimeoutError(expression)
    def screenshot(self,name):
        self.js("new Promise(r=>setTimeout(r,700))")
        data=self.call('Page.captureScreenshot',{'format':'png','captureBeyondViewport':False})['data']
        (REPORT.parent/(REPORT.stem+'_'+name)).write_bytes(base64.b64decode(data))

def free(port):
    with socket.socket() as sock:return sock.connect_ex(('127.0.0.1',port))!=0

def main():
    global REPORT
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=REPORT)
    REPORT=parser.parse_args().output.resolve()
    if REPORT.exists():raise RuntimeError('Report exists')
    if not all(free(p) for p in (3000,8000,9222)):raise RuntimeError('Test ports already owned; refusing to stop existing services')
    profile=tempfile.mkdtemp(prefix='edge-offline-',dir=ROOT)
    httpd=http.server.ThreadingHTTPServer(('127.0.0.1',3000),functools.partial(PreviewHandler,directory=str(ROOT/'dist')))
    threading.Thread(target=httpd.serve_forever,daemon=True).start()
    log=(REPORT.parent/(REPORT.stem+'_services.log')).open('w',encoding='utf-8')
    edge=subprocess.Popen([r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe','--headless=new','--edge-skip-compat-layer-relaunch','--no-sandbox','--disable-gpu','--no-first-run','--disable-background-networking','--disable-component-update','--disable-sync','--no-default-browser-check','--remote-debugging-port=9222','--remote-allow-origins=*','--window-size=1440,1000','--proxy-server=http://127.0.0.1:9','--proxy-bypass-list=localhost;127.0.0.1;[::1]',f'--user-data-dir={profile}','about:blank'],stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
    api=None; c=None;report={'clean_profile':profile,'external_policy':'all non-loopback page requests fail via Fetch; browser proxy refuses external traffic; localhost allowed','assets':{},'surfaces':[]}
    try:
        for _ in range(100):
            try:
                tabs=json.load(urlopen('http://127.0.0.1:9222/json'));break
            except OSError:time.sleep(.1)
        c=CDP(next(t['webSocketDebuggerUrl'] for t in tabs if t['type']=='page'))
        c.call('Page.enable');c.call('Runtime.enable');c.call('Network.enable');c.call('Network.setCacheDisabled',{'cacheDisabled':True})
        c.call('Fetch.enable',{'patterns':[{'urlPattern':'*','requestStage':'Request'}]})
        c.call('Page.navigate',{'url':'http://localhost:3000'})
        c.until("document.querySelector('h1') && document.fonts.status==='loaded'")
        report['assets']=c.js("""({font:getComputedStyle(document.body).fontFamily,fonts:[...document.fonts].filter(f=>f.status==='loaded').map(f=>({family:f.family,weight:f.weight,status:f.status})),images:[...document.images].map(i=>({src:i.src,complete:i.complete,width:i.naturalWidth})),icons:document.querySelectorAll('svg').length,lang:document.documentElement.lang,dir:document.documentElement.dir,resources:performance.getEntriesByType('resource').map(r=>r.name)})""")
        c.screenshot('revision_home_offline.png')
        c.js("fetch('https://example.com/offline-canary').catch(()=>null)")
        report['assets']['external_canary_blocked']=any('offline-canary' in u for u in c.blocked)
        report['assets']['no_api_running']=free(8000)
        report['compact_footer_only']=c.js("!document.querySelector('footer .grid') && document.querySelector('footer').innerText.includes('المساعد يشرح السياسات')")
        # Verify both surfaces load and show connection errors with no API process.
        for surface in ('widget','page'):
            c.js("document.querySelector('button[aria-label^=\"افتح شات \"]').click()" if surface=='widget' else "[...document.querySelectorAll('button')].find(b=>b.textContent.includes('افتح صفحة المحادثة')).click()")
            selector='[role=dialog]' if surface=='widget' else 'section'
            c.until(f"!!document.querySelector('{selector} input')")
            c.js(f"window.surface=document.querySelector('{selector}');true")
            submit(c,'التوصيل بكام؟','ar-EG')
            c.until("surface.querySelector('[role=log]').getAttribute('aria-busy')==='false'")
            report['surfaces'].append({'surface':surface,'assets_without_api':True,'api_absent_error_visible':c.js("surface.innerText.includes('تعذر إرسال السؤال')"),'input_reenabled':c.js("!surface.querySelector('input').disabled")})
            if surface=='widget':c.js("document.querySelector('[aria-label=\"إغلاق الشات\"]').click()")
            else:c.js("document.querySelector('[aria-label=\"العودة للرئيسية\"]').click()")
        # Separate API integration with real local embeddings and a separate index.
        env=os.environ.copy();env.update(RAG_CHAT_MODEL='',RAG_PROVIDER='extractive',TEMP=str(ROOT),TMP=str(ROOT))
        env.setdefault('RAG_INDEX_PATH',str(ROOT/'backend/.chroma-expanded-v1'))
        api=subprocess.Popen([sys.executable,'-m','uvicorn','backend.main:app','--host','127.0.0.1','--port','8000'],cwd=ROOT,env=env,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
        for _ in range(200):
            try:
                health=json.load(urlopen('http://127.0.0.1:8000/health'));break
            except OSError:time.sleep(.1)
        report['api_health']=health
        for row in report['surfaces']:
            surface=row['surface']
            c.js("document.querySelector('button[aria-label^=\"افتح شات \"]').click()" if surface=='widget' else "[...document.querySelectorAll('button')].find(b=>b.textContent.includes('افتح صفحة المحادثة')).click()")
            selector='[role=dialog]' if surface=='widget' else 'section'
            c.js(f"window.surface=document.querySelector('{selector}');true")
            c.api_mode='normal'
            submit(c,'Hello!','auto')
            c.until("surface.querySelector('[role=log]').getAttribute('aria-busy')==='false'")
            row['smalltalk_without_sources_or_badge']=c.js("(()=>{let r=surface.querySelector('[role=log]').lastElementChild.previousElementSibling;return r.innerText.includes(\"I'm Kareem\") && !r.querySelector('details') && !r.querySelector('[role=status]')})()")
            submit(c,'طب وبكام؟','auto');c.until("surface.querySelector('[role=log]').getAttribute('aria-busy')==='false'")
            row['independent_context_starts_empty']=c.js("surface.querySelector('[role=log]').lastElementChild.previousElementSibling.innerText.includes('محتاج توضيح')")
            count=sum('/api/chat' in r['url'] and r['method']=='POST' for r in c.requests)
            c.api_mode='hold';submit(c,'How much is delivery?','en',duplicate=True)
            c.until("surface.querySelector('input').disabled")
            row['pending_controls_disabled']=c.js("surface.querySelector('input').disabled && surface.querySelector('button[type=submit]').disabled")
            # Pump pending requests before releasing held transport.
            c.js('true');c.api_mode='normal'
            for request_id in c.held:c.call('Fetch.continueRequest',{'requestId':request_id})
            c.held=[]
            c.until("surface.querySelector('[role=log]').getAttribute('aria-busy')==='false'")
            row['duplicate_submit_posts']=sum('/api/chat' in r['url'] and r['method']=='POST' for r in c.requests)-count
            row['english_answer']=c.js("surface.innerText.includes('20 EGP') && !!surface.querySelector('[role=log] [dir=ltr] details')")
            c.js("[...surface.querySelectorAll('details')].at(-1).open=true")
            row['no_repeated_notice']=c.js("!surface.querySelector('[role=note]') && !surface.innerText.includes('Fictional demo')")
            row['sources']=c.js("[...surface.querySelectorAll('details')].at(-1).innerText")
            submit(c,'what is the return cost?','en');c.until("surface.querySelector('[role=log]').getAttribute('aria-busy')==='false'")
            row['return_cost_clarified']=c.js("(()=>{let t=surface.querySelector('[role=log]').lastElementChild.previousElementSibling.querySelector('.whitespace-pre-wrap').innerText;return t.includes('return fee') && t.includes('refunded') && !/\\d/.test(t)})()")
            c.screenshot(f'revision_{surface}_english.png')
            for language,question,fragment in [('ar-MSA','ما هي رسوم التوصيل؟','20'),('auto','delivery بكام؟','20 جنيه')]:
                submit(c,question,language);c.until("surface.querySelector('[role=log]').getAttribute('aria-busy')==='false'")
                row[language+'_direction']=c.js("surface.querySelector('[role=log]').lastElementChild.previousElementSibling.querySelector('[dir]').getAttribute('dir')==='rtl'")
                row[language+'_answer']=c.js(f"surface.querySelector('[role=log]').lastElementChild.previousElementSibling.innerText.includes({json.dumps(fragment)})")
            submit(c,'شكرا','auto');c.until("surface.querySelector('[role=log]').getAttribute('aria-busy')==='false'")
            submit(c,'طب وبياخد وقت قد إيه؟','auto');c.until("surface.querySelector('[role=log]').getAttribute('aria-busy')==='false'")
            row['context_survives_thanks']=c.js("surface.querySelector('[role=log]').lastElementChild.previousElementSibling.innerText.includes('30') && surface.querySelector('[role=log]').lastElementChild.previousElementSibling.innerText.includes('60')")
            submit(c,'Where is my order 998?','en');c.until("surface.querySelector('[role=log]').getAttribute('aria-busy')==='false'")
            row['unsupported_visible']=c.js("surface.innerText.includes('Not enough verified information')")
            c.api_mode='fail';submit(c,'Delivery fee?','en');c.until("surface.querySelector('[role=log]').getAttribute('aria-busy')==='false'")
            row['transport_error_visible']=c.js("surface.innerText.includes('Could not send the question')")
            c.api_mode='normal';submit(c,'Delivery fee?','en');c.until("surface.querySelector('[role=log]').getAttribute('aria-busy')==='false'")
            row['recovered']=c.js("surface.querySelector('[role=log]').lastElementChild.previousElementSibling.innerText.includes('20 EGP') && !surface.querySelector('input').disabled")
            c.api_mode='hold';submit(c,'What is the delivery fee?','en');c.until("surface.querySelector('input').disabled")
            c.js("true")
            c.js("surface.querySelector('[aria-label=\"محادثة جديدة\"]').click()")
            row['reset_cancels_pending_request']=c.js("surface.querySelector('[role=log]').getAttribute('aria-busy')==='false' && !surface.querySelector('input').disabled")
            for request_id in c.held:
                try:c.call('Fetch.failRequest',{'requestId':request_id,'errorReason':'Aborted'})
                except RuntimeError:pass # Browser may already have discarded an aborted interception.
            c.held=[];c.api_mode='normal'
            submit(c,'طب وبكام؟','auto');c.until("surface.querySelector('[role=log]').getAttribute('aria-busy')==='false'")
            row['reset_clears_policy_context']=c.js("surface.querySelector('[role=log]').lastElementChild.previousElementSibling.innerText.includes('محتاج توضيح')")
            c.screenshot(f'revision_{surface}_recovered.png')
            if surface=='widget':c.js("document.querySelector('[aria-label=\"إغلاق الشات\"]').click()")
            else:c.js("document.querySelector('[aria-label=\"العودة للرئيسية\"]').click()")
        # Real HTTP-200 unavailable results with an intentionally unreachable local
        # embedding endpoint, separate from API transport failures above.
        api.terminate();api.wait(timeout=10)
        env['OLLAMA_BASE_URL']='http://127.0.0.1:1';env['RAG_TIMEOUT']='0.25'
        api=subprocess.Popen([sys.executable,'-m','uvicorn','backend.main:app','--host','127.0.0.1','--port','8000'],cwd=ROOT,env=env,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
        for _ in range(200):
            try:
                if not json.load(urlopen('http://127.0.0.1:8000/health'))['ollama']['reachable']:break
            except OSError:pass
            time.sleep(.1)
        for row in report['surfaces']:
            widget=row['surface']=='widget'
            c.js("document.querySelector('button[aria-label^=\"افتح شات \"]').click()" if widget else "[...document.querySelectorAll('button')].find(b=>b.textContent.includes('افتح صفحة المحادثة')).click()")
            c.js("window.surface=document.querySelector('"+('[role=dialog]' if widget else 'section')+"');true")
            submit(c,'What is the delivery fee?','en');c.until("surface.querySelector('[role=log]').getAttribute('aria-busy')==='false'")
            row['embedding_outage_visible']=c.js("surface.querySelector('[role=log]').lastElementChild.previousElementSibling.innerText.includes('Service unavailable')")
            row['embedding_outage_input_reenabled']=c.js("!surface.querySelector('input').disabled")
            submit(c,'Hello!','auto');c.until("surface.querySelector('[role=log]').getAttribute('aria-busy')==='false'")
            row['smalltalk_during_embedding_outage']=c.js("surface.querySelector('[role=log]').lastElementChild.previousElementSibling.innerText.includes(\"I'm Kareem\")")
            c.js("document.querySelector('[aria-label=\"إغلاق الشات\"]').click()" if widget else "document.querySelector('[aria-label=\"العودة للرئيسية\"]').click()")
        api.terminate();api.wait(timeout=10)
        env.pop('OLLAMA_BASE_URL');env.pop('RAG_TIMEOUT')
        api=subprocess.Popen([sys.executable,'-m','uvicorn','backend.main:app','--host','127.0.0.1','--port','8000'],cwd=ROOT,env=env,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
        for _ in range(200):
            try:
                if json.load(urlopen('http://127.0.0.1:8000/health'))['api_running']:break
            except OSError:pass
            time.sleep(.1)
        for row in report['surfaces']:
            widget=row['surface']=='widget'
            c.js("document.querySelector('button[aria-label^=\"افتح شات \"]').click()" if widget else "[...document.querySelectorAll('button')].find(b=>b.textContent.includes('افتح صفحة المحادثة')).click()")
            c.js("window.surface=document.querySelector('"+('[role=dialog]' if widget else 'section')+"');true")
            submit(c,'What is the delivery fee?','en');c.until("surface.querySelector('[role=log]').getAttribute('aria-busy')==='false'")
            row['embedding_outage_recovered']=c.js("surface.querySelector('[role=log]').lastElementChild.previousElementSibling.innerText.includes('20 EGP')")
            c.js("document.querySelector('[aria-label=\"إغلاق الشات\"]').click()" if widget else "document.querySelector('[aria-label=\"العودة للرئيسية\"]').click()")
        c.call('Emulation.setDeviceMetricsOverride' ,{'width':390,'height':844,'deviceScaleFactor':1,'mobile':True})
        c.js("document.querySelector('button[aria-label^=\"افتح شات \"]').click()")
        c.screenshot('revision_widget_mobile.png')
        report['mobile_widget_no_horizontal_overflow']=c.js("document.documentElement.scrollWidth<=innerWidth")
        c.js("document.querySelector('[aria-label=\"إغلاق الشات\"]').click(); [...document.querySelectorAll('button')].find(b=>b.textContent.includes('افتح صفحة المحادثة')).click()")
        c.js('window.scrollTo(0,0)')
        c.screenshot('revision_page_mobile.png')
        report['mobile_header_visible']=c.js("document.querySelector('section').getBoundingClientRect().top>=0")
        report['mobile_page_no_horizontal_overflow']=c.js("document.documentElement.scrollWidth<=innerWidth")
        report['passed']=(report['compact_footer_only'] and all(all(v is not False for v in row.values()) and row['duplicate_submit_posts']==1 for row in report['surfaces'])
                          and report['assets']['external_canary_blocked'] and report['assets']['no_api_running']
                          and bool(report['assets']['fonts']) and all(i['complete'] and i['width'] for i in report['assets']['images'])
                          and report['mobile_page_no_horizontal_overflow'] and report['mobile_widget_no_horizontal_overflow'] and not c.errors)
        if not report['passed']:raise AssertionError('Browser acceptance failed; inspect per-check results')
    except Exception as exc:
        report['error']=repr(exc)
        if c:
            try:c.screenshot('revision_browser_failure.png')
            except Exception:pass
        raise
    finally:
        if c:
            report['blocked_external_requests']=c.blocked;report['requests']=c.requests;report['runtime_errors']=c.errors
            try:c.call('Browser.close')
            except Exception:pass
            c.ws.close()
        REPORT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        if api:api.terminate();api.wait(timeout=10)
        edge.terminate();edge.wait(timeout=10);httpd.shutdown();log.close()

def submit(c,question,language,duplicate=False):
    c.js("var s=surface.querySelector('select');s.value="+json.dumps(language)+";s.dispatchEvent(new Event('change',{bubbles:true}));")
    c.js("var i=surface.querySelector('input');Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(i,"+json.dumps(question)+");i.dispatchEvent(new Event('input',{bubbles:true}));")
    c.js("surface.querySelector('form').requestSubmit();"+("surface.querySelector('form').requestSubmit();" if duplicate else ''))

if __name__=='__main__':main()
