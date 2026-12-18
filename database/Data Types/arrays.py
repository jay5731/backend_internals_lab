#UUIDS and ARRAYS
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

def q(sql,params=None):
    cur.execute(sql,params)
    return cur.fetchall() if cur.description else []

def plan(sql):
    for(line,) in q("EXPLAIN (ANALYZE,COSTS OFF)"+sql):
        print(" ",line)

#UUID v4 vs v7
print("\n== PART 1: UUID ==")
q("DROP TABLE IF EXISTS t_v4, t_v7")
q("CREATE TABLE t_v4 (id uuid PRIMARY KEY DEFAULT uuidv4(), n int)")
q("CREATE TABLE t_v7 (id uuid PRIMARY KEY DEFAULT uuidv7(), n int)")

q("INSERT INTO t_v4(n) SELECT g FROM generate_series(1,200000) AS g")
q("INSERT INTO t_v7(n) SELECT g FROM generate_series(1,200000) AS g")
#gives the time hidden inside id if there is one

row4=q("SELECT id,uuid_extract_version(id),uuid_extract_timestamp(id) FROM t_v4 LIMIT 1")[0]
row7=q("SELECT id,uuid_extract_version(id),uuid_extract_timestamp(id) FROM t_v7 LIMIT 1")[0]
print("v4 row:", row4)
print("v7 row:", row7)
#Size of index of both the tables
size4 = q("SELECT pg_size_pretty(pg_relation_size('t_v4_pkey'))")[0][0]
size7 = q("SELECT pg_size_pretty(pg_relation_size('t_v7_pkey'))")[0][0]
print("v4 index:", size4)
print("v7 index:", size7)


#inserting something non uuid
try:
    q("INSERT INTO t_v4(id) VALUES('abcdenef')")
except psycopg2.Error as e:
    print(type(e).__name__,"Error inserting")

#ARRAYS
print("\n== PART 2: arrays ==")
q("DROP TABLE IF EXISTS posts")
q("CREATE TABLE posts (id uuid PRIMARY KEY DEFAULT uuidv7(), title text, tags text[])")
q("""INSERT INTO posts (title, tags) VALUES
     ('intro to sql', ARRAY['sql','db']),
     ('json tricks',  ARRAY['sql','json','db']),
     ('go servers',   ARRAY['go','api']),
     ('no tags yet',  ARRAY[]::text[]),
     ('untagged',     NULL)""")

print(q("SELECT title FROM posts WHERE 'sql'=ANY(tags)"))
print(q("SELECT title FROM posts WHERE tags@>ARRAY['sql','json']"))
print(q("SELECT title FROM posts WHERE tags&&ARRAY['go','json']"))
print(q("SELECT title,tags[1],tags[5] FROM posts"))
print(q("SELECT tag,count(*) FROM posts,unnest(tags) AS tag GROUP BY tag"))

print("\n== PART 3: GIN ==")
q("DROP TABLE IF EXISTS posts_big")
q("CREATE TABLE posts_big (id serial PRIMARY KEY, tags text[])")
q("""INSERT INTO posts_big (tags)
     SELECT ARRAY[(ARRAY['sql','json','go','rust','api','auth','db','ui'])[1 + g % 8],
                  'tag' || (g % 5000)]
     FROM generate_series(1, 200000) g""")
q("ANALYZE posts_big")

print(plan("SELECT * FROM posts_big WHERE tags@>ARRAY['tag42']"))

q("CREATE INDEX posts_gin ON posts_big USING gin(tags)")
print(plan("SELECT * FROM posts_big WHERE tags@>ARRAY['tag42']"))

print(plan("SELECT * FROM posts_big WHERE 'tag42'=ANY(tags)"))