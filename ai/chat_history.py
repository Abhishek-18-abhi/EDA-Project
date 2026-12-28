"""Optional local SQLite persistence, isolated by random restore token."""
import sqlite3, json, io
from pathlib import Path
import pandas as pd
DB=Path(__file__).resolve().parents[1]/"data/chat_history.sqlite"

def connect():
    con=sqlite3.connect(DB,timeout=5)
    con.execute("CREATE TABLE IF NOT EXISTS messages (session TEXT, seq INTEGER, question TEXT, answer TEXT, sql TEXT, title TEXT, scope TEXT, csv TEXT, image BLOB, provider TEXT, PRIMARY KEY(session,seq))")
    if "provider" not in {row[1] for row in con.execute("PRAGMA table_info(messages)")} :
        con.execute("ALTER TABLE messages ADD COLUMN provider TEXT")
        con.commit()
    return con

def save(session,seq,message):
    a=message["answer"];t=a.get("table")
    with connect() as con:
        con.execute("INSERT OR REPLACE INTO messages (session, seq, question, answer, sql, title, scope, csv, image, provider) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (session,seq,message["question"],a["text"],a.get("sql",""),a.get("title",""),message.get("scope",""),t.to_csv(index=False) if t is not None else None,a.get("image"),a.get("provider","Saved result")))

def load(session):
    with connect() as con:
        rows=con.execute("SELECT question,answer,sql,title,scope,csv,image,provider FROM messages WHERE session=? ORDER BY seq",(session,)).fetchall()
    return [{"question":q,"scope":scope,"answer":{"text":a,"sql":s,"title":t,"table":pd.read_csv(io.StringIO(c)) if c else None,"image":img,"provider":provider or "Saved result"}} for q,a,s,t,scope,c,img,provider in rows]

def clear(session):
    with connect() as con:con.execute("DELETE FROM messages WHERE session=?",(session,))
