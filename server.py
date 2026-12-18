"""CareerLens local HTTP and SQLite backend. Run: python server.py"""
import argparse
from datetime import datetime, timezone, timedelta
import hashlib
import hmac
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import re
import secrets
import sqlite3
import textwrap
from urllib.parse import urlparse
import webbrowser
from threading import Timer

import engine
BASE = Path(__file__).resolve().parent
DEFAULT_DB = BASE / 'data' / 'careerlens.db'
MAX_BODY = 8 * 1024 * 1024

def utcnow(): return datetime.now(timezone.utc).isoformat(timespec='seconds')

def password_hash(password, salt=None):
    salt=salt or secrets.token_hex(16)
    return salt + ':' + hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),210000).hex()

def verify_password(password, stored):
    return hmac.compare_digest(password_hash(password,stored.split(':')[0]),stored)

def token_hash(token): return hashlib.sha256(token.encode()).hexdigest()

class Database:
    def __init__(self,path):
        self.path=Path(path); self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as db:
            db.executescript('''
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL, guest INTEGER DEFAULT 0);
                CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, expires TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS analyses(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, created TEXT NOT NULL, title TEXT NOT NULL, result TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS attempts(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, created TEXT NOT NULL, role TEXT NOT NULL, result TEXT NOT NULL);
            ''')
    def connect(self):
        db=sqlite3.connect(self.path,timeout=10); db.row_factory=sqlite3.Row; db.execute('PRAGMA foreign_keys=ON'); return db
    def run(self,sql,params=()):
        with self.connect() as db:
            cur=db.execute(sql,params); return cur.lastrowid
    def rows(self,sql,params=()):
        with self.connect() as db: return [dict(r) for r in db.execute(sql,params)]
    def user(self,token):
        if not token: return None
        r=self.rows('SELECT users.id, name, email, guest FROM sessions JOIN users ON users.id=sessions.user_id WHERE sessions.token=? AND expires>?',(token_hash(token),utcnow()))
        return r[0] if r else None
    def session(self,uid):
        raw=secrets.token_urlsafe(32)
        self.run('DELETE FROM sessions WHERE expires <= ?',(utcnow(),))
        self.run('INSERT INTO sessions VALUES(?,?,?)',(token_hash(raw),uid,(datetime.now(timezone.utc)+timedelta(days=7)).isoformat(timespec='seconds')))
        return raw
    def record(self,uid,result):
        created=utcnow(); rid=self.run('INSERT INTO analyses(user_id,created,title,result) VALUES(?,?,?,?)',(uid,created,result['role'],json.dumps(result)))
        return {**result,'id':rid,'created':created}
    def analysis(self,uid,rid):
        r=self.rows('SELECT * FROM analyses WHERE id=? AND user_id=?',(rid,uid))
        return {**json.loads(r[0]['result']),'id':r[0]['id'],'created':r[0]['created']} if r else None
    def history(self,uid):
        rows=self.rows('SELECT id,created,title,result FROM analyses WHERE user_id=? ORDER BY id DESC LIMIT 100',(uid,))
        return [{'id':r['id'],'created':r['created'],'role':r['title'],'fit':json.loads(r['result'])['fit'],'ats':json.loads(r['result'])['ats']} for r in rows]
    def attempts(self,uid):
        rows=self.rows('SELECT id,created,role,result FROM attempts WHERE user_id=? ORDER BY id DESC LIMIT 100',(uid,))
        return [{**json.loads(r['result']),'id':r['id'],'created':r['created'],'role':r['role']} for r in rows]

