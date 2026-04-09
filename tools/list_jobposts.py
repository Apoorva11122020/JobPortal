import sqlite3
DB = r"C:\Users\apoor\Downloads\opensource-job-portal-master\opensource-job-portal-master\db.sqlite3"

def main():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    try:
        cur.execute("SELECT id, slug, status FROM peeldb_jobpost ORDER BY id DESC LIMIT 50")
        rows = cur.fetchall()
        if not rows:
            print('No rows found')
            return
        for r in rows:
            print(f"{r[0]} | {r[1]} | {r[2]}")
    finally:
        conn.close()

if __name__ == '__main__':
    main()
