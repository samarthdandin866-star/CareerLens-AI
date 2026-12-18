"""Unit and live HTTP integration tests. Run from project root: python -m unittest discover -s tests -v"""
import base64
import io
import json
from pathlib import Path
import tempfile
import threading
import unittest
import urllib.request
import urllib.error
import http.cookiejar
import zipfile
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import engine
import server
from pypdf import PdfReader

SAMPLE=(Path(__file__).resolve().parents[1]/'demo'/'sample_resume.txt').read_text(encoding='utf-8')

class EngineTests(unittest.TestCase):
    def test_skill_boundaries(self):
        actual=engine.extract_skills('JavaScript, C++, C#, React.js, Node.js, SQL and Git.')
        self.assertIn('JavaScript',actual); self.assertIn('C++',actual); self.assertIn('C#',actual)
        self.assertNotIn('Java',actual); self.assertNotIn('C',actual)
        self.assertIn('React',actual); self.assertIn('Node.js',actual)
    def test_tfidf(self):
        self.assertAlmostEqual(engine.tfidf_similarity('python sql data','python sql data'),1)
        self.assertEqual(engine.tfidf_similarity('python','excel'),0)
        self.assertEqual(engine.tfidf_similarity('','excel'),0)
    def test_role_analysis(self):
        result=engine.analyze(SAMPLE,'frontend')
        self.assertEqual(result['matched'],['HTML','CSS','JavaScript','Git','Testing'])
        self.assertEqual(result['missing'],['React','REST APIs','HTML Accessibility'])
        self.assertEqual(result['coverage'],62)
        self.assertEqual(result['fit'],round(.8*result['coverage']+.2*result['similarity']))
        self.assertEqual(result['ats'],100)
        self.assertEqual(len(result['roadmap']),3)
    def test_custom_analysis(self):
        r=engine.analyze(SAMPLE,'custom','We are seeking a Python, SQL and Docker developer.','Backend Intern')
        self.assertEqual(r['role'],'Backend Intern'); self.assertEqual(r['matched'],['Python','SQL']);self.assertEqual(r['missing'],['Docker'])
        r=engine.analyze(SAMPLE,'custom','Seeking a friendly and motivated office colleague to assist scheduling.','Office Assistant')
        self.assertIsNone(r['coverage'])
        self.assertEqual(r['fit'],r['similarity'])
    def test_short_or_invalid(self):
        for args in [('x','frontend'),(SAMPLE,'unknown'),(SAMPLE,'custom','short')]:
            with self.assertRaises(ValueError): engine.analyze(*args)
    def test_txt_and_docx(self):
        encoded=base64.b64encode(SAMPLE.encode()).decode()
        self.assertEqual(engine.extract_document('sample.txt',encoded),SAMPLE)
        raw=io.BytesIO()
        with zipfile.ZipFile(raw,'w') as z:
            z.writestr('word/document.xml','<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Python developer with experience in JavaScript and SQL.</w:t></w:r></w:p></w:body></w:document>')
        self.assertIn('Python developer',engine.extract_document('sample.docx',base64.b64encode(raw.getvalue()).decode()))
        with self.assertRaises(ValueError): engine.extract_document('resume.exe',encoded)
        with self.assertRaises(ValueError): engine.extract_document('resume.pdf','horrible')
    def test_pdf_report_and_extraction(self):
        r={**engine.analyze(SAMPLE,'frontend'),'created':'2026-12-18T10:00:00+00:00'}
        pdf=server.pdf_report(r); reader=PdfReader(io.BytesIO(pdf))
        content=' '.join(p.extract_text() for p in reader.pages)
        self.assertIn('CareerLens',content);self.assertIn('React',content)
        self.assertIn('CareerLens',engine.extract_document('resume.pdf',base64.b64encode(pdf).decode()))
    def test_interview(self):
        qs=engine.questions('frontend');self.assertEqual(len(qs),5)
        r=engine.grade_answer('frontend',0,'I would use media queries, Flexbox, Grid and the viewport meta tag for responsive layouts.')
        self.assertEqual(len(r['matched']),4);self.assertGreater(r['score'],80)
        with self.assertRaises(ValueError):engine.grade_answer('frontend',99,'I have an answer')

class APITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.httpd=server.make_server(0,Path(cls.tmp.name)/'test.db')
        cls.thread=threading.Thread(target=cls.httpd.serve_forever,daemon=True);cls.thread.start()
        cls.url='http://127.0.0.1:'+str(cls.httpd.server_port)
    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown();cls.httpd.server_close();cls.thread.join();cls.tmp.cleanup()
    def setUp(self): self.client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    def req(self,path,data=None,expected=200,opener=None):
        opener=opener or self.client;req=urllib.request.Request(self.url+path,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json'} if data is not None else {})
        try: res=opener.open(req)
        except urllib.error.HTTPError as exc: res=exc
        with res:
            self.assertEqual(res.code,expected)
            body=res.read()
            return json.loads(body) if 'application/json' in res.headers.get('Content-Type','') else body
    def test_unauthenticated_and_static(self):
        self.assertIn(b'CareerLens AI',self.req('/'))
        self.assertEqual(self.req('/api/me')['user'],None)
        self.req('/api/history',expected=401)
        self.req('/api/analyze',{'role_id':'frontend','text':SAMPLE},expected=401)
    def test_account_and_isolation(self):
        self.req('/api/register',{'name':'Student One','email':'student@test.com','password':'Password123'})
        self.req('/api/register',{'name':'Student One','email':'student@test.com','password':'Password123'},expected=409)
        self.assertEqual(self.req('/api/me')['user']['name'],'Student One')
        self.req('/api/logout',{})
        self.req('/api/login',{'email':'student@test.com','password':'wrong'},expected=401)
        self.req('/api/login',{'email':'student@test.com','password':'Password123'})
        record=self.req('/api/analyze',{'role_id':'frontend','text':SAMPLE})['result'];rid=record['id']
        self.assertEqual(len(self.req('/api/history')['history']),1)
        self.assertEqual(self.req(f'/api/analyses/{rid}')['result']['fit'],record['fit'])
        self.assertTrue(self.req(f'/api/analyses/{rid}/report').startswith(b'%PDF-1.4'))
        other=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.req('/api/demo',{},opener=other)
        self.assertEqual(self.req('/api/history',opener=other)['history'],[])
        self.req(f'/api/analyses/{rid}',expected=404,opener=other)
        self.req('/api/history/delete',{'id':rid,'kind':'analysis'},opener=other)
        self.assertEqual(len(self.req('/api/history')['history']),1)
        self.req('/api/history/delete',{'id':rid,'kind':'analysis'})
        self.assertEqual(self.req('/api/history')['history'],[])
    def test_demo_upload_custom_interview(self):
        self.req('/api/demo',{})
        self.assertEqual(len(self.req('/api/roles')['roles']),7)
        self.assertIn('Aarav',self.req('/api/sample')['text'])
        data=base64.b64encode(SAMPLE.encode()).decode()
        self.assertEqual(self.req('/api/extract',{'filename':'test.txt','content':data})['text'],SAMPLE)
        self.req('/api/extract',{'filename':'x.exe','content':data},expected=400)
        self.req('/api/analyze',{'role_id':'custom','text':SAMPLE,'title':'Developer','description':'Seeking Python and Docker experience for a junior developer.'})
        self.req('/api/analyze',{'role_id':'frontend','text':'tiny'},expected=400)
        self.assertEqual(len(self.req('/api/interview/frontend')['questions']),5)
        attempt=self.req('/api/interview/answer',{'role_id':'frontend','question_id':0,'answer':'Use media queries, grid, flexbox and viewport settings.'})['feedback']
        self.assertGreater(attempt['score'],80)
        self.assertEqual(len(self.req('/api/history')['attempts']),1)
        self.req('/api/history/delete',{'id':attempt['id'],'kind':'attempt'})
        self.assertEqual(self.req('/api/history')['attempts'],[])
    def test_bad_input(self):
        self.req('/api/register',{'name':'S','email':'bad','password':'1'},expected=400)
        self.req('/api/demo',{})
        self.req('/api/interview/answer',{'role_id':'invalid','question_id':0,'answer':'some content'},expected=400)
        self.req('/api/analyze',{'role_id':'custom','text':SAMPLE,'description':''},expected=400)

    def test_browser_origin_and_static_types(self):
        with self.client.open(self.url+'/') as response:
            self.assertEqual(response.headers.get('Referrer-Policy'),'same-origin')
        for asset,ctype in [('/styles.css','text/css'),('/app.js','application/javascript'),('/favicon.svg','image/svg+xml')]:
            with self.client.open(self.url+asset) as response:
                self.assertEqual(response.headers.get_content_type(),ctype)
        for origin,site in [('null','same-origin'),('https://example.invalid','cross-site'),(self.url,'same-site')]:
            req=urllib.request.Request(self.url+'/api/demo',data=b'{}',headers={'Content-Type':'application/json','Origin':origin,'Sec-Fetch-Site':site})
            with self.assertRaises(urllib.error.HTTPError) as error:self.client.open(req)
            self.assertEqual(error.exception.code,403)
        req=urllib.request.Request(self.url+'/api/demo',data=b'{}',headers={'Content-Type':'application/json','Origin':self.url,'Sec-Fetch-Site':'same-origin'})
        with self.client.open(req) as response:
            self.assertEqual(response.status,200)
            self.assertEqual(json.loads(response.read())['user']['name'],'Demo Student')

    def test_pdf_docx_file_api(self):
        self.req('/api/demo',{})
        for suffix in ('pdf','docx'):
            sample=Path(__file__).resolve().parents[1]/'demo'/('sample_resume.'+suffix)
            value=base64.b64encode(sample.read_bytes()).decode()
            extracted=self.req('/api/extract',{'filename':sample.name,'content':value})['text']
            self.assertIn('Aarav Kulkarni',extracted)
            result=self.req('/api/analyze',{'role_id':'frontend','text':extracted})['result']
            self.assertEqual(result['fit'],52)

if __name__=='__main__': unittest.main()
