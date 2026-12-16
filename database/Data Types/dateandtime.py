#Date and Time data types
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

def show(title, sql):
    print(f"\n--- {title}")
    cur.execute(sql)
    for row in cur.fetchall():
        print(row)

cur.execute("SET TIME ZONE 'Asia/Kolkata'")

cur.execute("CREATE TEMP TABLE t (plain timestamp, tz timestamptz)")
cur.execute("CREATE TEMP TABLE old_logs (id int, created_at timestamp)")
cur.execute("CREATE TEMP TABLE plans (name text, expires_at timestamptz)")
cur.execute("CREATE TEMP TABLE orders (id int, created_at timestamptz)")

cur.execute("INSERT INTO old_logs VALUES (1, '2026-12-16 10:00')")
cur.execute("""
    INSERT INTO orders VALUES
        (1, '2026-12-15 23:00'),
        (2, '2026-12-16 00:00'),
        (3, '2026-12-16 23:59'),
        (4, '2026-12-17 00:00')
""")
#which column changes after switching zone
cur.execute("INSERT INTO t VALUES ('2026-12-16 10:00', '2026-12-16 10:00')")
cur.execute("SET TIME ZONE 'UTC'")
show("1","SELECT plain::text,tz::text FROM t")
#use of AT TIME ZONE 
cur.execute("SET TIME ZONE 'Asia/Kolkata'")
show("2 auto", "SELECT id, created_at::timestamptz::text FROM old_logs")
show("2 told", "SELECT id, (created_at AT TIME ZONE 'UTC')::text FROM old_logs")
#interval and infinity
cur.execute("""
    INSERT INTO plans VALUES
        ('lifetime', 'infinity'),
        ('monthly',  now() + interval '30 days'),
        ('old', now()-interval '1 day')
""")
show("adding 3 plans","SELECT name FROM plans WHERE expires_at>now()")

show("4th test","SELECT id,created_at FROM orders WHERE created_at>= '2026-12-16' AND created_at< '2026-12-17'")