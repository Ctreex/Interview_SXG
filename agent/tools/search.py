from pydantic import BaseModel, ConfigDict, Field
from .registry import register


class Query(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=1, max_length=200)


@register("search", "模拟搜索天气，用城市名称查询广州、厦门的明日天气", Query)
def search(args, *_):
    for city, weather in {"广州": "小雨 23–28℃", "厦门": "晴 21–27℃"}.items():
        if city in args.query:
            return {"result": f"模拟数据：{city}明天{weather}"}
    return {"result": "模拟搜索无结果"}
