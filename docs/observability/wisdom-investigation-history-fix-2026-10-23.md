# Wisdom-Oldman 调查历史显示修复

> **历史修复记录（2026-10-23）：** 文中进程号、缺口数量与本机服务状态为当时观察；
> 只读数据源与权限约束见 [Observatory 只读规则](../../rules/observatory-readonly-sources.md)
> 和 [Observatory ADR](../adr/0003-standalone-read-only-observatory.md)，后续面板排查见
> [2026-11-11 空白面板记录](../operations/wisdom-observatory-blank-panel-20261111.md)，部署核对见
> [发布手册](../operations/agent-development-and-release.md)。

日期：2026-10-23（Asia/Kuala_Lumpur）

## 问题与原因

调查未在运行时，「证据攻关推进流」显示空列表，过去完成或中止的缺口也看不到。

1. 前端只使用第一个 ACTIVE 主题的单个 Orbit。其他主题、归档主题及较早 Orbit 的记录被遗漏。
2. Wisdom 生产数据已迁移至 alandelone-server-001，观测台仍读取本地数据库；旧的按文件修改时间选库逻辑还会覆盖明确配置的路径。
3. ACTIVE 知识主题并不代表正在执行调查，不能用它判定 Agent 正在运行。

## 已完成的修改

- 根据既有 remote-owner 标记，沿当前 SSH 身份以严格只读事务读取服务器上的 Wisdom 数据。使用内存缓存；未恢复、复制或创建本地生产数据库。
- 汇总所有主题及其全部 Orbit，保留没有绑定主题的原始 Orbit。已攻关缺口和未完成缺口均显示，详情链接指向对应原记录。
- 保留 STOPPED、FAILED、BUDGET_EXHAUSTED 等原状态。只有实际 RUNNING 周期、有效租约和所属 ACTIVE Orbit 同时成立，才显示正在攻关。
- 已配置的数据路径优先，不再按其他文件的修改时间覆盖配置。
- 本机观测台服务已加载修复；旧 PID55184、新 PID110908。没有重启服务器服务或 Hermes gateway，也没有启动或重跑研究、调用模型或发送消息。

## 实际读取结果

| 项目 | 数量或状态 |
|---|---|
| 知识主题 | 4 |
| 原始调查 Orbit | 5 |
| 调查缺口 | 18 |
| 已攻关缺口 | 6 |
| 未完成缺口 | 12 |
| 正在运行 | 0 |
| 当前观测台工作状态 | IDLE |

另外，服务器保存了 3,680 个 COMPLETED 执行周期。执行周期与调查缺口是不同记录类型，不能将周期数量当成独立缺口数量。

## 验证与限制

- 完整 Observatory 测试及新增历史/只读/远程传输/租约测试：18 passed，1 个现有 Starlette deprecation warning。
- 前端历史选择、归档主题、跨 Orbit 汇总、去重和运行状态检查：4 passed。
- 本次 Python 文件 Ruff、JavaScript 语法及相关 diff 检查通过。
- 已运行的观测台 API 返回真实 18 个缺口；执行实际前端选择函数得到 6 已完成、12 未完成、0 正在运行。
- 五个原始详情所有者的 HTTP 读取成功；全局 Fleet 与单 Agent 视图均为 IDLE；实际返回的 app.js 与当前源码一致。
- 本次会话没有可用的浏览器控制工具，未执行真实浏览器视觉检查；已验证运行接口、实际数据和前端渲染逻辑。

私有验证日志和服务加载回执位于 `.uuma-local/observatory-wisdom-history-20261023/`，不包含凭据值。用户刷新原页面即可加载新版脚本。
