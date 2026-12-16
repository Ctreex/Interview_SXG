import logging
from types import SimpleNamespace
from conftest import Script, call
from agent.runtime import run_turn
from agent.llm import Reply, parse_reply


def test_parse():
    msg = SimpleNamespace(content="ok", tool_calls=None, reasoning_summary="摘要")
    assert parse_reply(SimpleNamespace(choices=[SimpleNamespace(message=msg)])).reasoning_summary == "摘要"


def test_chain(store, caplog):
    caplog.set_level(logging.INFO)
    model = Script(Reply(calls=[call("search", {"query": "广州天气"}, "a")]),
                   Reply(calls=[call("todo", {"action": "add", "content": "带伞"})]), Reply("已添加"))
    run_turn(store.user, "A", "private-text", model, store)
    assert "小雨" in model.inputs[1][-1]["content"]
    assert "created" in model.inputs[2][-1]["content"]
    assert "tool=search" in caplog.text and "ms=" in caplog.text
    assert "private-text" not in caplog.text


def test_correction(store):
    bad = call("todo", {}, "c")
    bad["function"]["arguments"] = "{"
    model = Script(Reply(calls=[call("missing", {}, "a"), call("calculator", {"expression":"2+3"}, "b")]),
                   Reply(calls=[bad, call("todo", {}, "d")]),
                   Reply(calls=[call("todo", {"action":"list"})]), Reply("完成"))
    assert run_turn(store.user, "A", "test", model, store) == "完成"
    a, b = model.inputs[1][-2:]
    assert [a["tool_call_id"], b["tool_call_id"]] == ["a", "b"]
    assert "error" in a["content"] and "5" in b["content"]
    assert all("error" in m["content"] for m in model.inputs[2][-2:])


def test_limit(store):
    model = Script(*[Reply(calls=[call("todo", {"action":"list"})])] * 8)
    assert "上限" in run_turn(store.user, "A", "test", model, store)
    assert len(model.inputs) == 8


def test_timeout(store):
    model = Script(TimeoutError(), Reply("ok"))
    assert run_turn(store.user, "A", "test", model, store) == "ok"
    model = Script(Reply(), Reply())
    assert "失败" in run_turn(store.user, "A", "test", model, store)


def test_invalid_response():
    import pytest
    def tool(id, name="todo"):
        return SimpleNamespace(id=id, function=SimpleNamespace(name=name, arguments="{}"))

    for content, calls in [(None, [tool("a"), tool("a")]), ("", [tool(None)]),
                           (None, [tool("a", [])]), (123, [])]:
        message = SimpleNamespace(content=content, tool_calls=calls)
        with pytest.raises(ValueError):
            parse_reply(SimpleNamespace(choices=[SimpleNamespace(message=message)]))
