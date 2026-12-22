#json,uuid,generate series and arrays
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
CREATE TEMP TABLE users (id uuid PRIMARY KEY DEFAULT uuidv7(),name text,tags text[]);
CREATE TEMP TABLE orders(id serial,user_name text,amount int,items jsonb,day date);
INSERT INTO users (name, tags) VALUES ('Asha', '{new}'), ('Ravi', '{}');
INSERT INTO orders (user_name, amount, items, day) VALUES
 ('Asha', 500, '[{"name":"pen"},{"name":"book"}]', '2026-12-01'),
 ('Asha', 200, '[{"name":"bag"}]', '2026-12-03');""")

run("1 nest","SELECT user_name,jsonb_agg(jsonb_build_object('id',id,'amount',amount)) FROM orders GROUP BY user_name")
run("2 unpack","SELECT user_name,item->>'name' FROM orders,jsonb_array_elements(items) AS item")
run('3 array',"""
UPDATE users SET tags=array_append(tags,'vip') WHERE name='Asha'
RETURNING name,tags""")
run("4 calender","""SELECT d::date, COALESCE(SUM(o.amount), 0)
FROM generate_series('2026-12-01'::timestamp, '2026-12-03', '1 day') AS d
LEFT JOIN orders o ON o.day = d::date
GROUP BY d
ORDER BY d""")
run("5 uuid","SELECT name,id,uuid_extract_timestamp(id)::date FROM users")