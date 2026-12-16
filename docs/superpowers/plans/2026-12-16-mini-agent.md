# Mini Agent Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 完成 [题目.md](../../../题目.md) 的 Vibe coding 三项要求，让面试官在两个终端复现工具调用、会话隔离与追问。

**Architecture:** CLI 以用户和会话标识进入手写同步循环。模型依据注册的 Schema 选择工具，运行时校验参数、注入会话身份、执行工具并回填结果。MySQL57 保存会话摘要、消息和待办。

**Tech Stack:** Homework Python 3.11、OpenAI 兼容 Function Calling、Pydantic、PyMySQL、python-dotenv、pytest、标准库 logging。

**Spec:** `题目.md` 的 Vibe coding 章节及用户确认的方案 A，按本轮要求改用指定 Anaconda 环境和 MySQL57。

## Global Constraints

- 只做 CLI。无 Agent 框架、额外服务、ORM 或备用数据库。仅 search 使用模拟数据，测试可注入脚本模型。
- PowerShell 在项目根目录先设 `$py = 'D:\MyAnaconda\envs\Homework\python.exe'`。下文命令均为待执行项。只读检查已确认解释器 3.11.18、MySQL57 服务 Running、客户端 5.7.32。服务端版本、登录、建表权限、模型可用性均未验证。
- 每项先写测试，执行列出的命令确认预期失败，再实现并原样复跑。依赖、权限或连接错误单列为阻塞，不能当作测试命中。每项完成后检查变更，只在已有独立 Git 仓库时按该项文件提交，排除本地秘密和日志。
- 每项同步更新 `README.md` 的使用与设计说明，在 `AI_USAGE.md` 追加实际开发 Prompt、关键决策、问题现象、原因、修复、复验命令、退出码和脱敏结果。未执行、失败、跳过、通过分别记录。不得提交密钥、口令、真实连接串或原始敏感响应。

## Review Focus

1. 不同用户使用相同会话名，不能互读或改写待办（任务 1）。
2. 模型试图在参数里覆盖会话身份，调用应被拒绝（任务 1）。
3. 同一响应包含两次调用，其中一次失败，两条结果仍须匹配原 ID（任务 2）。
4. 摘要服务失败，旧摘要与压缩进度保持一致（任务 3）。
5. 真实模型配置缺失，CLI 给出明确提示且不偷偷切换模拟模型（任务 4）。

## 文件分工

`main.py` 处理 CLI 与配置，`agent/runtime.py` 控制循环和 trace，`agent/llm.py` 解析模型响应，`agent/prompts.py` 保存提示词，`agent/session.py` 集中处理参数化 SQL，`agent/context.py` 组装和压缩消息。`agent/tools/` 包含注册表和三个独立工具。测试与实现按下列任务落地。

### 任务 1 · 从 CLI 新增一条待办，重启后可查询

**新增** `requirements.txt`、`.env.example`、`.gitignore`、`main.py`、`agent/{__init__,runtime,llm,prompts,session}.py`、`agent/tools/{__init__,registry,todo}.py`、`tests/{conftest,test_todo_flow}.py`、`README.md`、`AI_USAGE.md`。

**接口** `run_turn(user_id: str, session_id: str, text: str, model, store) -> str`。模型接口 `complete(messages: list[dict], tools: list[dict]) -> Reply`，Reply 包含 content、tool_calls 和可选 reasoning_summary。注册表提供 `schemas() -> list[dict]` 与 `execute(name: str, args: dict, user_id: str, session_id: str) -> dict`。

- [ ] 复核 Homework 包版本。当前未检测到上述五个第三方包。先查 Context7，缺失时查匹配版本的官方文档，记录选版依据，再用 `& $py -m pip install -r requirements.txt` 和 `& $py -m pip check` 验证。仅从本地配置取凭据。先只读查询服务端版本和当前库，再用专用开发库和独立测试库。禁止清空现有库，测试仅清理自己创建的数据。
- [ ] 先写 `test_todo_flow.py`。脚本模型依次请求 add 和返回回答，断言 `messages[-1]["tool_call_id"] == "add-1"`。断开重连后 list 仍有一条。换用户或会话后列表为空，跨会话完成或删除无效，伪造身份参数不落库。断言直接回复时工具调用数为零。
- [ ] 先运行下方测试。实现 CLI 的 `--user`、`--session`、`/exit`，三张表 sessions、messages、todos，按用户和会话限定读写。注册带参数 Schema 的 todo，支持新增、查询、完成、删除。接通真实模型适配器与脚本模型共用的循环，保存消息并回填工具结果，设置每次输入最多 8 次决策调用。
- [ ] 复跑测试，检查该项变更并记录结果。

**验证命令** `& $py -m pytest tests/test_todo_flow.py -v`

**完成标准** 在真实 MySQL57 上用脚本模型跑通 CLI 到持久化再到回复的完整路径，无需 LLM 密钥。真实模型的独立验收见任务 4。

### 任务 2 · 跑通搜索后记待办，覆盖异常和日志

**新增** `agent/tools/calculator.py`、`agent/tools/search.py`、`tests/test_tools.py`、`tests/test_runtime.py`。**修改** `agent/tools/{__init__,registry}.py`、`agent/{runtime,llm,prompts}.py`、两份文档。

