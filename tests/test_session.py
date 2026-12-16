from conftest import Script, call
from agent.runtime import run_turn
from agent.llm import Reply


def test_windows(store):
    model = Script(Reply("好的"), Reply("周报"), Reply("小明"),
                   Reply(calls=[call("calculator", {"expression": "4+5"})]), Reply("9"), Reply("10"))
    for session, text in [("A","我叫小明"), ("B","写周报"), ("A","我叫什么"),
                          ("A","4+5"), ("A","结果加一")]:
        run_turn(store.user, session, text, model, store)
    assert "小明" not in str(model.inputs[1])
    assert "周报" not in str(model.inputs[2]) and "小明" in str(model.inputs[2])
    assert any(m["role"] == "tool" and "9" in m["content"] for m in model.inputs[-1])
    assert store.sessions(store.user) == ["A", "B"]
