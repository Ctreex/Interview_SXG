import json
import os

import pymysql
from pymysql.cursors import DictCursor


class Store:
    def __init__(self, test=False):
        self.database = "mini_agent_test" if test else os.getenv("MYSQL_DATABASE") or "mini_agent"
        self.connect()
        with self.conn.cursor() as cur:
            for table, columns in {
                "sessions": "summary TEXT, last_id BIGINT DEFAULT 0, PRIMARY KEY(user_id,session_id)",
                "messages": "id BIGINT AUTO_INCREMENT PRIMARY KEY, body MEDIUMTEXT NOT NULL, INDEX(user_id,session_id,id)",
                "todos": "id BIGINT AUTO_INCREMENT PRIMARY KEY, content TEXT NOT NULL, done BOOLEAN DEFAULT FALSE, INDEX(user_id,session_id)",
            }.items():
                cur.execute(f"""CREATE TABLE IF NOT EXISTS {table} (
                    user_id VARCHAR(64) NOT NULL, session_id VARCHAR(64) NOT NULL,
                    {columns}) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin""")

    def connect(self):
        self.conn = pymysql.connect(
            host=os.getenv("MYSQL_HOST") or "127.0.0.1",
            port=int(os.getenv("MYSQL_PORT") or 3306),
            user=os.environ["MYSQL_USER"], password=os.getenv("MYSQL_PASSWORD", ""),
            database=self.database, charset="utf8mb4", cursorclass=DictCursor,
            autocommit=True, connect_timeout=4,
        )

    def ensure(self, user, session):
        with self.conn.cursor() as cur:
            cur.execute("""INSERT INTO sessions(user_id,session_id) VALUES (%s,%s)
                           ON DUPLICATE KEY UPDATE last_id=last_id""", (user, session))

    def save(self, user, session, messages):
        with self.conn.cursor() as cur:
            cur.executemany("INSERT INTO messages(user_id,session_id,body) VALUES (%s,%s,%s)",
                            [(user, session, json.dumps(m, ensure_ascii=False)) for m in messages])

    def history(self, user, session):
        return [m for _, m in self.after(user, session, 0)]

    def after(self, user, session, cursor):
        with self.conn.cursor() as cur:
            cur.execute("""SELECT id,body FROM messages WHERE user_id=%s AND session_id=%s
                           AND id>%s ORDER BY id""", (user, session, cursor))
            return [(row["id"], json.loads(row["body"])) for row in cur.fetchall()]

    def sessions(self, user):
        with self.conn.cursor() as cur:
            cur.execute("SELECT session_id FROM sessions WHERE user_id=%s ORDER BY session_id", (user,))
            return [row["session_id"] for row in cur.fetchall()]

    def memory(self, user, session):
        with self.conn.cursor() as cur:
            cur.execute("SELECT summary,last_id FROM sessions WHERE user_id=%s AND session_id=%s",
                        (user, session))
            row = cur.fetchone()
            return row["summary"] or "", row["last_id"]

    def remember(self, user, session, summary, cursor):
        with self.conn.cursor() as cur:
            cur.execute("UPDATE sessions SET summary=%s,last_id=%s WHERE user_id=%s AND session_id=%s",
                        (summary, cursor, user, session))
