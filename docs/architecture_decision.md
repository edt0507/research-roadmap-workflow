# 架构决策：多 Agent vs Skill

## 结论

采用混合方案：**Skill 作为统一入口，内部使用多 Agent 编排**。

## 为什么不是只做 Skill

- 只做单体 Skill 的话，后续“模型可替换、流程可插拔、风格扩展”会变得笨重。
- 你的需求天然分阶段（解析、总结、确认、逻辑建模、生图），适合解耦为多个 Agent。

## 为什么不是只做多 Agent

- 只做多 Agent 不利于你在 Codex/其他 Agent 平台复用和分发。
- Skill 入口可以沉淀成标准调用方式，方便团队使用与迁移。

## 推荐分层

1. Skill 层（入口）：
   - 暴露统一调用协议（输入文档/PPT、风格、模型选择、素材库路径）。
2. Orchestrator 层（编排）：
   - 负责状态流转、审批关卡、失败重试、输出落盘。
3. Agent 层（能力）：
   - 内容分析 Agent
   - 可行性确认 Agent（human-in-the-loop）
   - 逻辑结构 Agent
   - 风格提示词 Agent
   - 生图 Agent
4. Adapter 层（可替换依赖）：
   - 文档/PPT解析器
   - LLM提供商适配器
   - 生图服务适配器
   - 素材库检索器

## 当前MVP覆盖

- 已实现本地CLI工作流骨架
- 已实现 mock/openai 双后端切换
- 已实现科研风格 / PPT展示风格双提示词输出
- 已预留素材库引用接口（`--reference-dir`）
- 已实现 GitHub skill 检索结果落地（`agent_skill_assignments.json`）

## 外部 Skill 合规策略

- `allow_local_copy`：可直接纳入本地实现（例如 Apache-2.0 的 `openai/skills`）
- `link_only_review`：仅保留链接做人工参考，不拷贝内容进入本仓库（例如 `anthropics/skills` 的受限许可）

## 下一阶段建议

1. 增加“每个阶段使用不同模型”的路由配置（YAML/JSON）。
2. 增加“用户审批后可编辑摘要/大纲”的二次确认回路。
3. 引入参考图检索与自动打标签（科研风、展示风）。
4. 增加前端界面（Web）替代CLI确认步骤。
