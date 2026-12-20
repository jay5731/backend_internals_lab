#Ch9 practice: 9.4 String Functions + 9.18 Conditional Expressions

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
    CREATE TEMP TABLE users (
        id          int,
        first_name  text,
        middle_name text,
        last_name   text,
        email       text,
        phone       text,
        score       int,
        status      text
    )
""")
cur.execute("""
    INSERT INTO users VALUES
    (1, 'Jay',   NULL, 'Patel', '  Jay@Gmail.com ', '555-123-4567', 90,   'active'),
    (2, 'Asha',  'Rao', 'Mehta', 'asha@yahoo.com',   '555-987-6543', NULL, 'active'),
    (3, 'Ravi',  NULL, NULL,    'RAVI@gmail.com',    NULL,           40,   'banned'),
    (4, 'Meera', 'K',  'Shah',  'meera@gmail.com',   '555-000-1111', 75,   NULL)
""")
#Part 1 joining
run("1A ||","""SELECT id,first_name || ' '||last_name AS full_name FROM users ORDER BY id""")
run("1B concat_ws","""SELECT id,concat(' ',first_name,middle_name,last_name) AS full_name FROM users ORDER BY id""")

#Part b cleaning and splitting
run("1C split_part","""SELECT split_part(lower(trim(email)),'@','2') AS domain,count(*) FROM users GROUP BY 1 ORDER BY 2 DESC""")
run("1D replace + lpad", """
    SELECT id,
           replace(phone, '-', '') AS digits,
           'INV-' || lpad(id::text, 5, '0') AS invoice
    FROM users ORDER BY id
""")
#Format
run("3A %I quoting","SELECT format('%I','orders'),format('%I','Order Log')")
run('3B %L and %S with NULL',"SELECT format('%L',NULL::text),format('[%s]',NULL::text)")


run("4A CASE LABELS by score","""
SELECT id,score,
CASE WHEN score>=90 THEN 'high'
WHEN score>=50 THEN 'mid'
ELSE 'low' END AS level
FROM users ORDER BY id""")

run("4B  COALESCE (first non-NULL)",
    "SELECT id, COALESCE(status, 'unknown') AS status, COALESCE(score, 0) AS score FROM users ORDER BY id")

run("4C NULLIF","SELECT 10/NULLIF(0,0)")

run("4D GREATEST/LEAST","SELECT GREATEST(1,NULL,3),LEAST(5,NULL,2)")

cur.close()
conn.close()