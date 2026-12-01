import psycopg2
import os
from dotenv import load_dotenv
load_dotenv()
DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/postgres")
def connect():
    conn=psycopg2.connect(DB_URL)
    conn.autocommit=True
    return conn

conn=connect()
cur=conn.cursor()

def plan(sql):#Explain Analyse runs the query for real,so we can see the estimate and REAL
    cur.execute("EXPLAIN ANALYZE " +sql)#show how postgres executes a query
    for row in cur.fetchall():
        print("  ",row[0])

def show(title,sql):#show the contents of SQL Query
    print(title)
    cur.execute(sql)
    for row in cur.fetchall():
        print("  ",row)



#SINGLE COLUMN STATISTICS
print("\n===== PART 1: single-column statistics =====")

cur.execute("DROP TABLE IF EXISTS stats_orders")
cur.execute("""
CREATE TABLE stats_orders (id serial PRIMARY KEY,status text,amount int)
WITH (autovacuum_enabled=false)""")
cur.execute("""
INSERT INTO stats_orders(status,amount)
SELECT CASE WHEN g%50=0 THEN'refunded'
WHEN g%12=0 THEN 'pending'
ELSE 'paid' END,
(random()*1000)::int
FROM generate_series(1,100000)g""")#generates and inserts 10000 fake orders into the database table


show("1A pg_class before ANALYZE(relname,reltuples,relpages)",
     "SELECT relname,reltuples,relpages FROM pg_class WHERE relname='stats_orders'")#what happens to pg_class before analyze

#estimate with no statistics
print("1B status='refunded' with no stats (look at rows=vs actual rows=)")
plan("SELECT * FROM stats_orders WHERE status='refunded'")

#run ANALYZE,look at pg_class and estimate again
cur.execute("ANALYZE stats_orders")
show("1C pg_class after ANALYZE",
    "SELECT relname,reltuples,relpages FROM pg_class WHERE relname='stats_orders'")
print("1C same query after ANALYZE (estimate should be close now)")
plan("SELECT * FROM stats_orders WHERE status = 'refunded'")

#What is inside pg_stats,which values in most_common_vals and which freq for refunded
show("1D pg_stats for status (n_distint,most_common_vals,most_common_frqs)",
     """SELECT n_distinct,most_common_vals::text,most_common_freqs::text
     FROM pg_stats WHERE tablename='stats_orders' AND attname='status'""")

#histogram for amount
#values other than most_common_vals go to histogram
show("1E pg_stats for amount(n_distinct,first part of histogram bounds)",
     """SELECT n_distinct,left(histogram_bounds::text,70)
     FROM pg_stats WHERE tablename='stats_orders' and attname='amount'""")

cur.execute("ALTER TABLE stats_orders ALTER column status SET STATISTICS 1")#now the analyze knows much less information about the table
cur.execute("ANALYZE stats_orders")
show("1F most_common_vals with target 1",
     """SELECT most_common_vals::text
        FROM pg_stats WHERE tablename = 'stats_orders' AND attname = 'status'""")
print("1F refunded is not in the list now, so the estimate is a rough guess")
plan("SELECT * FROM stats_orders WHERE status = 'refunded'")


cur.execute("ALTER TABLE stats_orders ALTER COLUMN status SET STATISTICS -1")
cur.execute("ANALYZE stats_orders")


print("\n===== PART 2: extended statistics =====")

cur.execute("DROP TABLE IF EXISTS places")
cur.execute("CREATE TABLE places(zip int,city int)")
cur.execute("""
INSERT INTO places(zip,city)
SELECT g%100,(g%100)/10
FROM generate_series(1,100000)g""")
cur.execute("ANALYZE places")

Q_OK = "SELECT * FROM places WHERE city = 3 AND zip = 35"#real match:1000 rows
Q_BAD="SELECT * FROM places WHERE city=3 AND zip=90"#impossible match:0 rows
Q_GROUP="SELECT city,zip FROM places GROUP BY city,zip"#real groups:100 

print("2A baseline, consistent pair (actual is 1000)")
plan(Q_OK)
print("2A baseline, impossible pair (actual is 0)")
plan(Q_BAD)
print("2A baseline, GROUP BY (actual groups is 100, look at the HashAggregate line)")
plan(Q_GROUP)
#functional dependency=how one column is related to another
cur.execute("CREATE STATISTICS places_dep (dependencies) ON city,zip FROM places")
cur.execute("ANALYZE places")
show("2B dependency numbers (zip => city should be 1, city => zip much lower)",
     """SELECT stxname, stxddependencies
        FROM pg_statistic_ext JOIN pg_statistic_ext_data ON (oid = stxoid)
        WHERE stxname = 'places_dep'""")#show me what you have learned about the columns
print("2B consistent pair, estimate should move close to 1000")
plan(Q_OK)
print("2B impossible pair, dependencies assume 'compatible', so estimate stays wrong")
plan(Q_BAD)
cur.execute("DROP STATISTICS places_dep")

#N_distint(how many different combinations)
cur.execute("CREATE STATISTICS places_nd(ndistinct) ON city,zip FROM places")
cur.execute("ANALYZE places")
print("2C GROUP BY, estimate of groups should be close to 100 now")
plan(Q_GROUP)
cur.execute("DROP STATISTICS places_nd")

#MCV(Most common combinations,stores the real pair)
cur.execute("CREATE STATISTICS places_mcv(mcv) ON city,zip FROM places")
cur.execute("ANALYZE places")
print("2D consistent pair, estimate close to 1000")
plan(Q_OK)
print("2D impossible pair, pair is not in the list, so estimate drops (dependencies could not do this)")
plan(Q_BAD)
cur.execute("DROP STATISTICS places_mcv")

cur.close()
conn.close()
print("\ndone")