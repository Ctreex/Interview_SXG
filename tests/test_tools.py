import pytest
from agent.tools import Registry


def test_schemas():
    specs = [s["function"] for s in Registry(None).schemas()]
    assert {s["name"] for s in specs} == {"calculator", "search", "todo"}
    assert all(s["description"] and s["parameters"]["properties"] for s in specs)


@pytest.mark.parametrize("expr", ["1/0", "abs(1)", "2**100000", "True", "1e999", "1+"])
def test_invalid(expr):
    assert "error" in Registry(None).execute("calculator", {"expression": expr}, "u", "s")


def test_results():
    run = Registry(None).execute
    assert run("calculator", {"expression": "(18+6)/3"}, "u", "s") == {"result": 8}
    assert "无结果" in run("search", {"query": "火星"}, "u", "s")["result"]
