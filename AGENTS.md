# Shop Agent Instructions

## 工作环境与同步规则

- **Windows 工作区**：代码与文档的本地编辑来源：`E:/source/python/python_Web_Development/demo/shop`。
- **Linux 生产/测试环境**：运行与最终验证环境为 SSH 服务器 `192.168.20.2`（账号 root，密码 123456）的 `/home/source/Django/shop`。
- **编辑与同步规范**：代码与说明书统一在 Windows 端编辑，通过 PyCharm 自动同步或 SFTP 脚本推送到服务器。若在服务器端直接排查编辑，必须立即回传同步至 Windows，防止代码被覆盖。
- **删除操作规范**：删除文件必须分别确认 Windows 与服务器双端绝对路径，清理所有配置/import/引用后独立执行删除，并提交 Git 记录。
- **Git 版本规范**：遵循“单功能单 Commit”原则，每次业务/架构修改均需在 Windows 与服务器双端执行 `git add` 与 `git commit`，保持两端版本完全一致。

## 多 Agent 智能协同开发规范 (Sol / Gemini / Grok)

后续项目迭代与工程落地，遵循明确的子代理模型分工矩阵：
1. **架构规划与复杂方案设计 -> Sol 指挥官 (`agent_type="sol"`, 模型 `gpt-5.6-sol`)**：
   - 负责复杂业务逻辑剖析、架构演进方案撰写、依赖迁移评估与接口防破坏白名单设计；
   - 产出详细方案并记录于 `说明书/` 目录下。
2. **代码实现与工程落地 -> Gemini 开发主力 (`agent_type="gemini"`, 模型 `gemini-3.8-flash-high`)**：
   - 负责将设计方案转化为实际 Python/Django 代码，编写 Model、ViewSet、Serializer、异步任务与单元测试；
   - 遵循规范：单一写入者，代码严格添加 Type Hints、Docstrings 和规范中文注释，并在 192.168.20.2 服务器执行定向测试。
3. **最终审查与对抗式安全审计 -> Grok 审查官 (`agent_type="grok"`, 模型 `grok-4.6`)**：
   - 负责在代码提交与生产部署前进行严苛对抗审查；
   - 重点审查：前端接口出入参契约 100% 兼容、水平越权、SQL 注入、敏感凭据泄露、并发锁与数据一致性。
4. **智能容灾与降级**：
   - 若上游 API 网关特定渠道（如 Sol / Grok）暂时离线，由具备深度逻辑推理能力的父级主代理 `/root` 严格按照对应角色的审查规范代为把关，待网关恢复后复审。

## 业务接口契约保护铁律

- 严禁擅自改动现有业务路由、请求方式与入参/出参字段结构。
- JWT 鉴权统一使用 `shop.utils.jwt_auth`，返回 `{token, id, username}`，同时兼容 `JWT` 与 `Bearer` 请求头。
- 对象存储统一默认使用 MinIO（公开读直链），严禁倒退依赖 FastDFS。
- 全文检索严格锁定 `elasticsearch==7.17.13`，保持与 Haystack 引擎后端 100% 兼容。
