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

def run(sql, show=True):
    cur.execute(sql)
    if show and cur.description:
        for row in cur.fetchall():
            print("   ", row[0] if len(row) == 1 else row)


#One table,3 partitions
run("DROP TABLE IF EXISTS events CASCADE", show=False)
run("""CREATE TABLE events (
         id         bigint GENERATED ALWAYS AS IDENTITY,
         created_at date NOT NULL,
         note       text
       ) PARTITION BY RANGE (created_at)""", show=False)
run("CREATE TABLE events_jan PARTITION of events FOR VALUES FROM ('2026-01-01') TO ('2026-02-01')",show=False)
run("CREATE TABLE events_feb PARTITION of events FOR VALUES FROM ('2026-02-01') TO ('2026-03-01')",show=False)
run("CREATE TABLE events_mar PARTITION of events FOR VALUES FROM ('2026-03-01') TO ('2026-04-01')",show=False)

run("""INSERT INTO events (created_at, note)
       SELECT date '2026-01-01' + (g % 90), 'row ' || g
       FROM generate_series(1, 30000) g""", show=False)
run("ANALYZE events", show=False)

#How many rows are there in each partition?
print("\nPART 1: rows per partition (tableoid = which table the row lives in)")
run("SELECT tableoid::regclass AS part,count(*) FROM events GROUP BY 1 ORDER BY 1")

#Which partition will the plan scan
print("\nPART 2: query for February only, pruning ON")
run("EXPLAIN SELECT * FROM events WHERE created_at>='2026-02-01' AND created_at< '2026-02-20'" )

print("\nPART 2b: same query, pruning OFF")
run("SET enable_partition_pruning = off", show=False)
run("EXPLAIN SELECT * FROM events WHERE created_at >= '2026-02-10' AND created_at < '2026-02-20'")
run("SET enable_partition_pruning = on", show=False)

#Primary key must include the partition key
print("\nPART 3: PRIMARY KEY (id) on the partitioned table")
try:
    run("ALTER TABLE events ADD PRIMARY KEY(id)",show=False)
    print("   worked")
except Exception as e:
    print("    ERROR:",str(e).splitlines()[0])
run("ALTER TABLE events ADD PRIMARY KEY(id,created_at)",show=False)
print("   (id,created_at) worked")
#Inserting a row that is outside the range
print("\nPART 4: insert a row for April (no partition)")
try:
    run("INSERT INTO events (created_at, note) VALUES ('2026-04-05', 'april')", show=False)
except Exception as e:
    print("    ERROR:", str(e).splitlines()[0])

#Now it goes into the default partition
run("CREATE TABLE events_default PARTITION OF events DEFAULT", show=False)
run("INSERT INTO events (created_at, note) VALUES ('2026-04-05', 'april')", show=False)
print("    with DEFAULT partition, it landed in:")
run("SELECT tableoid::regclass FROM events WHERE note='april'")

#Attaching/Detaching
print("\nPART 5: detach January (instant 'archive'), then attach back")
run("SELECT count(*) FROM events")
run("ALTER TABLE events DETACH PARTITION events_jan",show=False)
print("  after DETACH, parent count + events_jan count:")
run("SELECT count(*) FROM events")
run("SELECT count(*) FROM events_jan")

run("""ALTER TABLE events_jan ADD CONSTRAINT jan_ok
CHECK (created_at>='2026-01-01' AND created_at<'2026-02-01')""",show=False)
run("ALTER TABLE events ATTACH PARTITION events_jan FOR VALUES FROM ('2026-01-01') TO ('2026-02-01')", show=False)
print("  after ATTACH, parent count:")
run("SELECT count(*) FROM events")

conn.close()