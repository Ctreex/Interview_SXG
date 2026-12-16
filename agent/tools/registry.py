from pydantic import ValidationError

TOOLS = {}


def register(name, description, schema):
    def bind(handler):
        if name in TOOLS:
            raise ValueError(name)
        TOOLS[name] = (description, schema, handler)
        return handler
    return bind


class Registry:
    def __init__(self, store):
        self.store = store

    def schemas(self):
        return [{"type": "function", "function": {
            "name": name, "description": desc, "parameters": schema.model_json_schema()
        }} for name, (desc, schema, _) in TOOLS.items()]

    def execute(self, name, args, user_id, session_id):
        if name not in TOOLS:
            return {"error": "未知工具"}
        _, schema, handler = TOOLS[name]
        try:
            return handler(schema.model_validate(args), self.store, user_id, session_id)
        except ValidationError as exc:
            return {"error": str(exc.errors(include_input=False, include_url=False))}
        except ValueError as exc:
            return {"error": str(exc)}
        except Exception:
            return {"error": "执行失败，请先检查当前状态"}
