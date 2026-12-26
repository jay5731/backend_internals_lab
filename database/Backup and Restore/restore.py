#Restoring the DROP

import shutil
import subprocess
import time
from pathlib import Path

import psycopg2

BIN = Path(r"C:\Program Files\PostgreSQL\18\bin")
ROOT = Path(r"C:\pitr")
RESTORE = ROOT / "restore"

def pg_ctl(*args):
    subprocess.run([str(BIN / "pg_ctl.exe"), *map(str, args)], check=True)


# 1. stop the wrecked server (frees port 5433)
status = subprocess.run([str(BIN / "pg_ctl.exe"), "status", "-D", str(ROOT / "data")])
if status.returncode == 0:  # 0 = running
    pg_ctl("stop", "-D", ROOT / "data")

#taking a backup
shutil.copytree(ROOT/'base',RESTORE)

#where the wal copies are
target=(ROOT/'target_time.txt').read_text()
with open(RESTORE/'postgresql.conf','a') as f:
    f.write(rf"""
restore_command='copy "C://pitr\\archive\\%f" "%p"'
recovery_target_time='{target}'
recovery_target_action='promote'
""")

# 4. this empty file means "start in recovery mode"
(RESTORE / "recovery.signal").touch()

pg_ctl("start","-D",RESTORE,'-l',ROOT/"restore_log.txt")

conn = psycopg2.connect(host="localhost", port=5433,
                        user="postgres", dbname="postgres")
conn.autocommit = True
cur = conn.cursor()
#wait until the replay is finised
while True:
    cur.execute("SELECT pg_is_in_recovery()")
    if not cur.fetchone()[0]:
        break
    time.sleep(1)

cur.execute("SELECT * FROM orders ORDER BY id")
print(cur.fetchall())
conn.close()