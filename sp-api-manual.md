# Super Productivity Local REST API 操作手册

> **前置条件**: Electron 桌面端，需在 Settings → Misc → 启用 Local REST API
> **Base URL**: `http://127.0.0.1:3876`
> **通用响应格式**: `{"ok": true, "data": ...}` / `{"ok": false, "error": {"code": "...", "message": "..."}}`

---

## 1. 健康检查

```bash
curl http://127.0.0.1:3876/health
```

---

## 2. 当前任务 & 计时控制

### 查看当前进行中的任务
```bash
curl http://127.0.0.1:3876/task-control/current
```

### 查看当前任务 + 任务总数
```bash
curl http://127.0.0.1:3876/status
```

### 开始执行某个任务（设为当前任务）
```bash
curl -X POST http://127.0.0.1:3876/task-control/current \
  -H "Content-Type: application/json" \
  -d '{"taskId": "任务ID"}'
```

### 停止当前任务
```bash
curl -X POST http://127.0.0.1:3876/task-control/stop
```

### 清除当前任务（设为无任务状态）
```bash
curl -X POST http://127.0.0.1:3876/task-control/current \
  -H "Content-Type: application/json" \
  -d '{"taskId": null}'
```

---

## 3. 任务查询

### 列出所有活跃任务
```bash
curl http://127.0.0.1:3876/tasks
```

### 按标题搜索
```bash
curl "http://127.0.0.1:3876/tasks?query=关键词"
```

### 按项目筛选
```bash
curl "http://127.0.0.1:3876/tasks?projectId=项目ID"
```

### 查看今日任务
```bash
curl "http://127.0.0.1:3876/tasks?tagId=TODAY"
```

### 查看已归档任务
```bash
curl "http://127.0.0.1:3876/tasks?source=archived"
```

### 包含已完成任务
```bash
curl "http://127.0.0.1:3876/tasks?includeDone=true"
```

### 查看全部（活跃+归档）
```bash
curl "http://127.0.0.1:3876/tasks?source=all"
```

### 获取单个任务详情
```bash
curl http://127.0.0.1:3876/tasks/任务ID
```

### 组合查询：今日未完成的会议相关任务
```bash
curl "http://127.0.0.1:3876/tasks?tagId=TODAY&query=会议&includeDone=false"
```

---

## 4. 创建任务

### 创建基础任务（放入收件箱）
```bash
curl -X POST http://127.0.0.1:3876/tasks \
  -H "Content-Type: application/json" \
  -d '{"title": "任务标题", "projectId": "INBOX_PROJECT"}'
```

### 创建带详情的完整任务
```bash
curl -X POST http://127.0.0.1:3876/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "title": "完成任务标题",
    "projectId": "项目ID",
    "notes": "详细备注内容",
    "timeEstimate": 3600000,
    "dueDay": "2026-07-20",
    "plannedAt": 1721289600000,
    "tagIds": ["标签ID1", "标签ID2"]
  }'
```

> **时间单位**: `timeEstimate` 和 `timeSpent` 为**毫秒**，3600000 = 1 小时
> **日期格式**: `dueDay` 为 `YYYY-MM-DD` 字符串；`plannedAt` 和 `dueWithTime` 为 Unix 毫秒时间戳

### 创建子任务（父任务必须为顶级任务）
```bash
curl -X POST http://127.0.0.1:3876/tasks \
  -H "Content-Type: application/json" \
  -d '{"title": "子任务标题", "parentId": "父任务ID"}'
```

> ⚠️ 子任务**自动继承**父任务的 `projectId`，不能设置自己的标签。传 `projectId` 或 `tagIds` 会报 400。

> ⚠️ 不能创建时直接设 `subTaskIds`。需先创建父任务，再逐个创建子任务。

---

## 5. 更新任务

### 修改标题
```bash
curl -X PATCH http://127.0.0.1:3876/tasks/任务ID \
  -H "Content-Type: application/json" \
  -d '{"title": "新标题"}'
```

### 修改备注
```bash
curl -X PATCH http://127.0.0.1:3876/tasks/任务ID \
  -H "Content-Type: application/json" \
  -d '{"notes": "新的备注内容"}'
```

### 标记为完成
```bash
curl -X PATCH http://127.0.0.1:3876/tasks/任务ID \
  -H "Content-Type: application/json" \
  -d '{"isDone": true}'
```

### 设置预估时间
```bash
curl -X PATCH http://127.0.0.1:3876/tasks/任务ID \
  -H "Content-Type: application/json" \
  -d '{"timeEstimate": 7200000}'
```

### 记录已花费时间
```bash
curl -X PATCH http://127.0.0.1:3876/tasks/任务ID \
  -H "Content-Type: application/json" \
  -d '{"timeSpent": 1800000}'
```

### 设置截止日期
```bash
curl -X PATCH http://127.0.0.1:3876/tasks/任务ID \
  -H "Content-Type: application/json" \
  -d '{"dueDay": "2026-07-25"}'
```

