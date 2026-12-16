from dataclasses import dataclass, field
import os


@dataclass
class Reply:
    content: str = ""
    calls: list[dict] = field(default_factory=list)
    reasoning_summary: str | None = None


def parse_reply(raw):
    try:
        message = raw.choices[0].message
        if message.content is not None and not isinstance(message.content, str):
            raise ValueError("无效回复文本")
        calls = []
        ids = set()
        for call in message.tool_calls or []:
            fn = call.function
            if not all(isinstance(v, str) and v.strip() for v in (call.id, fn.name)):
                raise ValueError("无效工具名称或调用 ID")
            if call.id in ids or not isinstance(fn.arguments, str):
                raise ValueError("重复调用 ID 或无效参数格式")
            ids.add(call.id)
            calls.append({"id": call.id, "type": "function", "function": {
                "name": fn.name, "arguments": fn.arguments}})
        return Reply(message.content or "", calls, getattr(message, "reasoning_summary", None))
    except (AttributeError, IndexError, TypeError) as exc:
        raise ValueError("无效模型响应") from exc


class Model:
    def __init__(self):
        from openai import OpenAI
        self.name = os.environ["OPENAI_MODEL"]
        self.client = OpenAI(api_key=os.environ["OPENAI_API_KEY"],
                             base_url=os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1",
                             timeout=30, max_retries=0)

    def complete(self, messages, tools):
        from openai import APIError, APITimeoutError
        try:
            raw = self.client.chat.completions.create(
                model=self.name, messages=messages, **({"tools": tools} if tools else {}))
        except APITimeoutError as exc:
            raise TimeoutError from exc
        except APIError as exc:
            raise ConnectionError from exc
        return parse_reply(raw)