def pdf_report(result):
    """Generate a valid, selectable-text PDF with standard PDF fonts and page breaks."""
    lines=[('CareerLens | Resume analysis report',18), (result['role'],15), ('Generated: '+result['created'][:10],10), ('',10),
      (f"Job-fit estimate: {result['fit']} / 100     Resume checklist: {result['ats']} / 100",12),
      (f"Skill coverage: {str(result['coverage']) + '%' if result['coverage'] is not None else 'Not available'}     Text similarity: {result['similarity']}%",10),
      ('Method: '+result['formula'],10), ('',10), ('Matched skills',13),(', '.join(result['matched']) or 'None detected',10),
      ('Missing skills',13),(', '.join(result['missing']) or 'None detected',10),('',10),('Resume checklist',13)]
    for c in result['checks']:
        lines.append((('PASS' if c['passed'] else 'IMPROVE')+' - '+c['label']+f" ({c['points']} points)",10))
        if not c['passed']: lines.append(('  '+c['tip'],10))
    lines += [('',10),('Suggested learning plan',13)]
    for step in result['roadmap']: lines.append((f"Week {step['week']} | {step['skill']}: {step['task']}",10))
    if not result['roadmap']: lines.append(('No missing catalog skills; practise projects and interview questions.',10))
    lines += [('',10),('Educational estimate only. Scores reflect keyword coverage and text similarity, not employer ATS results or hiring decisions.',9)]
    def escape(s): return s.encode('latin-1','replace').decode('latin-1').replace('\\','\\\\').replace('(','\\(').replace(')','\\)')
    pages=[]; cmds=[]; y=790
    for text,size in lines:
        for line in textwrap.wrap(text,width=max(35,int(95*10/size))) or ['']:
            if y<55: pages.append(cmds); cmds=[]; y=790
            cmds.append(f'BT /F1 {size} Tf 1 0 0 1 45 {y} Tm ({escape(line)}) Tj ET'); y-=size+7
    if cmds: pages.append(cmds)
    objs=[b'<< /Type /Catalog /Pages 2 0 R >>', b'', b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
    kids=[]
    for page in pages:
        pnum=len(objs)+1; snum=pnum+1; kids.append(f'{pnum} 0 R'); stream='\n'.join(page).encode('latin-1')
        objs.append(f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> /Contents {snum} 0 R >>'.encode()); objs.append(f'<< /Length {len(stream)} >>\nstream\n'.encode()+stream+b'\nendstream')
    objs[1]=f'<< /Type /Pages /Count {len(kids)} /Kids [{" ".join(kids)}] >>'.encode()
    output=bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n'); offsets=[0]
    for i,obj in enumerate(objs,1): offsets.append(len(output)); output.extend(f'{i} 0 obj\n'.encode()+obj+b'\nendobj\n')
    xref=len(output); output.extend(f'xref\n0 {len(offsets)}\n0000000000 65535 f \n'.encode())
    for offset in offsets[1:]: output.extend(f'{offset:010d} 00000 n \n'.encode())
    output.extend(f'trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode()); return bytes(output)

class Handler(BaseHTTPRequestHandler):
    server_version='CareerLens/1.0'
    @property
    def db(self): return self.server.db
    def cookie(self):
        try:
            c=SimpleCookie(self.headers.get('Cookie','')); return c['cl_session'].value if 'cl_session' in c else None
        except Exception: return None
    def respond(self,status,body,ctype='application/json; charset=utf-8',cookie=None,extra=None):
        if isinstance(body,(dict,list)): body=json.dumps(body,ensure_ascii=False).encode('utf-8')
        elif isinstance(body,str): body=body.encode('utf-8')
        self.send_response(status); self.send_header('Content-Type',ctype); self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Referrer-Policy','same-origin'); self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        if cookie is not None: self.send_header('Set-Cookie',cookie)
        if extra:
            for k,v in extra.items(): self.send_header(k,v)
        self.end_headers(); self.wfile.write(body)
    def error(self,status,message): self.respond(status,{'error':message})
    def payload(self):
        try: size=int(self.headers.get('Content-Length','0'))
        except ValueError: raise ValueError('Invalid request length.')
        if size<0 or size>MAX_BODY: raise ValueError('Request is too large (8 MB maximum).')
        if 'application/json' not in self.headers.get('Content-Type',''): raise ValueError('Expected a JSON request.')
        try: data=json.loads(self.rfile.read(size).decode('utf-8'))
        except (ValueError,UnicodeDecodeError): raise ValueError('Invalid JSON request.')
        if not isinstance(data,dict): raise ValueError('Expected a JSON object.')
        return data
    def local_origin(self):
        origin=self.headers.get('Origin'); host=self.headers.get('Host','')
        return (not origin or origin in (f'http://{host}', f'https://{host}')) and self.headers.get('Sec-Fetch-Site') not in ('cross-site','same-site')
    def issue_session(self,uid):
        token=self.db.session(uid); user=self.db.user(token)
        self.respond(200,{'user':user},cookie='cl_session='+token+'; Path=/; HttpOnly; SameSite=Strict; Max-Age=604800')
    def do_GET(self):
        try: self.get_route()
        except (ValueError,TypeError): self.error(400,'Invalid request.')
        except (BrokenPipeError,ConnectionResetError): pass
        except Exception as e: self.log_error('GET error: %s',type(e).__name__); self.error(500,'Something went wrong. Please try again.')
    def get_route(self):
        path=urlparse(self.path).path
        if path in ('/','/index.html','/app.js','/styles.css','/favicon.svg'):
            filename='index.html' if path=='/' else path[1:]; f=BASE/'static'/filename
            types={'.html':'text/html; charset=utf-8','.css':'text/css; charset=utf-8','.js':'application/javascript; charset=utf-8','.svg':'image/svg+xml'}
            self.respond(200,f.read_bytes(),types.get(f.suffix,'application/octet-stream')); return
        if path=='/api/health': self.respond(200,{'status':'ok'}); return
        user=self.db.user(self.cookie())
        if path=='/api/me': self.respond(200,{'user':user}); return
        if not user: self.error(401,'Please sign in first.'); return
        uid=user['id']
        if path=='/api/roles': self.respond(200,{'roles':[{'id':k,**v} for k,v in engine.ROLES.items()]}); return
        if path=='/api/sample': self.respond(200,{'text':(BASE/'demo'/'sample_resume.txt').read_text(encoding='utf-8')}); return
        if path=='/api/history': self.respond(200,{'history':self.db.history(uid),'attempts':self.db.attempts(uid)}); return
        match=re.fullmatch(r'/api/analyses/(\d+)(/report)?',path)
        if match:
            result=self.db.analysis(uid,int(match[1]))
            if not result: self.error(404,'Analysis not found.'); return
            if match[2]: self.respond(200,pdf_report(result),'application/pdf',extra={'Content-Disposition':f'attachment; filename="CareerLens_Report_{result["id"]}.pdf"'})
            else: self.respond(200,{'result':result})
            return
        match=re.fullmatch(r'/api/interview/([a-z]+)',path)
        if match and match[1] in (*engine.ROLES,'custom'):
            self.respond(200,{'questions':engine.questions(match[1])}); return
        self.error(404,'Not found.')
    def do_POST(self):
        try:
            if not self.local_origin(): self.error(403,'Request blocked. Reload the local application and retry.'); return
            self.post_route(self.payload())
        except (ValueError,TypeError) as e: self.error(400,str(e))
        except sqlite3.IntegrityError: self.error(409,'An account with that email already exists.')
        except (BrokenPipeError,ConnectionResetError): pass
        except Exception as e: self.log_error('POST error: %s',type(e).__name__); self.error(500,'Something went wrong. Please try again.')
    def post_route(self,data):
        path=urlparse(self.path).path
        if path=='/api/register':
            name=data.get('name',''); email=data.get('email',''); pw=data.get('password','')
            if not all(isinstance(x,str) for x in (name,email,pw)): raise ValueError('Use valid account details.')
            name=name.strip(); email=email.strip().lower()
            if not 2<=len(name)<=80: raise ValueError('Name must be 2–80 characters.')
            if len(email)>120 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email): raise ValueError('Enter a valid email address.')
            if not 8<=len(pw)<=128: raise ValueError('Password must be 8–128 characters.')
            uid=self.db.run('INSERT INTO users(name,email,password) VALUES(?,?,?)',(name,email,password_hash(pw))); self.issue_session(uid); return
        if path=='/api/login':
            email=data.get('email',''); pw=data.get('password','')
            if not isinstance(email,str) or not isinstance(pw,str) or len(pw)>128: raise ValueError('Invalid login details.')
            records=self.db.rows('SELECT * FROM users WHERE email=? AND guest=0',(email.strip().lower(),))
            if not records or not verify_password(pw,records[0]['password']): self.error(401,'Incorrect email or password.'); return
            self.issue_session(records[0]['id']); return
        if path=='/api/demo':
            uid=self.db.run('INSERT INTO users(name,email,password,guest) VALUES(?,?,?,1)',('Demo Student',secrets.token_hex(12)+'@demo.local',password_hash(secrets.token_urlsafe(32)))); self.issue_session(uid); return
        if path=='/api/logout':
            if self.cookie(): self.db.run('DELETE FROM sessions WHERE token=?',(token_hash(self.cookie()),))
            self.respond(200,{'ok':True},cookie='cl_session=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0'); return
        user=self.db.user(self.cookie())
        if not user: self.error(401,'Please sign in first.'); return
        uid=user['id']
        if path=='/api/extract': self.respond(200,{'text':engine.extract_document(data.get('filename'),data.get('content'))}); return
        if path=='/api/analyze':
            result=engine.analyze(data.get('text'),data.get('role_id'),data.get('description',''),data.get('title',''))
            self.respond(200,{'result':self.db.record(uid,result)}); return
        if path=='/api/interview/answer':
            rid=data.get('role_id')
            if rid not in (*engine.ROLES,'custom'): raise ValueError('Choose a valid interview role.')
            result=engine.grade_answer(rid,data.get('question_id'),data.get('answer'))
            role=engine.ROLES[rid]['title'] if rid in engine.ROLES else 'Custom job'; created=utcnow()
            aid=self.db.run('INSERT INTO attempts(user_id,created,role,result) VALUES(?,?,?,?)',(uid,created,role,json.dumps(result)))
            self.respond(200,{'feedback':{**result,'id':aid,'created':created,'role':role}}); return
        if path=='/api/history/delete':
            rid=data.get('id'); kind=data.get('kind','analysis')
            if not isinstance(rid,int) or kind not in ('analysis','attempt'): raise ValueError('Invalid history item.')
            table='analyses' if kind=='analysis' else 'attempts'
            self.db.run(f'DELETE FROM {table} WHERE id=? AND user_id=?',(rid,uid)); self.respond(200,{'ok':True}); return
        self.error(404,'Not found.')

def make_server(port=8000,db_path=DEFAULT_DB):
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler); server.db=Database(db_path); return server

if __name__=='__main__':
    parser=argparse.ArgumentParser(description='CareerLens local application'); parser.add_argument('--port',type=int,default=8000); parser.add_argument('--no-browser',action='store_true'); parser.add_argument('--db',default=str(DEFAULT_DB)); args=parser.parse_args()
    try: server=make_server(args.port,args.db)
    except OSError as e: raise SystemExit(f'Could not start on port {args.port}: {e}. Try python server.py --port 8001')
    url=f'http://127.0.0.1:{server.server_port}'; print(f'CareerLens running at {url}\nPress Ctrl+C to stop.',flush=True)
    if not args.no_browser: Timer(0.7,lambda:webbrowser.open(url)).start()
    try: server.serve_forever()
    except KeyboardInterrupt: print('\nServer stopped.')
    finally: server.server_close()
