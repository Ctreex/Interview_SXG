from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class Todo(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    action: Literal["add", "list", "complete", "delete"]
    content: str | None = Field(None, min_length=1, max_length=500)
    id: int | None = Field(None, gt=0)


def todo(args, store, user, session):
    scope = " WHERE user_id=%s AND session_id=%s"
    with store.conn.cursor() as cur:
        if args.action == "list":
            cur.execute("SELECT id,content,done FROM todos" + scope + " ORDER BY id",
                        (user, session))
            return {"items": cur.fetchall()}
        if args.action == "add":
            if not args.content:
                raise ValueError("新增待办需要 content")
            cur.execute("INSERT INTO todos(user_id,session_id,content) VALUES (%s,%s,%s)",
                        (user, session, args.content))
            return {"created": cur.lastrowid}
        if not args.id:
            raise ValueError("请指定待办 id")
        sql = "DELETE FROM todos" if args.action == "delete" else "UPDATE todos SET done=1"
        cur.execute(sql + scope + " AND id=%s", (user, session, args.id))
        if not cur.rowcount:
            return {"error": "待办不存在或已经完成"}
        return {"updated": args.id}
