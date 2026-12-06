#Row level security
import psycopg2
import os
from dotenv import load_dotenv
load_dotenv()

DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/postgres")
def connect():
    return psycopg2.connect(DB_URL)
conn=connect()
conn.autocommit=True
cur=conn.cursor()

def run(label, sql, params=None):
    print(f"\n{label}")
    try:
        cur.execute(sql, params)
        if cur.description:
            print("  rows:", cur.fetchall())
        else:
            print("  ok, rows affected:", cur.rowcount)
    except psycopg2.Error as e:
        print("  ERROR:", str(e).strip())

#Who is making the request
def become(user):
    cur.execute("RESET ROLE")
    cur.execute("SET ROLE app_user")
    cur.execute("SELECT set_config('app.user',%s,false)",(user,))

cur.execute("RESET ROLE")
cur.execute("DROP TABLE IF EXISTS notes")
cur.execute("""
DO $$ BEGIN
IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='app_user') THEN
CREATE ROLE app_user;
END IF;
END $$;
""")#checking if the app_user is already there
cur.execute("""CREATE TABLE notes (
    id serial PRIMARY KEY,
    owner text,
    body text,
    deleted boolean DEFAULT false
)""")
cur.execute("""
INSERT INTO notes (owner, body) VALUES
 ('alice','alice note 1'), ('alice','alice note 2'),
 ('bob','bob note 1'),     ('bob','bob note 2')""")

cur.execute("GRANT SELECT,UPDATE,DELETE,INSERT ON notes TO app_user")
cur.execute("GRANT USAGE ON SEQUENCE notes_id_seq TO app_user")


#RLS,no policy
run("1A owner, RLS still off", "SELECT id, owner FROM notes ORDER BY id")#Table owners
cur.execute("ALTER TABLE notes ENABLE ROW LEVEL SECURITY")
run("1B owner, RLS on, no policy", "SELECT id, owner FROM notes ORDER BY id")#Table owners
become("alice")
run("1C alice,RLS on ,no policy","SELECT id,owner FROM notes ORDER BY id")#now a user tries to access it

#USING(User's can only see and edit their current rows)
cur.execute("RESET ROLE")
cur.execute("""CREATE POLICY own_notes ON notes USING (owner=current_setting('app.user',true))""")
become('alice')
run("2A alice sees", "SELECT id, owner FROM notes ORDER BY id")
become("bob")
run("2B bob sees", "SELECT id, owner FROM notes ORDER BY id")
run("2C bob asks for alice rows directly","SELECT id,owner FROM notes WHERE owner='alice'")#bob asking for alice rows

#USING+WITH CHECK
become("alice")
run("3A alice inserts her own note",
    "INSERT INTO notes(owner,body) VALUES ('alice','new one')")
run("3B alice inserts a note owned by bob",
    "INSERT INTO notes (owner, body) VALUES ('bob', 'fake')")
run("3C alice updates bob's note",
    "UPDATE notes SET body='hacked' WHERE owner ='bob'")
run("3D alice gives her note away to bob",
    "UPDATE notes SET owner='bob' WHERE id=1")
run("3E alice deletes bob's notes","DELETE FROM notes WHERE owner='bob'")

#RESTRICTIVE POLICY(deleting notes and asking to read it)
cur.execute("RESET ROLE")
cur.execute("UPDATE notes SET deleted=true WHERE owner='bob' AND body='bob note 2'")
cur.execute("""
CREATE policy hide_deleted ON notes
AS RESTRICTIVE FOR SELECT
USING (NOT deleted)""")
become('bob')
run("4A bob sees(one of his notes is soft-deleted)",
    "SELECT id,owner,body,deleted FROM notes ORDER BY id")#Bobs asks for his notes

cur.execute("RESET ROLE")
cur.execute("DROP TABLE notes")
cur.execute("DROP OWNED BY app_user")
cur.execute("DROP ROLE app_user")
conn.close()
