# AI 使用规范 — sp-live 指令触发指南

本文档规定 AI（Claude 等）在接收到用户请求时，应如何选择 `python -m sp_live` 的指令。**核心原则：一个意图只触发一条指令，禁止为同一请求跑多条命令。**

---

## 意图 → 指令映射表

| 用户意图 | 应调用的指令 | ❌ 禁止同时调用 |
|---|---|---|
| 日报、今日工作、今天做了什么 | `python -m sp_live` | 不要同时跑 stats / compare |
| 周报、本周总结、这周做了什么 | `python -m sp_live -r week` | 不要同时跑 stats / compare |
| 月报、本月总结 | `python -m sp_live -r month` | 不要同时跑 stats / compare |
| 年报 | `python -m sp_live -r year` | — |
| **统计数据**、工作数据、耗时统计、按标签/项目分布 | `python -m sp_live -t stats -r <range>` | **不要同时跑 report** |
| **周期对比**、环比、本周 vs 上周、趋势 | `python -m sp_live -t compare -r <range>` | 不要同时跑 report（stats 已包含在 compare 输出中） |
| 任务队列、帮我排序、优先级 | `python -m sp_live -t queue` | — |
| 已完成、完成了什么 | `python -m sp_live -t done -r <range>` | — |
| 创建了哪些任务 | `python -m sp_live -t created -r <range>` | — |
| 未完成、还有哪些没做 | `python -m sp_live -t incomplete` | — |

---

## 关键规则

### 1. 一个意图 = 一条指令

用户说"统计这周数据"时，**只跑 stats**，不要同时跑 report 或 compare。

用户说"写周报"时，**只跑 report**，不要同时跑 stats。

只有用户**明确同时要求多项**时（如"给我周报和统计数据"），才跑多条。

### 2. 区分"报告"和"统计"

- **报告（report）**：输出 Markdown，包含任务标题、标签、备注等**人类可读的叙述性内容**。用于撰写日报/周报。
- **统计（stats）**：输出 JSON，仅含数字聚合（耗时、任务数、按日/项目/标签分布），**不含任何任务标题或详情**。用于数据分析、绘图、趋势解读。
- **对比（compare）**：输出 JSON，包含两个周期的 stats + diff。stats 已内嵌其中，**不需要再单独跑 stats**。

判断方法：看用户想要的是"内容"还是"数字"。

### 3. compare 已包含 stats

`compare` 输出的 `periodA` 和 `periodB` 字段各自就是一份完整的 stats。如果你需要对比数据，**只跑 compare**，它已经自带两个周期的统计。

### 4. 禁止阅读源代码来推断用法

**一切用法以本文档、README.md、CLAUDE.md 为准。** 不要为了理解参数行为或时间范围计算逻辑而去读 `main.py`、`utils.py` 等源文件。源代码可能包含未文档化的实现细节，不应作为使用依据。

只有在以下情况才允许读源码：
- 用户明确要求排查 bug 或修改代码
- 运行时报错，且文档无法解释原因

### 5. 非工作统计类查询直接读 API

以下场景不需要经过 sp-live，直接用 HTTP 请求 API：
- 单次 CRUD（读/改/删一个任务）
- 切换任务状态（标记完成/取消完成）
- 启动/停止任务计时
- 简单查询（查某个标签下有哪些任务）

API 文档参见 `sp-api-manual.md`。

---

## 示例

| 用户说 | 正确做法 | 错误做法 |
|---|---|---|
| "今天的日报" | `sp_live` | ❌ 同时跑 stats |
| "这周工作数据统计" | `sp_live -t stats -r week` | ❌ 同时跑 `-r week`（report） |
| "本周和上周对比" | `sp_live -t compare -r week` | ❌ 再单独跑 stats |
| "帮我看看这周干了啥，和上周比怎么样" | `sp_live -t compare -r week`（内含 stats + diff） | ❌ 跑 report + compare |
| "帮我排一下任务优先级" | `sp_live -t queue` | ❌ 同时跑 report |
| "写周报，顺便给我统计数据" | `sp_live -r week` + `sp_live -t stats -r week`（用户明确要两项） | — |

---

## 设计哲学

```
用户意图 → 单一指令 → 单一输出格式（Markdown 或 JSON）

report  → Markdown（给人看）
stats   → JSON（给数据分析）
compare → JSON（内含 stats + diff）
queue   → JSON（给 AI 排序）
done/created/incomplete → Markdown（给人看）
```