**接口** 复用任务 1 注册表和 run_turn。新增 `calculate(expression: str) -> dict`、`search(query: str) -> dict`、`parse_reply(raw) -> Reply`。

- [ ] 先写并运行测试。断言 `names == {"calculator", "search", "todo"}` 且每项具有描述和参数 Schema。覆盖四则运算、括号、除零、拒绝函数调用、搜索无结果、模拟广州小雨后新增待办、可选摘要解析、错误 JSON、未知工具、参数纠错、超时和连续调用。混合成功与失败时断言 `result_ids == ["a", "b"]`，循环到上限时断言 `model.calls == 8`。
- [ ] 实现受限 AST 运算和明确标注的模拟搜索。逐个执行同一响应内的调用，错误按原 ID 回填。超时或格式异常最多重试一次并计入预算，避免重复执行已完成的调用。只解析模型显式提供的推理摘要。日志记录会话标识、步骤、工具、调用 ID、耗时和状态，用日志捕获测试核对字段与脱敏。
- [ ] 复跑并记录结果，检查该项变更。

**验证命令** `& $py -m pytest tests/test_tools.py tests/test_runtime.py -v`

**完成标准** 三个工具可由 Schema 驱动，脚本模型能依据第一步结果发起第二次调用。异常可纠正或有界退出，trace 可还原调用顺序。

### 任务 3 · 双窗口续聊与长上下文压缩

**新增** `agent/context.py`、`tests/test_context.py`、`tests/test_session.py`。**修改** `main.py`、`agent/{runtime,session,llm,prompts}.py`、两份文档。

**接口** `build_context(store, user_id: str, session_id: str, current: list[dict], summarize) -> list[dict]`。复用任务 1 的会话存储，按轮次读取完整历史。

- [ ] 先写并运行测试。核对两窗口交替输入、切换重启、纯对话指代和工具结果追问。用短预算强制压缩，断言 `roles == ["system", "system", "user", "assistant", "user"]`（摘要加一轮普通历史和当前输入），另测多工具配对、摘要增量不重复、超长单条结果截断和失败时 `cursor_after == cursor_before`。
- [ ] 增加 `/new`、`/sessions`、`/switch <id>`、`/history`。每次新输入按当前会话召回一次历史，按系统规则、标记为历史资料的摘要、近期完整轮次、当前输入及本轮工具消息排序。后续步骤只追加本轮增量。待办现状通过 todo 按需读取。
- [ ] 默认以 12000 字符为软阈值，优先保留最近 4 个完整轮次。旧摘要与更早的新增轮次合并摘要，每次输入最多额外摘要一次，成功才同时更新摘要和游标。失败则裁掉最早完整轮次，保留原始数据库记录。限制单条工具输出长度，保持调用与结果配对。README 说明字符估算局限及摘要调用与 8 次决策预算的区别。
- [ ] 复跑并记录结果，检查该项变更。

**验证命令** `& $py -m pytest tests/test_context.py tests/test_session.py -v`

**完成标准** 可从模型实际收到的消息验证记忆位置、追问和隔离。压缩前后无孤立工具消息，摘要失败仍可继续对话。

### 任务 4 · 按 README 实跑完整验收并整理证据

**新增** `tests/test_cli.py`。**修改** `README.md`、`AI_USAGE.md`、`.env.example`、`.gitignore`，仅在验收发现缺陷时修正对应实现并补回归测试。

**接口** 复用前述 CLI 和 run_turn，缺配置时以非零退出码返回可操作提示。

- [ ] 先写并运行 CLI 测试。覆盖无密钥、数据库不可用、正常退出和切换会话。断言缺配置时 `returncode != 0` 且错误信息不含秘密。补齐提示后复跑。
- [ ] 执行下方全部命令。选用全新演示用户，在 A 输入“查广州明天天气，下雨就记一条带伞待办”，再问“刚才为什么要带伞？”；B 输入“记一条周五交周报的待办”，再问“列出我的待办”。A 输入“算一下 (18+6)/3”，退出重开后问“我有哪些待办？”。核对结果 8、两边待办互不可见、重启可恢复。实际演示时记录使用的用户标识。
- [ ] 逐条复跑 README 中全部运行、测试及演示命令，包括会话管理指令。README 写清环境、运行、设计、memory 召回时机与放置、限制和复现步骤。AI_USAGE 按时间记录真实提示、故障、修复及验证证据，区分脚本模型、真实模型、模拟搜索和真实数据库。
- [ ] 核查提交范围与敏感信息，记录全套测试通过、失败、跳过数量。修复后再次运行全套测试和受影响演示。未获真实模型或数据库配置时明确列为未验证，不能用模拟结果代替。

**验证命令**（后两行在独立终端执行，重启 A 时重复 A 的命令）

```powershell
& $py -m pytest tests/test_cli.py -v
& $py -m pytest -ra
& $py main.py --user demo01 --session A
& $py main.py --user demo01 --session B
```

**完成标准** 全套测试无失败或未解释的跳过，真实模型和本机 MySQL57 双窗口演示逐项有实测记录，文档命令与行为一致。任一必验项未运行即标记验收未完成。
