# 核心业务链路与状态机（Journeys & State Machines）

> 用最精炼的 Mermaid 图和要点记录系统的核心主干流程，帮人和 AI 在 2 分钟内建立全局心智模型。

## 1. 核心用户旅程

- **旅程 A**：_角色 → 触发动作 → 关键校验 → 持久化/下游通知 → 终态_

## 2. 核心实体状态机

```mermaid
stateDiagram-v2
    [*] --> Draft : 创建草稿
    Draft --> Submitted : 提交
    Submitted --> Approved : 审批通过
    Submitted --> Rejected : 驳回
    Rejected --> Draft : 修改重提
```