### 移动到另一个项目（自动移动所有子任务）
```bash
curl -X PATCH http://127.0.0.1:3876/tasks/任务ID \
  -H "Content-Type: application/json" \
  -d '{"projectId": "目标项目ID"}'
```

### 添加/修改标签
```bash
curl -X PATCH http://127.0.0.1:3876/tasks/任务ID \
  -H "Content-Type: application/json" \
  -d '{"tagIds": ["标签ID1", "标签ID2"]}'
```

### 批量更新（一次修改多个字段）
```bash
curl -X PATCH http://127.0.0.1:3876/tasks/任务ID \
  -H "Content-Type: application/json" \
  -d '{
    "title": "新标题",
    "notes": "新备注",
    "isDone": true,
    "timeSpent": 3600000,
    "projectId": "目标项目ID",
    "tagIds": ["标签ID1"]
  }'
```

> ⚠️ **不可修改字段**: `parentId` 和 `subTaskIds` 不能通过 PATCH 修改（返回 400）。如需重新组织父子关系，需删除任务后重建。
> ⚠️ 子任务的 `projectId` 继承自父任务，不能直接修改（返回 400）。

**可被 PATCH 修改的字段完整列表**: `title`, `notes`, `isDone`, `timeEstimate`, `timeSpent`, `projectId`, `tagIds`, `dueDay`, `dueWithTime`, `plannedAt`

---

## 6. 任务生命周期管理

### 归档任务
```bash
curl -X POST http://127.0.0.1:3876/tasks/任务ID/archive
```

### 从归档恢复
```bash
curl -X POST http://127.0.0.1:3876/tasks/任务ID/restore
```

### 快速开始任务
```bash
curl -X POST http://127.0.0.1:3876/tasks/任务ID/start
```

### 删除任务
```bash
curl -X DELETE http://127.0.0.1:3876/tasks/任务ID
```

---

## 7. 项目 & 标签

### 列出所有项目
```bash
curl http://127.0.0.1:3876/projects
```

### 按名称搜索项目
```bash
curl "http://127.0.0.1:3876/projects?query=项目名关键词"
```

### 列出所有标签
```bash
curl http://127.0.0.1:3876/tags
```

### 按名称搜索标签
```bash
curl "http://127.0.0.1:3876/tags?query=标签名关键词"
```

---

## 8. 常用组合操作

### 快速开始执行一个已有任务
```bash
curl -X POST http://127.0.0.1:3876/task-control/current \
  -H "Content-Type: application/json" \
  -d '{"taskId": "任务ID"}'
```

### 创建今日任务并立即开始
```bash
# Step 1: 创建任务
TASK_ID=$(curl -s -X POST http://127.0.0.1:3876/tasks \
  -H "Content-Type: application/json" \
  -d '{"title": "新任务", "projectId": "INBOX_PROJECT", "plannedAt": '$(date +%s%3N)'}' \
  | jq -r '.data.id')
# Step 2: 设为当前任务
curl -X POST http://127.0.0.1:3876/task-control/current \
  -H "Content-Type: application/json" \
  -d "{\"taskId\": \"$TASK_ID\"}"
```

### 停止当前任务并归档
```bash
# Step 1: 获取当前任务 ID
TASK_ID=$(curl -s http://127.0.0.1:3876/task-control/current | jq -r '.data.id')
# Step 2: 停止
curl -X POST http://127.0.0.1:3876/task-control/stop
# Step 3: 归档
curl -X POST http://127.0.0.1:3876/tasks/$TASK_ID/archive
```

### 归档所有已完成任务（jq + xargs）
```bash
curl -s "http://127.0.0.1:3876/tasks?includeDone=true" \
  | jq -r '.data[] | select(.isDone == true) | .id' \
  | while read id; do
      curl -s -X POST "http://127.0.0.1:3876/tasks/$id/archive"
    done
```

---

## 9. 错误码速查

| 错误码 | HTTP 状态 | 含义 |
|---|---|---|
| `TASK_NOT_FOUND` | 404 | 任务不存在 |
| `PROJECT_NOT_FOUND` | 404 | 目标项目不存在或已归档 |
| `INVALID_INPUT` | 400 | 请求体无效或字段类型错误（查看 `error.details`） |
| `UNSUPPORTED_FIELD` | 400 | 该字段不能通过此接口修改（如 `parentId`, `subTaskIds`） |
| `NOT_FOUND` | 404 | 路由不存在 |
| `INTERNAL_ERROR` | 500 | 内部服务器错误 |

---

## 10. 注意事项

- **仅 Electron 桌面端**可用，Web 端和移动端不支持
- **端口固定** 3876，不可配置
- **超时** 15 秒
- **无鉴权**，仅接受 localhost 连接，安全依赖本地绑定
- **时间单位均为毫秒**：`timeEstimate`, `timeSpent`, `plannedAt`, `dueWithTime`
- **项目 ID 常量**：收件箱为 `INBOX_PROJECT`
- **标签 ID 常量**：今日任务用 `TODAY`
