import importlib.util,json,sys,os
from pathlib import Path
root=Path(__file__).parent
sys.path.insert(0,str(root/'backend'))
os.environ['DATABASE_URL']='postgresql+psycopg://audit:audit@127.0.0.1:1/audit?connect_timeout=1'
from fastapi.testclient import TestClient
from app.main import app
from app.db.session import engine
from app.db.base import Base
from app import models
from sqlalchemy import text
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateTable
from app.core.config import Settings
from app.core.security import decode_access_token,hash_password,verify_password
import jwt
client=TestClient(app)
result={'python':sys.version.split()[0]}
schema=client.get('/openapi.json').json()
result['openapiOperations']=[method.upper()+' '+p for p,v in schema['paths'].items() for method in v if method in ['get','post','put','patch','delete']]
try:
 with engine.connect() as con: con.execute(text('SELECT 1'))
 result['unavailableDbProbe']='unexpected success'
except Exception as exc: result['unavailableDbProbe']=type(exc).__name__
response=client.get('/api/v1/health')
result['healthWithUnavailableDb']={'status':response.status_code,'body':response.json()}
result['unimplementedSampleRoutes']={p:client.get(p).status_code for p in ['/api/v1/articles','/api/v1/tags','/api/v1/series','/api/v1/users/me']}
hash=hash_password('audit-local-password')
result['passwordHash']={'algorithm':'argon2' if hash.startswith('$argon2') else 'other','correct':verify_password('audit-local-password',hash),'wrong':verify_password('wrong',hash)}
settings=Settings(ENVIRONMENT='production',_env_file=None)
result['productionAcceptsDefaultSecret']=settings.JWT_SECRET_KEY=='dev-secret-key-change-in-production'
token=jwt.encode({'sub':'1','role':'ADMIN'},settings.JWT_SECRET_KEY,algorithm=settings.JWT_ALGORITHM)
try: result['jwtWithoutExpirationAccepted']=decode_access_token(token)=={'sub':'1','role':'ADMIN'}
except Exception: result['jwtWithoutExpirationAccepted']=False
spec=importlib.util.spec_from_file_location('extractor',root/'scripts/pa03_schema.py')
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
extracted=mod.extract()
differences=[]
for table in extracted['tables']:
 actual=Base.metadata.tables[table['name']]
 str(CreateTable(actual).compile(dialect=postgresql.dialect()))
 for col in table['columns']:
  a=actual.columns[col['name']]
  dtype=str(a.type.compile(dialect=postgresql.dialect()))
  if dtype=='TIMESTAMP WITH TIME ZONE':dtype='TIMESTAMPTZ'
  if dtype!=col['type'] or a.nullable!=col['nullable']:
   differences.append({'table':table['name'],'column':col['name'],'expected':[str(a.type),a.nullable],'extracted':[col['type'],col['nullable']]})
result['ormVsExtractorDifferences']=differences
result['ormCounts']={'tables':len(Base.metadata.tables),'columns':sum(len(t.columns) for t in Base.metadata.tables.values()),'foreignKeys':sum(len(t.foreign_keys) for t in Base.metadata.tables.values())}
(root/'backend-results.json').write_text(json.dumps(result,indent=2,ensure_ascii=False))
print(json.dumps(result,indent=2,ensure_ascii=False))
