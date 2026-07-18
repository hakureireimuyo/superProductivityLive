# CLAUDE.md — Super Productivity Live CLI

基于 Super Productivity Local REST API 的命令行工具。通过 `python -m sp_live` 调用。

## ⚠️ 核心铁律：一个意图 = 一条指令

**禁止为同一用户请求同时调用多条 sp-live 命令。** 详细映射表见 [`AI-USAGE.md`](./AI-USAGE.md)。

快速判断：

| 用户说… | 只跑这一条 |
|---|---|
| 日报/周报/今天做了什么 | `python -m sp_live -r <today\|week>` |
| **统计**/数据/耗时分布 | `python -m sp_live -t stats -r <range>` |
| 对比/环比/本周vs上周 | `python -m sp_live -t compare -r <range>` |
| 任务队列/排序/优先级 | `python -m sp_live -t queue` |

- **report** = Markdown 任务叙述（给人看）
- **stats** = JSON 数字聚合（给数据分析）
- **compare** = JSON，**已内嵌两个周期的 stats，不要额外再跑 stats**
- **queue** = JSON 任务裁剪列表（给 AI 排序用）

## 常用命令

```bash
python -m sp_live                          # 今日日报
python -m sp_live -r week                  # 本周周报
python -m sp_live -t stats -r week         # 本周统计（JSON）
python -m sp_live -t compare -r week       # 本周 vs 上周对比（JSON）
python -m sp_live -t queue                 # 任务队列（JSON）
python -m sp_live -t done -r today         # 今日完成
python -m sp_live -t incomplete            # 所有未完成
python -m sp_live --help                   # 完整参数
```

## 项目结构

```
sp_live/
├── __main__.py      # python -m sp_live 入口
├── main.py          # CLI 参数解析 & 编排
├── client.py        # REST API HTTP 客户端
├── models.py        # Task / Tag / Project 数据模型
├── filters.py       # 任务筛选 & 队列过滤
├── exporter.py      # Markdown 导出（日报/周报）
├── stats.py         # 统计分析 & 周期对比
└── utils.py         # 时间范围计算
```

API 文档: `sp-api-manual.md` | AI 使用规范: `AI-USAGE.md`
