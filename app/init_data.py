from app.settings import Settings
from app.storage import Storage

def main():
    s=Settings.from_env()
    with Storage(s.db).connect() as c:
        c.execute('CREATE TABLE IF NOT EXISTS idempotency(owner TEXT, key TEXT, digest TEXT, id TEXT, PRIMARY KEY(owner,key))')
        c.execute('CREATE TABLE IF NOT EXISTS spend(day TEXT PRIMARY KEY, amount REAL)')
        c.execute('CREATE TABLE IF NOT EXISTS token_spend(day TEXT PRIMARY KEY, amount INTEGER)')
    print('Storage initialized')
if __name__=='__main__': main()
