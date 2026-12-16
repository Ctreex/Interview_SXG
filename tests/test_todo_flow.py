from conftest import Script, call


def test_direct(store):
    from agent.runtime import run_turn
    from agent.llm import Reply
    model = Script(Reply("你好"))
    assert run_turn(store.user, "A", "Hi", model, store) == "你好"
    assert len(model.inputs) == 1
    assert len(store.history(store.user, "A")) == 2


def test_todo(store):
    from agent.runtime import run_turn
    from agent.llm import Reply
    from agent.tools import Registry
    args = {"action": "add", "content": "带伞☔"}
    model = Script(Reply(calls=[call("todo", args)]), Reply("已添加"))
    assert run_turn(store.user, "A", "提醒带伞", model, store) == "已添加"
    assert model.inputs[-1][-1]["tool_call_id"] == "add-1"
    store.conn.close()
    store.connect()
    tools = Registry(store)
    def todo(session="A", user=store.user, **kw):
        return tools.execute("todo", kw or {"action": "list"}, user, session)

    item, = todo()["items"]
    assert item["content"] == "带伞☔"
    assert not todo("B")["items"] and not todo(user="other")["items"]
    assert "error" in todo(**args, session_id="B")
    for action in ("complete", "delete"):
        assert "error" in todo("B", action=action, id=item["id"])
        assert "error" in todo(user="other", action=action, id=item["id"])
    assert not todo()["items"][0]["done"]
    todo(action="complete", id=item["id"])
    assert todo()["items"][0]["done"]
    todo(action="delete", id=item["id"])
    assert not todo()["items"]
