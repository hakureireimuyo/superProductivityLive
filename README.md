# sp-live — Super Productivity CLI 工具集

基于 Super Productivity Local REST API 的命令行工具，支持日报生成、任务队列编排、统计分析和周期对比。通过 `python -m sp_live` 调用，自动从本地 API 获取实时数据。

## 前置条件

- **Super Productivity Electron 桌面端**：Web 端和移动端不支持 Local REST API
- **启用 REST API**：Settings → Misc → Enable local REST API
- **应用运行中**：API 监听 `http://127.0.0.1:3876`，端口固定不可配置
- **Python 3.8+**

## 快速开始

```bash
# 今日日报（最常用）
python -m sp_live

# 本周周报
python -m sp_live -r week

# 查看帮助
python -m sp_live --help
```

## 命令类型概览

| 类型 | 用途 | 输出格式 | 用法示例 |
|---|---|---|---|
| `report` (默认) | 日报/周报 | Markdown | `sp-live` / `sp-live -r week` |
| `queue` | 任务队列，供 AI 排序 | JSON | `sp-live -t queue` |
| `stats` | 统计分析（年/月/日） | JSON | `sp-live -t stats -r month` |
| `compare` | 周期对比（本周 vs 上周等） | JSON | `sp-live -t compare -r week` |
| `done` | 已完成任务 | Markdown | `sp-live -t done -r today` |
| `created` | 创建的任务 | Markdown | `sp-live -t created -r week` |
| `incomplete` | 所有未完成任务 | Markdown | `sp-live -t incomplete` |

## 详细用法

### 1. report — 日报/周报（默认）

生成结构化 Markdown 日报，包含四个板块：投入时间的任务、已完成、新创建、所有未完成。

```bash
sp-live                            # 今日日报
sp-live -r today                   # 同上
sp-live -r yesterday               # 昨日日报
sp-live -r week                    # 本周周报（周一 ~ 周日）
sp-live -r month                   # 本月报告（1 号 ~ 今天）
sp-live -r year                    # 本年报告（1 月 1 号 ~ 今天）
sp-live -s 2026-07-10 -e 2026-07-16  # 自定义范围
sp-live -r week -o weekly_report.md  # 写入文件
```

输出 Markdown 结构：
- `## 今日/本周投入时间的任务` — 有 `timeSpentOnDay` 记录但未完成的任务
- `## 今日/本周完成` — 在时间范围内标记完成的任务
- `## 今日/本周创建` — 在时间范围内创建的任务
- `## 所有未完成任务` — 全部未完成任务的参考列表

自动过滤规则：
- 标签名为"循环"的任务会被自动排除
- `repeatCfgId` 非空的任务会被自动排除

### 2. queue — 任务队列（AI 排序用）

取所有未完成且非循环任务，裁剪到最小字段集，输出 JSON。Python 仅负责过滤和裁剪，任务的优先级排序由 Claude 根据数据完成。

```bash
sp-live -t queue                    # 基础：排除已完成 + 排除循环
sp-live -t queue --include-done     # 含已完成任务
sp-live -t queue --keep-recurring   # 保留循环任务
sp-live -t queue --project <ID>     # 按项目 ID 过滤
sp-live -t queue --tag EM_URGENT    # 按标签 ID 过滤
```

输出 JSON 每个任务包含的字段：
- `id`, `title`, `isDone`, `timeSpent`（必有）
- `tags` — 标签名数组（KANBAN_ 前缀的看板内部标签已过滤）
- `projectId`
- `recentActivity` — 最近 14 天的每日耗时 `{"YYYY-MM-DD": ms}`
- `dueDay`, `deadlineDay` — 截止日期
- `modified`, `created` — 日期字符串
- `notes` — 截断到 500 字符

### 3. stats — 统计分析

在时间范围内按日、项目、标签三维聚合统计数据。**不含任何任务标题或详情**，结果大小不随任务数膨胀。

```bash
sp-live -t stats -r today           # 今日统计
sp-live -t stats -r week            # 本周统计（含逐日明细）
sp-live -t stats -r month           # 本月统计
sp-live -t stats -r year            # 本年统计
sp-live -t stats -s 2026-07-01 -e 2026-07-18  # 自定义
```

输出 JSON 结构：
```json
{
  "range": { "start": "YYYY-MM-DD", "end": "YYYY-MM-DD" },
  "summary": {
    "totalFiltered": 45,        // 过滤后任务总数
    "createdInRange": 15,       // 范围内创建
    "doneInRange": 15,          // 范围内完成
    "activeInRange": 12,        // 范围内有耗时记录的任务数
    "timeSpentInRange": 216530000  // 范围内总耗时（毫秒）
  },
  "daily": [
    { "date": "2026-07-12", "created": 0, "done": 0, "timeSpent": 90435000, "activeCount": 3 }
    // ... 仅包含有数据的日期
  ],
  "byProject": [
    { "id": "...", "title": "...", "taskCount": 12, "timeSpent": 123456000 }
    // ... 按耗时降序
  ],
  "byTag": [
    { "id": "...", "title": "...", "taskCount": 8, "timeSpent": 98765000 }
    // ... 按耗时降序（KANBAN_ 标签已过滤）
  ]
}
```

