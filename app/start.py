import uvicorn
from app.settings import Settings
if __name__=='__main__':
    s=Settings.from_env()
    uvicorn.run('app.main:create_app',factory=True,host=s.host,port=s.port,workers=1,reload=False)
