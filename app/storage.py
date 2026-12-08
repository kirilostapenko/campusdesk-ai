import sqlite3
from contextlib import contextmanager
from app.models import Record
class Storage:
    def __init__(self,path):
        self.path=path; path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as c: c.execute('CREATE TABLE IF NOT EXISTS drafts(id TEXT PRIMARY KEY, owner TEXT NOT NULL, payload TEXT NOT NULL)')
    @contextmanager
    def connect(self):
        c=sqlite3.connect(self.path)
        try:
            with c: yield c
        finally: c.close()
    def save(self,record):
        with self.connect() as c: c.execute('INSERT INTO drafts VALUES(?,?,?)',(record.id,record.owner,record.model_dump_json()))
    def get(self,owner,id):
        with self.connect() as c: row=c.execute('SELECT payload FROM drafts WHERE owner=? AND id=?',(owner,id)).fetchone()
        return Record.model_validate_json(row[0]) if row else None
    def healthy(self):
        try:
            with self.connect() as c: c.execute('SELECT id FROM drafts LIMIT 1')
            return True
        except sqlite3.Error: return False
    def list(self,owner):
        with self.connect() as c: rows=c.execute('SELECT payload FROM drafts WHERE owner=? ORDER BY rowid DESC',(owner,)).fetchall()
        return [Record.model_validate_json(r[0]) for r in rows]
    def change(self,owner,id,summary=None):
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            row=c.execute('SELECT payload FROM drafts WHERE owner=? AND id=?',(owner,id)).fetchone()
            if not row: return None
            r=Record.model_validate_json(row[0])
            if summary is not None:
                if r.status=='confirmed': raise ValueError('confirmed')
                if r.original_summary is None: r.original_summary=r.draft.summary
                r.draft.summary=summary; r.edited=True
            else: r.status='confirmed'
            c.execute('UPDATE drafts SET payload=? WHERE id=? AND owner=?',(r.model_dump_json(),id,owner))
            return r
