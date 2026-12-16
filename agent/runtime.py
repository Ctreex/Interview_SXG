import json
import logging
from time import monotonic

from .context import build_context, shorten
from .tools import Registry


def run_turn(user_id, session_id, text, model, store):
    store.ensure(user_id, session_id)
    tools = Registry(store)
    current = [{"role": "user", "content": text}]

    def summarize(old, messages):
        return model.complete([
            {"role": "system", "content": "合并历史摘要和对话。只提取用户事实、偏好、任务进度和未解决事项，限600字。"},
            {"role": "user", "content": json.dumps([old, messages], ensure_ascii=False)}
        ], []).content

    messages = build_context(store, user_id, session_id, current, summarize)
    answer = "已达到调用上限，请检查已执行的操作。"
    retried = False
    for step in range(1, 9):
        try:
            reply = model.complete(messages + current[1:], tools.schemas())
            if not reply.calls and not reply.content.strip():
                raise ValueError("空响应")
        except (TimeoutError, ValueError):
            if not retried:
                retried = True
                continue
            answer = "模型请求失败，请检查配置或稍后重试。"
            break
        except ConnectionError:
            answer = "模型请求失败，请检查配置或网络。"
            break
        if not reply.calls:
            answer = reply.content
            break
        current.append({"role": "assistant", "content": reply.content, "tool_calls": reply.calls})
        for call in reply.calls:
            fn = call["function"]
            start = monotonic()
            try:
                args = json.loads(fn["arguments"])
                result = tools.execute(fn["name"], args, user_id, session_id)
            except (ValueError, TypeError):
                result = {"error": "参数必须是合法 JSON"}
            logging.info("session=%r step=%d tool=%s id=%r status=%s ms=%.2f",
                         session_id, step, fn["name"], call["id"],
                         "error" if "error" in result else "ok", (monotonic() - start) * 1000)
            current.append({"role": "tool", "tool_call_id": call["id"],
                            "content": shorten(json.dumps(result, ensure_ascii=False))})
    current.append({"role": "assistant", "content": answer})
    store.save(user_id, session_id, current)
    return answer
