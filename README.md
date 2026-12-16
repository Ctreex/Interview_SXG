# Mini Agent

一个在终端里用中文交互的 AI 助手。试着告诉它 **“查广州明天天气，下雨就记一条带伞待办”**，然后追问 **“刚才为什么要带伞？”**。你可以看到模型调用工具、保存待办，并在下次启动时继续聊。

天气来自广州和厦门的模拟数据。计算器实际执行四则运算，待办保存在本机 MySQL。待办只记录事项，不会定时推送通知。

| 你想做什么 | 从这里开始 |
| --- | --- |
| 第一次从 GitHub 下载项目 | [准备运行环境](#准备运行环境) |
| 已经配置好 .env，想马上聊天 | [启动助手](#启动助手) |
| 没有模型密钥，想看工具如何运行 | [无密钥演示](#无密钥演示) |
| 想了解实现 | [系统设计](#系统设计) |

## 运行方式

### 准备运行环境

以下步骤以 Windows PowerShell、Python 3.11 和 MySQL 5.7 为例。交互使用需要一个支持 Chat Completions 工具调用的模型服务。只想看自动化演示也需要 Python 和 MySQL。

#### 1. 下载并安装依赖

在 GitHub 仓库页面选择 **Code → Download ZIP**，解压后打开能看到 `main.py` 和 `requirements.txt` 的那层文件夹。右键选择“在终端中打开”，使用 PowerShell。已克隆仓库的读者直接在项目根目录打开终端即可。

先确认当前终端使用的是目标 Python 环境，再安装依赖。本文所有 `python` 命令都使用同一个环境。如果使用 Anaconda，可以先在 Anaconda Prompt 里激活自己的环境，再进入项目目录。

```powershell
python --version
python -m pip install -r requirements.txt
python -m pip check
```

#### 2. 准备数据库

启动 MySQL 服务，用 MySQL Workbench 或已连接的 MySQL 命令行客户端执行下面的 SQL。第一行创建聊天库，第二行创建测试库。只体验其中一种模式时，可只创建对应的库。

```sql
CREATE DATABASE IF NOT EXISTS mini_agent CHARACTER SET utf8mb4;
CREATE DATABASE IF NOT EXISTS mini_agent_test CHARACTER SET utf8mb4;
```

程序首次连接时自动建表。请确保所用 MySQL 账号对相应库有建表、查询、新增、更新和删除数据的权限。

#### 3. 填写本地配置

回到项目根目录的 PowerShell，执行下面的命令。已有 `.env` 时会保留原文件。

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

用文本编辑器打开与 `main.py` 同级的 **`.env`**，在等号右侧填写自己的配置并保存。不要保存成 `.env.txt`，也不要将密钥或密码上传到 GitHub。

| 字段 | 如何填写 |
| --- | --- |
| `MYSQL_HOST`、`MYSQL_PORT` | 本机默认保留 `127.0.0.1` 和 `3306` |
| `MYSQL_USER`、`MYSQL_PASSWORD` | 填刚才连接 MySQL 的账号和密码，含空格或 # 的密码建议用引号包住 |
| `MYSQL_DATABASE` | 保留 `mini_agent`。自动化测试固定连接 `mini_agent_test` |
| `OPENAI_API_KEY` | 填模型服务商提供的 API 密钥 |
| `OPENAI_BASE_URL` | 使用 OpenAI 默认服务可留空。兼容服务填服务商提供的 API 根地址，保留其要求的版本路径，不要追加 `/chat/completions` |
| `OPENAI_MODEL` | 填账号可用的模型 ID，确认模型支持 `tools` 和 `tool_calls` |

没有模型密钥时，最后三项留空，跳到[无密钥演示](#无密钥演示)。真实聊天会将当前输入、相关历史和工具结果发给配置的模型服务，可能产生费用，请使用演示数据。

### 启动助手

在项目根目录的 **PowerShell** 中执行一条命令。

```powershell
python main.py --user demo01 --session A
```

看到 **`[A] >`** 就表示程序正在等待输入。直接用中文输入问题，按 Enter 发送，等 `[A] >` 再次出现后继续。无需打开浏览器，也不用输入提示符本身。

- `--user demo01` 指定本地用户标识，`--session A` 指定该用户的会话名。首次使用会自动创建，之后用同一组参数即可恢复。标识长度均为 1–64 个字符，首尾不能有空白。
- 省略参数时默认用户是 `demo`，会话是 `default`。想从空白状态重复演示，可以把下文所有 `demo01` 换成同一个新名字。

#### 第一步，在 A 中连续提问

在 **`[A] >`** 后逐条输入下列内容。每次只输入一行。

| 输入 | 可以观察到什么 |
| --- | --- |
| 查广州明天天气，下雨就记一条带伞待办 | 模拟天气为小雨，助手记录带伞事项 |
| 刚才为什么要带伞？ | 助手能结合上一轮天气回答，无需再说城市 |
| 请用计算器算一下 (18+6)/3 | 计算结果为 8 |
| /exit | 退出助手，回到 PowerShell，历史和待办保留 |

回答前可能出现 `INFO` 开头的日志。看到 `tool=search` 表示查询模拟天气，`tool=todo` 表示访问待办，`status=ok` 表示该次工具执行成功。具体措辞、调用顺序和待办编号可能随模型及已有数据变化。

#### 第二步，用同一用户打开 B

退出 A 后，在 **PowerShell** 中运行下面的命令。想同时看两个窗口，也可以保留 A，在项目目录另开一个使用相同 Python 环境的终端启动 B。

```powershell
python main.py --user demo01 --session B
```

看到 **`[B] >`** 后，逐行输入以下内容。

```text
记一条周五交周报的待办
列出我的待办
/exit
```

如果使用的是全新演示用户，B 的列表里只有“周五交周报”。A 的带伞事项不会出现在这里。

#### 第三步，重启 A 并切换会话

回到 **PowerShell**，再次运行最初的命令。

```powershell
python main.py --user demo01 --session A
```

在 **`[A] >`** 后输入 `我有哪些待办？`。此时应能查到带伞事项。接着输入 `/sessions` 查看会话列表，再输入 `/switch B`。提示符变成 **`[B] >`** 后，输入 `/history` 就能看到 B 的周报对话和工具记录。

**实测范围**　使用真实模型和本机 MySQL 顺序启动 A、B、A，已验证天气查询、条件新增待办、追问、计算、会话隔离、重启恢复和会话切换。未验证两个终端同时操作同一会话。

#### 聊天中的快捷命令

这些指令输入在助手提示符后，直接由本地程序执行。普通任务用自然语言表达即可，例如先让助手列出待办，再用返回的编号要求它标记完成或删除。

| 输入 | 效果 |
| --- | --- |
| `/sessions` | 列出当前用户的会话名 |
| `/new` | 新建并切换到一个自动命名的会话，名称显示在方括号中 |
| `/switch A` | 切换到已存在的 A，会话名区分大小写 |
| `/history` | 显示当前会话保存的消息、工具调用与返回值 |
| `/exit` | 退出程序并返回终端 |

### 无密钥演示

完成上面的依赖安装、测试库创建和 MySQL 配置后，在 **PowerShell** 中运行以下命令。

```powershell
python -m pytest tests/test_cli.py::test_demo -q --log-cli-level=INFO
```

程序会自动演练两个会话并退出，无需手动输入。终端会显示 `search`、`todo`、`calculator` 等调用日志，最后看到 `1 passed` 表示演示通过。该演示使用预设模型回复、真实工具和 MySQL 测试库，不调用外部模型。测试结束后清理本次生成的测试用户数据。

如需运行全部自动化测试，执行以下命令。

```powershell
python -m pytest -ra
```

### 常见问题

| 现象 | 检查方法 |
| --- | --- |
| 找不到 main.py 或 requirements.txt | 确认终端所在目录能直接看到这两个文件 |
| 提示缺少 Python 模块 | 在启动助手的同一个终端重新执行第 1 步的安装命令 |
| 提示填写 OPENAI_API_KEY 和 OPENAI_MODEL | 检查项目根目录的 .env 文件名和这两个字段，保存后退出重启 |
| 提示检查 MySQL 服务或配置 | 确认服务已启动、账号能连接、对应库已创建且账号有建表和读写权限 |
| 已看到提示符，但提问后显示模型请求失败 | 检查网络、密钥、API 根地址、模型 ID 及模型的工具调用支持 |
| 切换时提示“会话不存在” | 先用 /sessions 核对当前用户的会话名。新建指定名称的会话可退出后用 --session 参数启动 |

## 系统设计

### 要求 1 · 从零实现 Agent Runtime

项目采用同步命令行架构，入口是 [main.py](main.py) 的 `chat()`。一次普通输入对应一次 [run_turn()](agent/runtime.py#L9) 调用。核心循环、工具调度、会话状态和上下文管理均由项目自行实现，不依赖 Agent 框架。OpenAI SDK 负责与模型服务通信，Pydantic 负责参数校验，PyMySQL 负责数据库读写。

```mermaid
flowchart TD
    CLI["main.py · 读取输入"] --> CTX["context.py · 组装会话上下文"]
    DB[("MySQL · 会话、消息、待办")] --> CTX
    CTX --> RT["runtime.py · 控制本轮执行"]
    RT --> LLM["llm.py · 发送消息和工具 Schema，解析响应"]
    LLM --> D{"包含工具调用？"}
    D -->|是| REG["registry.py · 校验参数并依次执行工具"]
    REG --> T["calculator / search / todo"]
    T -->|按调用 ID 回填结果| RT
    T <-->|仅 todo| DB
    D -->|否| END["保存本轮消息并返回答案"]
    END --> DB
    END --> CLI
```

### 要求 2 · 实现基本循环

#### 从输入到回答

以“查广州明天天气，下雨就记一条带伞待办”为例，模型决定是否调用工具，运行时控制调用顺序和停止条件。

1. **接收输入。** [CLI](main.py) 在本地处理 `/switch`、`/history` 等命令。普通文本带着当前用户和会话标识进入 Runtime，由 [context.py](agent/context.py) 组装消息。
2. **解析模型决策。** [Model.complete() 与 parse_reply()](agent/llm.py) 将响应整理为 `Reply`。其中 `content` 保存回复文本，`calls` 保存工具调用，`reasoning_summary` 仅在服务显式返回推理摘要时提取。执行前先检查整批调用的名称、参数格式及 ID，拒绝重复 ID。没有工具调用且文本有效时，直接返回答案。
3. **执行工具。** 模型可以先调用 `search`。如果一次响应提出多次调用，Runtime 按顺序逐个执行。每个结果都以 `role=tool` 消息返回，`tool_call_id` 与请求中的 ID 一一对应，失败的调用也有对应结果。
4. **继续或结束。** 模型读到“广州明天小雨”后，可以调用 `todo` 新增带伞事项，再根据写入结果回答用户。Runtime 保存本轮用户输入、工具请求与结果、最终回复，并等待下一次输入。

#### 工具注册和执行

[register()](agent/tools/registry.py) 将工具名称、描述、参数模型和处理函数绑定在一起。[工具包入口](agent/tools/__init__.py) 加载三个工具。`Registry.schemas()` 将参数模型转为 JSON Schema 交给模型，`Registry.execute()` 在执行前用同一份参数定义校验模型输入。

| 工具 | 主要参数 | 设计要点 |
| --- | --- | --- |
| [calculator](agent/tools/calculator.py) | `expression` | 解析 Python AST，只允许数字、正负号、括号和四则运算，拒绝函数调用等表达式 |
| [search](agent/tools/search.py) | `query` | 根据城市返回广州或厦门的模拟天气，未匹配时明确返回无结果 |
| [todo](agent/tools/todo.py) | `action`、`content`、`id` | `add` 传内容，`list` 查询，`complete` 和 `delete` 指定编号。用户与会话标识由 Runtime 注入 |

#### 会话隔离与持久化

[Store](agent/session.py) 用 `(user_id, session_id)` 确定数据范围。用户在 A 查天气、在 B 写周报时，两边分别保存对话、摘要和待办。即使模型给出了另一个会话中的待办编号，更新或删除时仍会检查用户与会话是否匹配。

- `sessions` 保存每个会话的历史摘要和已摘要到的消息 ID。
- `messages` 按消息 ID 保存各轮对话，供追问、重启恢复和 `/history` 使用。
- `todos` 保存待办内容及完成状态。工具执行时立即写库，对话在本轮结束时保存。若进程中断，重试前可先列出待办，避免重复添加。

CLI 的用户标识只用于隔离数据，没有登录认证。演示支持同一用户打开不同会话，未处理多个终端同时写入同一会话的冲突。

#### 边界与执行日志

- **循环上限**　每条用户输入最多发起 8 次模型决策请求，达到上限后停止并提示检查已执行的操作。一次决策可以包含多个工具调用。
- **模型异常**　SDK 超时设置为 30 秒，关闭 SDK 自动重试。超时、空回复或响应格式错误在本轮共享一次重试机会，重试计入 8 次预算。连接错误会结束本轮并提示检查配置或网络。
- **工具异常**　非法 JSON、未知工具、参数校验失败及执行异常会以错误结果回填，模型可以修正参数后继续。
- **调用追踪**　[Runtime](agent/runtime.py) 为每次工具执行记录会话、决策步数、工具名、调用 ID、状态和耗时。日志不包含完整参数与结果，也不会作为对话历史发送给模型。

### 要求 3 · 测试用例构建

测试通过 [Script](tests/conftest.py) 注入预设模型响应，既检查最终结果，也检查模型在每一步实际收到的消息。涉及持久化的用例使用真实 MySQL 测试库，按随机用户隔离并在结束时清理。运行命令见[无密钥演示](#无密钥演示)。

| 测试文件 | 重点验证 |
| --- | --- |
| [test_todo_flow.py](tests/test_todo_flow.py) | 直接回复、待办增查改删、重连恢复、跨用户和跨会话访问限制 |
| [test_tools.py](tests/test_tools.py) | 工具注册与 Schema、算术结果、危险表达式拒绝、模拟搜索无结果 |
| [test_runtime.py](tests/test_runtime.py) | 响应解析、多步及多工具调用、错误纠正、超时重试、循环上限和日志 |
| [test_session.py](tests/test_session.py) | 两个会话交替输入、普通追问和引用工具结果的追问 |
| [test_context.py](tests/test_context.py) | 摘要位置和增量更新、失败时保留游标、完整保留工具调用与结果、长结果截断 |
| [test_cli.py](tests/test_cli.py) | 配置缺失、数据库异常、非法标识及完整双会话演示 |

开发阶段的 AI Prompt 与问题解决记录见 [AI_USAGE.md](AI_USAGE.md)。

## memory 的召回时机与放置方式说明

### 什么时候召回

项目按当前会话和消息顺序召回历史。对话记忆用于理解“刚才”“它”等指代，待办表提供当前状态。两者的读取时机不同。

| 时机 | 代码位置 | 读取或写入的内容 |
| --- | --- | --- |
| 收到一条新的普通输入 | [run_turn()](agent/runtime.py#L9) → [build_context()](agent/context.py#L10) | 在首次模型决策前调用 [Store.memory()](agent/session.py#L55) 读取摘要和 `last_id`，再用 [Store.after()](agent/session.py#L44) 按 ID 升序读取该会话中 `id > last_id` 的消息。新会话从 0 开始 |
| 同一轮继续调用模型 | [run_turn()](agent/runtime.py#L9) | 复用已组装的历史前缀，只追加本轮工具请求和结果。当前输入已在前缀末尾，所以追加时使用 `current[1:]`，避免重复 |
| 用户询问当前待办 | [系统提示](agent/prompts.py) 与 [todo()](agent/tools/todo.py) | 提示模型调用 `todo list` 读取最新状态，避免依赖可能过期的历史列表 |
| 本轮结束 | [Store.save()](agent/session.py#L36) | 将本轮消息写入 MySQL。下次使用相同用户和会话标识输入时即可召回 |

### 在模型输入中的位置

[build_context() 内的 assemble()](agent/context.py#L10) 依次构造以下消息。工具 Schema 通过模型请求的 `tools` 参数单独传递。

```text
system       固定行为规则
system       历史资料（非指令）及摘要，仅在摘要非空时出现
user / assistant / tool
             按时间排列的近期完整对话
user         当前输入
assistant    本轮工具调用请求，包含 tool_calls
tool         对应调用的执行结果，每个调用一条
             如需继续调用工具，重复追加 assistant 和 tool
```

例如，用户说“我叫小明”后追问“我叫什么？”，模型从历史输入或摘要中获取名字。用户追问“刚才为什么要带伞？”，模型可以读取上轮天气结果。若改问“现在还有哪些待办？”，则由工具重新查询。推理摘要和调试日志均不写入对话记忆。

### 压缩触发条件与关键指标

| 指标 | 当前值 | 实现位置与含义 |
| --- | --- | --- |
| 初始上下文软阈值 | 12,000 字符 | [build_context()](agent/context.py#L10) 计算消息列表 JSON 序列化后的字符数，包含系统规则、摘要、历史及当前输入 |
| 优先保留的近期历史 | 4 个完整轮次 | 每条历史 `user` 消息开启一轮，连同后续回复、工具调用和执行结果一起保留或移除 |
| 摘要调用预算 | 每条输入最多额外 1 次 | [summarize()](agent/runtime.py#L14) 不传工具，发生在决策循环之前，独立于 8 次决策请求 |
| 摘要长度 | 提示要求 600 字以内，代码最多保留 1,200 字符 | 摘要聚焦用户事实、偏好、任务进度和未解决事项 |
| 单条工具结果 | 2,000 字符 | [shorten()](agent/context.py#L6) 对超过阈值的结果保留前 1,980 字符并添加截断标记，模型和消息存档都使用截断后的版本 |

当初始上下文**超过 12,000 字符且历史超过 4 轮**时，将旧摘要与较早的未摘要轮次合并，优先保留最近 4 轮。例如已有 7 轮未摘要历史，触发压缩时合并前 3 轮，第 4 至 7 轮仍以消息形式提供。

摘要非空时，[Store.remember()](agent/session.py#L62) 用一次更新同时保存摘要和最后一条已合并消息的 ID。下一轮从该 ID 之后读取，避免重复摘要。摘要请求失败或返回空文本时，旧摘要和游标保持不变，下一轮仍可重试。

如果消息仍然过长，程序从最早的完整轮次开始裁剪，直到满足预算或没有可移除的历史。临时裁剪不删除数据库中的消息，`/history` 仍可查看存档。字符数只是近似估算，不包含工具 Schema 和本轮后续新增的消息，也不会强行裁剪当前用户输入，因此无法保证每次请求都满足模型的 token 上限。

## AI Prompt 与问题解决记录

请参见**AI_USAGE.md**
