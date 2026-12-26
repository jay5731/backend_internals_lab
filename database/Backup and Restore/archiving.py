import subprocess,time
from pathlib import Path
import psycopg2

BIN = Path(r"C:\Program Files\PostgreSQL\18\bin")
ROOT = Path(r"C:\pitr")#our playground
DATA = ROOT / "data"#practice database

def run(tool,*args):#run a postgres program,stop the script if it fails.
    subprocess.run([str(BIN/tool),*map(str,args)],check=True)

(ROOT/'archive').mkdir(parents=True,exist_ok=True)

run('initdb.exe','-D',DATA,'-U',"postgres")#brand new empty database

with open(DATA/'postgresql.conf','a') as f:
    f.write(r"""
port=5433
archive_mode=on
archive_command='copy %p "C:\\pitr\\archive\\%f"'""")

run("pg_ctl.exe", "start", "-D", DATA, "-l", ROOT / "log.txt")

conn=psycopg2.connect(host="localhost",port=5433,user='postgres',dbname="postgres")
conn.autocommit=True
cur=conn.cursor()

cur.execute("CREATE TABLE orders (id int, item text)")
cur.execute("INSERT INTO orders VALUES (1, 'pen'), (2, 'book')")

cur.execute("SELECT pg_switch_wal()")#close the current wal file
time.sleep(2)

cur.execute("SELECT failed_count,archived_count,last_archived_wal FROM pg_stat_archiver")
print('failed,archived,last file:',cur.fetchone())
conn.close()

#part2