### 4. compare — 周期对比

对比两个等长时间周期的统计数据。默认自动取前推等长周期作为对比期。

```bash
sp-live -t compare -r today         # 今日 vs 昨日
sp-live -t compare -r week          # 本周 vs 上周
sp-live -t compare -r month         # 本月 vs 上月
# 自定义两个周期：
sp-live -t compare -s 2026-07-11 -e 2026-07-17 \
    --compare-start 2026-07-04 --compare-end 2026-07-10
```

输出 JSON 结构：
```json
{
  "periodA": { "label": "2026-07-12 ~ 2026-07-19", "...": "完整 stats" },
  "periodB": { "label": "2026-07-05 ~ 2026-07-12", "...": "完整 stats" },
  "diff": {
    "createdInRange": -15,
    "doneInRange": -5,
    "activeInRange": 4,
    "timeSpentInRange": 195476000  // 周期B - 周期A，正数=增长
  }
}
```

`diff` 中的数值为 `周期B - 周期A`，正数表示增长。

## AI 工作流（Claude 如何使用本工具）

### 日报

1. `python -m sp_live` 或 `python -m sp_live -r yesterday`
2. 读取输出的 Markdown 内容
3. 按固定结构撰写日报：今日工作 → 今日完成 → 问题与解决 → 明日计划
4. 过滤标签含"循环"的任务，不在日报中呈现

### 周报

1. `python -m sp_live -r week`
2. 读取 Markdown 输出
3. 撰写周报：本周投入 → 按标签归类 → 本周完成 → 问题与方案 → 下周计划

### 任务排序

1. `python -m sp_live -t queue`
2. 读取 JSON，根据 tags（优先级）+ recentActivity（活跃度）+ dueDay/deadlineDay（时间压力）+ timeSpent（投入度）+ modified（最近改动）综合排序
3. 输出排序后的任务优先级列表

### 数据分析

1. `python -m sp_live -t stats -r week` 获取统计
2. `python -m sp_live -t compare -r week` 获取环比
3. 基于 JSON 数据解读趋势、发现异常

## 分工策略

| 层级 | 工具 | 适用场景 |
|---|---|---|
| **Python 封装** (sp-live) | 有业务逻辑的复杂流程 — 日报/周报生成、统计分析、周期对比、任务队列过滤 | |
| **直接 API** (curl) | 单次 CRUD、状态切换、任务计时控制、简单查询 | |

直接 API 操作参见 `sp-api-manual.md`（项目根目录）。

## 项目结构

```
sp_live/
├── __init__.py      # 包标记
├── __main__.py      # python -m sp_live 入口
├── main.py          # CLI 参数解析 & 编排
├── client.py        # REST API HTTP 客户端 + 数据解析
├── models.py        # Task / Tag / Project 数据模型
├── filters.py       # 任务筛选 + 任务队列过滤
├── exporter.py      # Markdown 格式导出（日报/周报）
├── stats.py         # 统计分析 + 周期对比
└── utils.py         # 时间范围计算
```

## 完整 CLI 参数速查

```
sp-live [选项]

核心选项:
  -t, --type TYPE     导出类型: report|queue|stats|compare|done|created|incomplete
                      默认: report
  -r, --range RANGE   时间范围: today|yesterday|week|month|year
                      默认: today
  -s, --start DATE    自定义开始日期 (YYYY-MM-DD)，需同时指定 --end
  -e, --end DATE      自定义结束日期 (YYYY-MM-DD)，需同时指定 --start
  -o, --output PATH   输出文件路径，不指定则输出到控制台
  --base-url URL      API 地址，默认 http://127.0.0.1:3876

queue 专属:
  --include-done       包含已完成任务
  --keep-recurring     保留循环任务
  --project ID         按项目 ID 过滤
  --tag ID             按标签 ID 过滤

compare 专属:
  --compare-start DATE 对比期开始日期 (YYYY-MM-DD)
  --compare-end DATE   对比期结束日期 (YYYY-MM-DD)
                      默认自动取前推等长周期
```

## 关键数据约定

- **时间单位**：API 返回的时间均为毫秒（`timeSpent`, `timeEstimate`, `created`, `modified`）
- **日期格式**：`dueDay` / `deadlineDay` 为 `YYYY-MM-DD` 字符串
- **循环任务识别**：双重信号 — `repeatCfgId` 非空 或 标签名含"循环"
- **项目常量**：`INBOX_PROJECT` = 收件箱
- **标签常量**：`TODAY` = 今日任务；看板标签以 `KANBAN_` 为前缀
- **UTC 时区**：时间戳转换使用 UTC，避免跨时区偏移
