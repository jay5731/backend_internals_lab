import subprocess
subprocess.run([
    r"C:\Program Files\PostgreSQL\18\bin\pg_basebackup.exe",
    "-p","5433",
    "-U","postgres",
    "-D",r"C:\pitr\base",
],check=True)
print("backup done")