from uuid import uuid4
import pytest
from dotenv import load_dotenv

load_dotenv(".env")


@pytest.fixture
def store():
    from agent.session import Store
    db = Store(test=True)
    db.user = uuid4().hex
    try:
        yield db
    finally:
        with db.conn.cursor() as cur:
            for table in ("todos", "messages", "sessions"):
                cur.execute(f"DELETE FROM {table} WHERE user_id=%s", (db.user,))
        db.conn.close()


class Script:
    def __init__(self, *answers):
        self.answers = iter(answers)
        self.inputs = []

    def complete(self, messages, tools):
        self.inputs.append(messages.copy())
        answer = next(self.answers)
        if isinstance(answer, Exception):
            raise answer
        return answer


def call(name, args, id="add-1"):
    import json
    return {"id": id, "type": "function",
            "function": {"name": name, "arguments": json.dumps(args)}}
