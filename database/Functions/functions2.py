#LIKE,Aggregate,date and time 
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()
conn = psycopg2.connect(os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5432/postgres"))
conn.autocommit = True
cur = conn.cursor()

def run(label, sql):
    cur.execute(sql)
    print(f"\n{label}")
    for row in cur.fetchall():
        print("  ", row)

cur.execute("""
    CREATE TEMP TABLE orders (
        id int, customer text, status text, total int, created_at timestamptz
    );
    INSERT INTO orders VALUES
        (1, 'Asha',  'paid',    100, now() - interval '1 day'),
        (2, 'Asha',  'pending', 200, now() - interval '3 days'),
        (3, 'ashar',  'paid',     50, now() - interval '10 days'),
        (4, 'Ravi',  'pending', 300, now() - interval '2 days'),
        (5, 'Ravi',  'pending',  80, now() - interval '40 days');
""")

run("1A Like","SELECT id,customer FROM orders WHERE customer LIKE 'As%'")

run("2 FILTER","SELECT customer,count(*),count(*) FILTER(WHERE status='paid'),coalesce(sum(total) FILTER (WHERE status='paid')) FROM orders GROUP BY customer")

run("3 string_agg","SELECT customer,string_agg(status,', ' ORDER BY id) FROM orders GROUP BY customer ")

run("4 last 7 days","SELECT id,customer FROM orders WHERE created_at>=now()-interval '7 days'")

run("5 per month","SELECT date_trunc('month',created_at AT TIME ZONE 'Asia/Kolkata')::date AS month,count(*) FROM orders GROUP BY month ORDER BY month")

conn.close()