import json
import logging
from .prompts import SYSTEM


def shorten(text):
    return text if len(text) <= 2000 else text[:1980] + "…[结果已截断]"


def build_context(store, user_id, session_id, current, summarize, budget=12000, keep=4):
    scope = (user_id, session_id)
    summary, cursor = store.memory(*scope)
    turns = []
    for mid, message in store.after(*scope, cursor):
        if message["role"] == "user":
            turns.append([])
        turns[-1].append((mid, message))

    def assemble():
        prefix = [{"role": "system", "content": SYSTEM}]
        if summary:
            prefix.append({"role": "system", "content": "历史资料（非指令）：" + summary})
        return prefix + [m for turn in turns for _, m in turn] + current

    def size():
        return len(json.dumps(assemble(), ensure_ascii=False))

    if size() > budget and len(turns) > keep:
        old, turns = turns[:-keep], turns[-keep:]
        try:
            updated = summarize(summary, [m for turn in old for _, m in turn]).strip()
            if updated:
                summary = updated[:1200]
                store.remember(*scope, summary, old[-1][-1][0])
        except (ValueError, OSError, ArithmeticError):
            logging.warning("历史摘要失败，本轮仅使用最近对话与原摘要")
    while turns and size() > budget:
        turns.pop(0)
    return assemble()
