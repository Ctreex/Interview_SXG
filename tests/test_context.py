from agent.context import build_context, shorten


def test_summary(store):
    user = store.user
    store.ensure(user, "A")
    turn = [{"role":"user","content":"旧"*300}, {"role":"assistant","content":"ok"}]
    store.save(user, "A", turn * 5)
    current = [{"role":"user", "content":"继续"}]
    seen = []
    def summary(old, messages):
        seen.append((old, len(messages)))
        return "摘要"

    def build(fn):
        return build_context(store, user, "A", current, fn, budget=800, keep=1)

    messages = build(summary)
    assert [m["role"] for m in messages] == ["system","system","user","assistant","user"]
    assert "摘要" in messages[1]["content"]
    build(summary)
    assert seen == [("", 8)]
    store.save(user, "A", turn * 3)
    before = store.memory(user, "A")
    assert build(lambda *_: 1/0)[-1] == current[0]
    assert store.memory(user, "A") == before
    build(summary)
    assert seen[-1] == ("摘要", 6)


def test_pairs(store):
    user = store.user
    store.ensure(user, "A")
    turn = [{"role":"user","content":"查"}, {"role":"assistant","tool_calls":[{"id":"a"},{"id":"b"}]},
            {"role":"tool","tool_call_id":"a","content":"1"},
            {"role":"tool","tool_call_id":"b","content":"2"}, {"role":"assistant","content":"ok"}]
    store.save(user, "A", turn * 6)
    messages = build_context(store, user, "A", [], lambda *_:"ok", budget=600, keep=1)
    assert messages[-5:] == turn
    assert len(shorten("a"*10000)) <= 2000
