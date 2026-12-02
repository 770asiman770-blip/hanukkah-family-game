import os,time,json,secrets,threading
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
Q=['יום בשבוע','שם של ילד מהמשפחה','שם של מאכל בבית','משפט אופייני של אבא','עבודת בית שאמא עושה','בגד של אמא','שוקולד שיש למענדי במקרר','שם של חדר או מקום בבית','נושא שמעניין את יצחק','שם של מישהו שהיה פה בבית','מכשיר חשמלי בבית','ספר קודש בבית','מישהו מהעבודה של אבא','שיר שאוהבים להפעיל','משהו אחד שמוישי לא יודע','מפת שולחן בבית','כינוי של אחיין או אחיינית','שם של בית רפואה שמושקי הייתה בו','מילה שנוק יודע להגיד','מדינה שאבא או אמא היו','שם של מישהו מהמשפחה הגרעינית של מאירקה','מורה בצוות של אמא','מורה/משפיע של חיים זאב','מספר שקשור להדסה','שיר על חנוכה']
HOST=os.environ.get('HOST_TOKEN') or secrets.token_urlsafe(24)
lock=threading.RLock(); players={}; phase='lobby'; idx=-1; deadline=0; answers={}; game=0
class Handler(BaseHTTPRequestHandler):
 def send(self,data,status=200,kind='application/json; charset=utf-8'):
  b=json.dumps(data,ensure_ascii=False).encode() if isinstance(data,dict) else data
  self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
 def host(self):return secrets.compare_digest(self.headers.get('X-Host-Token',''),HOST)
 def tick(self):
  global phase
  if phase=='question' and time.time()>=deadline:phase='reveal'
 def do_GET(self):
  if self.path.split('?')[0]=='/':return self.send(Path(__file__).with_name('index.html').read_bytes(),kind='text/html; charset=utf-8')
  if self.path!='/state':return self.send({'error':'לא נמצא'},404)
  with lock:
   self.tick(); token=self.headers.get('X-Player-Token',''); self.send(dict(phase=phase,idx=idx,total=len(Q),question=Q[idx] if 0<=idx<len(Q) else '',remaining=max(0,deadline-time.time()),names=list(players.values()),count=len(answers),joined=token in players,answered=token in answers,host=self.host(),game=game,results=[dict(name=n,answer=answers.get(t)) for t,n in players.items()] if phase=='reveal' else []))
 def do_POST(self):
  global phase,idx,deadline,answers,game
  try:
   size=int(self.headers.get('Content-Length','0')); assert 0<=size<=16000; d=json.loads(self.rfile.read(size) or b'{}'); assert isinstance(d,dict)
  except Exception:return self.send({'error':'בקשה לא תקינה'},400)
  with lock:
   self.tick(); token=self.headers.get('X-Player-Token','')
   if self.path=='/join':
    name=str(d.get('name','')).strip()[:60]
    if phase!='lobby' or not name:return self.send({'error':'אפשר להצטרף בחדר ההמתנה בלבד'},400)
    if name in players.values():return self.send({'error':'השם כבר קיים, בחרו שם אחר'},400)
    if len(players)>=50:return self.send({'error':'החדר מלא'},400)
    t=secrets.token_urlsafe(24);players[t]=name;return self.send({'token':t})
   if self.path=='/answer':
    a=str(d.get('answer','')).strip()[:500]
    if phase!='question' or token not in players or token in answers or d.get('idx')!=idx or d.get('game')!=game or not a:return self.send({'error':'לא ניתן לשלוח תשובה כעת'},400)
    answers[token]=a;return self.send({'ok':True})
   if not self.host():return self.send({'error':'אין הרשאת מנהלת'},403)
   if self.path=='/reset':players.clear();answers={};idx=-1;phase='lobby';deadline=0;game+=1
   elif self.path=='/next' and ((phase=='lobby' and players) or phase=='reveal'):
    if idx+1==len(Q):phase='done'
    else:idx+=1;answers={};deadline=time.time()+20;phase='question'
   else:return self.send({'error':'הפעולה אינה זמינה'},400)
   self.send({'ok':True})
if __name__=='__main__':
 print('Server ready',flush=True);ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT','10000'))),Handler).serve_forever()
