# AI 辅助开发记录

工具为 Codex。开发提示记录在这里，运行时系统提示见 [agent/prompts.py](agent/prompts.py)，压缩提示见 [agent/runtime.py](agent/runtime.py)。未记录密钥、密码或真实模型输出。

## 需求与提示摘录

| 用户原始提示（节选） | 影响 |
| --- | --- |
| “先不要动手写，开始前请先和我确认项目骨架，和总体设计” | 先确认手写循环、CLI 与三个工具 |
| “使用本机我以前创建的anaconda虚拟环境”及“数据库使用本机的MySQL57” | 放弃原先的 uv 和 SQLite 提议，复用 Homework 和 MySQL57 |
| “优先一条完整纵切，不要拆出几十个任务，也不要引入额外基础设施。” | 按[四项计划](docs/superpowers/plans/2026-12-16-mini-agent.md)先跑通待办，再补异常与上下文 |
| “实际运行全部测试和演示命令。 没有运行过的结论必须明确标为未验证” | 分开记录脚本模型、真实数据库和真实模型 |
| “先不用提交，项目最终完成后一次性提交” | 以本记录保留中间失败与修复，最终一次本地提交 |
| “需要调用LLM使用APIkey的地方留空即可，后续我自己填上去” | .env.example 不包含真实配置，测试注入脚本模型 |

## 2026-12-16 环境与问题排查

1. 本机 Homework 为 Python 3.11.18，首次检查未安装所需五个包。Context7 工具不可用，查询 [OpenAI SDK](https://github.com/openai/openai-python)、[工具调用](https://platform.openai.com/docs/guides/function-calling)、[Pydantic](https://docs.pydantic.dev/latest/concepts/models/)、[PyMySQL](https://pymysql.readthedocs.io/en/latest/user/examples.html)、[dotenv](https://pypi.org/project/python-dotenv/) 和 [pytest](https://docs.pytest.org/en/stable/getting-started.html)。沙箱内 pip 访问代理超时，授权后用指定解释器安装。实测版本为 openai 2.54.0、pydantic 2.14.4、PyMySQL 1.2.4、python-dotenv 1.2.4、pytest 9.2.0。pip check 无冲突。
2. 沙箱无法访问服务控制器，授权后确认 MySQL57 正在 3306 监听。默认连接报 1045，用户在本地填写 .env 后查询得到 5.7.32-log。已创建 mini_agent、mini_agent_test，已连接开发库初始化表。测试仅在测试库写入随机用户并清理。
3. 先写测试，再观察失败和复验。下列参数均接在 README 定义的 `& $py -m pytest` 后面。分组初跑和复验增加了 `--tb=short` 以缩短回溯。

| 测试目标 | 初跑（退出 1） | 修改与复验（退出 0） |
| --- | --- | --- |
| tests/test_todo_flow.py -v | agent 包尚不存在，2 项初始化错误 | 实现直接回复、待办与连接恢复，2 passed |
| tests/test_tools.py tests/test_runtime.py | 缺少两个工具，非法 JSON 和超时中断，5 failed | 注册工具，按调用 ID 回传错误，增加有界重试，13 passed |
| tests/test_context.py tests/test_session.py | 缺少 context 和 sessions，1 error、1 failed | 实现会话列表和按完整轮次压缩，3 passed |
| tests/test_cli.py -v | 数据库异常原样抛出，1 failed | 改为不透露连接细节的提示，3 passed |

## 演示与验证边界

- `& $py -m pytest tests/test_cli.py::test_demo -q --log-cli-level=INFO` 通过。脚本模型模拟 A 搜索、记待办、追问，B 添加并查询周报，A 计算得到 8.0，断开数据库重连后再查待办，并执行 /new、/sessions、/switch A、/history、/exit。日志中 A 的 search 和 todo 按步骤运行。验证了真实数据库和工具执行，模型输出由测试指定。
- `& $py main.py --user demo01 --session A`、`& $py main.py --user demo01 --session B`、再次启动 A 均因模型配置留空退出 1，提示填写 OPENAI_API_KEY 和 OPENAI_MODEL。未向模型服务发送请求。
- 本地构造 SDK ChatCompletion 对象，验证解析得到调用 ID x、工具 todo 和参数字符串。未验证真实模型的自主决策、追问质量、摘要质量及双终端同时在线交互。天气数据始终为模拟。
- 首次全量 `& $py -m pytest -ra` 收集 21 项，21 passed，退出 0。

## 独立审查与最终复验

审查发现两类风险。MySQL 的字符串比较可能忽略尾部空格，CLI 现拒绝首尾空白、空标识及超长标识。模型响应中重复的调用 ID 可能在执行副作用后才暴露，现先校验整个调用列表、回复文本、调用 ID 和名称，再允许工具执行。

- `& $py -m pytest tests/test_cli.py tests/test_runtime.py -k invalid --tb=no -q` 初跑 5 failed，修复后 5 passed。
- 复跑 README，pip check 无冲突。全量 26 passed，0 失败，0 跳过，退出 0。独立脚本演示 1 passed，退出 0。真实启动 A、B、A 三次仍提示补充模型配置，均退出 1。真实模型部分仍未验证。
