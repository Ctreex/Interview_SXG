import sys
import pytest
import main
from agent.llm import Reply
from conftest import Script, call


def test_missing_key(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["main.py"])
    monkeypatch.setenv("OPENAI_API_KEY", "")
    with pytest.raises(SystemExit, match="OPENAI_API_KEY"):
        main.main()


def test_database_error(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["main.py"])
    monkeypatch.setenv("OPENAI_API_KEY", "placeholder")
    monkeypatch.setenv("OPENAI_MODEL", "placeholder")
    def unavailable():
        from pymysql import OperationalError
        raise OperationalError(2003, "secret")
    monkeypatch.setattr(main, "Store", unavailable)
    with pytest.raises(SystemExit, match="MySQL") as exc:
        main.main()
    assert "secret" not in str(exc.value)


def test_demo(store, monkeypatch, capsys):
    def run(session, inputs, *answers):
        lines = iter([*inputs, "/exit"])
        monkeypatch.setattr("builtins.input", lambda _: next(lines))
        model = Script(*answers)
        main.chat(store.user, session, model, store)
        return model.inputs, capsys.readouterr().out

    def tool(name, **args):
        return Reply(calls=[call(name, args)])

    messages, output = run("A", ["查广州明天天气，下雨就记一条带伞待办", "刚才为什么要带伞？"],
                           tool("search", query="广州"), tool("todo", action="add", content="带伞"),
                           Reply("已记录"), Reply("模拟小雨"))
    assert "小雨" in str(messages[-1]) and "已记录" in output
    messages, _ = run("B", ["记一条周五交周报的待办", "列出我的待办"],
                      tool("todo", action="add", content="周五交周报"), Reply("已记录"),
                      tool("todo", action="list"), Reply("周五交周报"))
    assert "周报" in messages[-1][-1]["content"] and "带伞" not in str(messages)
    messages, _ = run("A", ["算一下 (18+6)/3"], tool("calculator", expression="(18+6)/3"), Reply("8"))
    assert "8.0" in messages[-1][-1]["content"]
    store.conn.close()
    store.connect()
    messages, output = run("A", ["我有哪些待办？", "/new", "/sessions", "/switch A", "/history"],
                           tool("todo", action="list"), Reply("带伞"))
    assert "带伞" in messages[-1][-1]["content"] and "周报" not in str(messages)
    assert "广州" in output and len(store.sessions(store.user)) == 3


@pytest.mark.parametrize("option,value", [("--user", "u "), ("--session", " A"),
                                          ("--user", ""), ("--session", "a"*65)])
def test_invalid_identity(option, value, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["main.py", option, value])
    monkeypatch.setenv("OPENAI_API_KEY", "")
    with pytest.raises(SystemExit) as exc:
        main.main()
    assert exc.value.code == 2
