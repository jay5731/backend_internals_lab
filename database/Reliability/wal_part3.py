import time
import psycopg2
from dotenv import load_dotenv
load_dotenv()
import os
DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/postgres")
def connect():
    return psycopg2.connect(DB_URL)

conn=connect()
conn.autocommit=True
cur=conn.cursor()

def one(sql,params=None):
    cur.execute(sql,params)
    return cur.fetchone()

def lsn_now():#current bytes
    return one("SELECT pg_current_wal_lsn()")[0]

def lsn_diff(a,b):#difference in lsn bytes
    return one("SELECT pg_wal_lsn_diff(%s,%s)",(a,b))[0]


print("=== PART 1: settings ===")
for name in [
    "wal_level", "wal_segment_size", "max_wal_size", "min_wal_size",
    "checkpoint_timeout", "checkpoint_completion_target", "wal_buffers",
    "full_page_writes", "wal_compression", "wal_writer_delay",
    "commit_delay", "synchronous_commit", "wal_sync_method",
]:
    print(f"{name:30} {one(f'SHOW {name}')[0]}")

print("\n=== PART 2: LSN ===")
cur.execute("DROP TABLE IF EXISTS wal3_demo")
cur.execute("CREATE TABLE wal3_demo (id serial PRIMARY KEY, note text)")


lsn_a=lsn_now()
cur.execute("INSERT INTO wal3_demo (note) SELECT 'row' || g FROM generate_series(1,1000)g")
lsn_b=lsn_now()

print("LSN before insert :", lsn_a)
print("LSN after insert  :", lsn_b)
print("WAL bytes written :", lsn_diff(lsn_b, lsn_a))
print("file + offset(a):",one("SELECT*FROM pg_walfile_name_offset(%s)",(lsn_a,)))#tells you the exact physical wal file you need during backup and broken replication
print("file + offset (b) :", one("SELECT * FROM pg_walfile_name_offset(%s)", (lsn_b,)))

# the three positions Postgres tracks
print("write / flush / insert LSN:", one(
    "SELECT pg_current_wal_lsn(), pg_current_wal_flush_lsn(), pg_current_wal_insert_lsn()"
))


#How does postgres recover during crash mode
print("\n===PART 3: checkpoint+pg_control")
cur.execute("UPDATE wal3_demo SET note=note || 'x'")

before=one("SELECT redo_lsn,checkpoint_lsn,redo_wal_file FROM pg_control_checkpoint()")
dist_before=lsn_diff(lsn_now(),before[0])
print("redo point before CHECKPOINT :",before)
print("WAL to replay if crash now    :",dist_before,'bytes')

cur.execute("CHECKPOINT")

after=one("SELECT redo_lsn,checkpoint_lsn,redo_wal_file FROM pg_control_checkpoint()")
dist_after=lsn_diff(lsn_now(),after[0])
print("redo point after CHECKPOINT :",after)
print("WAL to replay if crash now    :",dist_after,'bytes')

print("\v===PART 4:segments===")
cur.execute("INSERT INTO wal3_demo(note) VALUES ('one more')")
file_1=one("SELECT pg_walfile_name(pg_current_wal_lsn())")[0]
cur.execute("SELECT pg_switch_wal()")#forces postgres to stop writing to file 1 and switch
file_2, off_2 = one("SELECT * FROM pg_walfile_name_offset(pg_current_wal_lsn())")
print("segment before switch:", file_1)
print("segment after switch :", file_2, "offset:", off_2)

try:
    n,total=one("SELECT count(*),sum(size) FROM pg_ls_waldir()")#shows the total number of 16mb segment files and their combined size in bytes
    print("files in pg_wal:",n,'total_bytes:',total)
except Exception as e:
    print("pg_ls_waldir needs superuser/pg_monitor:",e)

#Checkpoints timed
print("\n===PART 5:checkpoint counters===")
q="SELECT num_timed,num_requested,buffers_written FROM pg_stat_checkpointer"#postgres statistics before and after a checkpoint,num_timed=checkpoint triggered by postgres's timer,num_requested=checkpoints triggered by max_wal_size,buffers_written=Total count of 8kb dirty pages written from RAM to disk
c_before=one(q)
cur.execute("CHECKPOINT")
time.sleep(1)
c_after=one(q)
print("before (timed, requested, buffers_written):", c_before)
print("after                                     :", c_after)

#Fsync and Synchronous_commit
print("\n===PART 6:WAL fsyncs===")
io="SELECT coalesce(sum(writes),0),coalesce(sum(fsyncs),0) FROM pg_stat_io WHERE object='wal'"

def run_inserts(mode):
    cur.execute(f"SET synchronous_commit = {mode}")
    time.sleep(1.5)
    w0,f0=one(io)#before 
    for i in range(300):
        cur.execute("INSERT INTO wal3_demo (note) VALUES (%s)", (f"{mode} {i}",))
    time.sleep(1.5)
    w1,f1=one(io)#after
    print(f"synchronous_commit={mode:3} wal_writes + {w1-w0} wal_fsyncs+{f1-f0}")

run_inserts("on")
run_inserts("off")
cur.execute("RESET synchronous_commit")

cur.execute("DROP TABLE wal3_demo")
conn.close()