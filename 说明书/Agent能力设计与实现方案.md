# Shop 智能电商 Agent 设计与实现方案

## 1. 方案背景与设计目标

随着大模型与智能代理（Agentic AI）在电商场景的落地，传统电商系统需要具备自然语言交互、意图识别、自动化工具调用（Function Calling / Tool Calling）的能力。

在当前 Shop 项目中，为了响应用户“增加 agent 能力”的要求，并在不依赖外部大模型商业 API Key（如 OpenAI、Anthropic 凭证未配置）的前提下，实现 100% 可在本地环境闭环运行、同时向前兼容外部大语言模型驱动的标准 Agent 架构，专门在 `shop/apps/agent` 独立设计并实现了 Shop 电商智能助手模块。

### 核心设计原则
1. **标准化契约**：工具定义严格遵循 OpenAI Function Calling JSON Schema 规范，任何接入外部大模型（GPT-4o、Claude、DeepSeek、Qwen 或本地 Ollama）的系统均可零成本对接。
2. **本地自闭环（Fallback Dispatcher）**：内置基于规则语义分发的调度引擎。即便没有任何外部 API Key，用户在前端或终端输入“帮我找一下苹果电脑”、“推荐热门商品”、“查订单号 202609010001”均能精确匹配意图并自动执行对应工具，返回结构化结果和自然语言回复。
3. **数据隔离与安全性**：订单等私有资产严格执行用户上下文鉴权（未登录用户无法穿透越权查询其他用户订单）；商品与推荐工具对全网游客开放（`AllowAny`）。
4. **对象存储现代化**：Agent 工具返回的商品图片均通过存储系统统一生成（在开启 MinIO 时直接返回 MinIO S3 预签名安全 URL，告别传统 FastDFS 裸露端口）。

---

## 2. 整体架构与模块结构

Agent 模块位于 Django 内部应用目录：`shop/apps/agent`。

```
shop/apps/agent/
├── __init__.py          # 模块声明
├── apps.py              # Django AppConfig (name='agent', verbose_name='商城智能助手')
├── tools.py             # 4 个电商标准函数调用工具实现与 OpenAI Schema 导出
├── services.py          # AgentService（意图解析、工具分发、Markdown 自然语言组装）
├── views.py             # REST API 视图层（AgentChatView, AgentToolsView）
├── urls.py              # 路由层 (/agent/chat/, /agent/tools/)
└── tests.py             # 自动化测试用例（覆盖 Schema、工具执行、API 接口）
```

### 系统数据流转图

```
客户端 / 用户 / 前端
       │
       ▼  HTTP POST /agent/chat/ {"query": "帮我查一下Apple电脑"}
┌────────────────────────────────────────────────────────┐
│ AgentChatView (AllowAny 鉴权，提取 user 上下文)          │
└───────────────────────┬────────────────────────────────┘
                        │
                        ▼
┌────────────────────────────────────────────────────────┐
│ AgentService.chat()                                    │
│   ├─ 1. 判断是否有外部 LLM 客户端驱动                   │
│   └─ 2. 触发 dispatch_local_intent() 本地意图解析器     │
│          ├─ 关键词/正则意图识别 (搜索/详情/订单/榜单)  │
│          └─ 提取参数 (keyword, max_price, order_id)    │
└───────────────────────┬────────────────────────────────┘
                        │
                        ▼ 动态调用
┌────────────────────────────────────────────────────────┐
│ TOOL_FUNCTION_MAP[tool_name](**args)                   │
│   ├─ search_goods: Goods SKU / SPU ORM 过滤与排序      │
│   ├─ get_sku_detail: SKU 单品规格与主图/详情图获取     │
│   ├─ query_order_status: OrderInfo + OrderGoods ORM   │
│   └─ get_hot_goods: 销量热销榜单统计                   │
└───────────────────────┬────────────────────────────────┘
                        │
                        ▼
┌────────────────────────────────────────────────────────┐
│ 响应组装：                                             │
│   ├─ MinIO 动态图片签名生成 (image_url)                │
│   ├─ 友好自然语言回复排版 (reply)                      │
│   └─ 标准工具调用元数据返回 (tool_call, tool_result)   │
└────────────────────────────────────────────────────────┘
```

---

## 3. 标准工具集定义 (Tools Specification)

在 `shop/apps/agent/tools.py` 中实现了 4 大标准工具，并导出 `TOOL_DEFINITIONS`：

### 3.1 商品搜索工具 (`search_goods`)
- **功能**：根据关键词、三级分类 ID、价格下限和上限分页检索在售商品。
- **Schema 定义**：
  ```json
  {
    "type": "function",
    "function": {
      "name": "search_goods",
      "description": "在商城搜索商品，支持按商品名或标题关键词、分类、价格范围过滤",
      "parameters": {
        "type": "object",
        "properties": {
          "keyword": {"type": "string", "description": "搜索关键词"},
          "category_id": {"type": "integer", "description": "商品分类ID（可选）"},
          "min_price": {"type": "number", "description": "最低价格（可选）"},
          "max_price": {"type": "number", "description": "最高价格（可选）"},
          "page": {"type": "integer", "description": "页码，默认1"},
          "page_size": {"type": "integer", "description": "每页条数，默认10"}
        }
      }
    }
  }
  ```

### 3.2 单品规格详情工具 (`get_sku_detail`)
- **功能**：通过 SKU ID 查询单品的价格、库存、销量、富文本详情以及对应规格值（如：颜色、内存容量）。
- **参数**：`sku_id` (必填)。

### 3.3 订单状态查询工具 (`query_order_status`)
- **功能**：查询订单状态（待支付、待发货、待收货、已完成）、支付方式、总运费与实付金额、订单内 SKU 商品明细。
- **安全约束**：如果传入 `user` 上下文，强制过滤 `OrderInfo.objects.filter(user=user)`，防范越权水平渗透。

### 3.4 热销爆款推荐工具 (`get_hot_goods`)
- **功能**：基于商城实时销量 (`sales`) 降序排行，支持指定三级分类或全站排行。
- **参数**：`category_id` (可选), `limit` (默认 5)。

---

## 4. REST API 接口文档

### 4.1 获取 Agent 工具声明
- **请求方式**：`GET /agent/tools/`
- **鉴权要求**：无需登录（`AllowAny`）
- **响应示例**：
  ```json
  {
    "code": 0,
    "message": "success",
    "data": {
      "tools": [ /* 4 个符合 OpenAI 标准的 tool definitions */ ],
      "count": 4
    }
  }
  ```

### 4.2 Agent 智能对话
- **请求方式**：`POST /agent/chat/`
- **鉴权要求**：游客或已登录用户（`AllowAny`，已登录时自动绑定用户上下文）
- **请求体**：
  ```json
  {
    "query": "帮我找一下Apple电脑",
    "history": []
  }
  ```
- **响应示例**：
  ```json
  {
    "code": 0,
    "message": "success",
    "data": {
      "reply": "为您找到以下相关商品：\n• Apple MacBook Pro 13.3英寸笔记本 银色 —— ¥11388.00\n• Apple iPhone 8 Plus (A1864) 256GB 深空灰色 —— ¥7988.00",
      "intent": "search_goods",
      "tool_call": {
        "name": "search_goods",
        "args": {
          "keyword": "Apple电脑",
          "max_price": null
        }
      },
      "tool_result": {
        "total": 1,
        "page": 1,
        "page_size": 5,
        "items": [
          {
            "sku_id": 1,
            "name": "Apple MacBook Pro 13.3英寸笔记本 银色",
            "price": 11388.00,
            "stock": 10,
            "image_url": "http://192.168.20.2:9000/shop-media/media/legacy/..."
          }
        ]
      }
    }
  }
  ```

---

## 5. 测试与上线验证情况

1. **自动化单元测试**：
   - 编写于 `shop/apps/agent/tests.py`，配置读写分离 `databases = {'default', 'slave'}`。
   - 覆盖率验证：
     - `test_tool_definitions_structure` (Schema 规范验证) -> PASS
     - `test_search_goods_tool` (商品检索工具验证) -> PASS
     - `test_get_hot_goods_tool` (热销工具验证) -> PASS
     - `test_agent_service_greeting` (欢迎意图与兜底回复验证) -> PASS
     - `test_agent_service_search_dispatch` (自然语言意图调度验证) -> PASS
     - `test_agent_api_tools` (GET /agent/tools/ HTTP 200 验证) -> PASS
     - `test_agent_api_chat` (POST /agent/chat/ HTTP 200 验证) -> PASS
   - **运行结果**：7/7 全部通过，测试耗时 0.028s。

2. **9081 端口运行态联调验证**：
   - 访问 `http://127.0.0.1:9081/agent/tools/` 成功获取 4 个工具元数据定义。
   - 发送 `POST http://127.0.0.1:9081/agent/chat/` 查询“帮我找一下Apple电脑”，正确命中商品库并动态返回携带 MinIO S3 预签名的图片 URL。
   - 发送 `POST http://127.0.0.1:9081/agent/chat/` 查询“推荐几个热门商品”，正确命中热销排行工具。

---

## 6. 多 Agent 智能协同开发体系与子代理分工规范

为了规范后续 Shop 项目的工程演进、功能重构与持续集成，建立标准的**多智能代理协作流水线（Multi-Agent Engineering Pipeline）**。
在后续项目开发迭代中，主代理 `/root` 遵循并执行如下子代理分工与协同调度准则：

### 6.1 核心子代理角色与模型分工矩阵

| 代理角色 (Agent Type) | 基础模型与配置 | 核心职责与工程分工 | 触发场景与执行要求 |
| :--- | :--- | :--- | :--- |
| **Sol 规划指挥官** (`agent_type="sol"`) | `gpt-5.6-sol` (Reasoning: High) | **架构规划、复杂方案设计与生产部署指挥**<br>负责全局系统架构演进、跨大版本迁移路线设计、数据库分库分表与缓存一致性方案、复杂业务流程编排。 | 遇重大需求、底层依赖改造、数据表结构复杂变更或需要撰写详细设计方案时首要调用；输出详细的架构方案与改动影响评估文档。 |
| **Gemini 开发主力** (`agent_type="gemini"`) | `gemini-3.8-flash-high` (Reasoning: High) | **代码落地、功能重构、定向测试与命令安全执行**<br>负责将 Sol 规划方案转化为高质量 Python/Django 运行时代码；编写业务逻辑、Serializer、ViewSet、Model、迁移脚本与单元测试。 | 方案通过后承接具体的代码编写与修改任务；遵循单一修改源原则（Windows 优先），代码严格补充 Type Hints、Docstring 与规范中文注释，并在远端环境执行定向测试。 |
| **Grok 审查官** (`agent_type="grok"`) | `grok-4.6` (Reasoning: High) | **全流程对照方案审核与对抗式安全审查**<br>负责在代码提交或生产部署前执行严苛审查；对照 Sol 方案与历史契约核验接口是否破坏，执行对抗式安全漏洞扫描。 | 代码编写与测试通过后、Git Commit 提交前触发；重点审查：前端接口兼容性（出入参格式）、水平越权、SQL 注入、敏感凭据泄露、并发竞态与事务隔离。 |

### 6.2 闭环研发协作流水线 (Multi-Agent Workflow Loop)

```
                       [用户提出复杂需求 / 升级目标]
                                     │
                                     ▼
                   ┌───────────────────────────────────┐
                   │  1. 架构方案阶段 (Sol 规划指挥官)    │
                   │  - 业务逻辑拆解与技术可行性论证     │
                   │  - 编写《设计与实施方案.md》         │
                   │  - 输出接口契约保护白名单           │
                   └─────────────────┬─────────────────┘
                                     │ 方案确认
                                     ▼
                   ┌───────────────────────────────────┐
                   │  2. 编码实现阶段 (Gemini 执行主力)   │
                   │  - Windows 源码编辑与重构          │
                   │  - 编写单元测试与定向验证脚本       │
                   │  - 同步 192.168.20.2 服务器测试    │
                   └─────────────────┬─────────────────┘
                                     │ 编码完成
                                     ▼
                   ┌───────────────────────────────────┐
                   │  3. 对抗审查阶段 (Grok 审查官)      │
                   │  - 对照 Sol 方案核验接口破坏性风险   │
                   │  - 对抗式代码安全审查与漏洞扫描     │
                   │  - 事务/并发/幂等性边界把关         │
                   └─────────┬─────────────────────────┘
                             │
              ┌──────────────┴──────────────┐
              │ [审查发现隐患 / 接口破坏]     │ [审查全票通过]
              ▼                             ▼
       [回退给 Gemini 修复]       ┌───────────────────────────────────┐
                                 │  4. 交付与归档阶段 (主代理 /root)  │
                                 │  - 执行单功能单 Commit 提交       │
                                 │  - Windows 与服务器双端版本对齐   │
                                 │  - 生产服务平滑割接与监控汇报     │
                                 └───────────────────────────────────┘
```

### 6.3 接口契约保护铁律

在 Gemini 编码与 Grok 审查中，必须严格恪守以下接口兼容性铁律：
1. **老接口路径绝对不改**：已有路由（如 `/shop_admin/authorizations/`、`/goods/...`）严禁随意变更。
2. **请求与响应结构 100% 保持**：旧前端依赖的 JSON 字段名称、嵌套层级与数据类型严禁随意增删改。
3. **认证协议双向容差**：鉴权接口同时兼容新旧请求头（如 `JWT <token>` 与 `Bearer <token>`）。
4. **数据库与第三方解耦**：非必要不得破坏既有表结构约束；未获得用户授权时，第三方非本地服务保持隔离。

### 6.4 智能容灾与网关降级策略

在通过 `collaboration__spawn_agent` 调度子代理时，若遇外部网关渠道临时故障（如模型未配置或服务 503）：
1. **Sol 临时不可用时**：由主代理 `/root` 启动全局深度分析，严格按照 Sol 的架构规范制定详细方案并记录在说明书，确保规划质量不降级；
2. **Grok 临时不可用时**：由主代理代执行对抗式安全审查清单（OWASP Top 10 + 前端契约核验 + 事务锁分析），并于网关恢复后安排补充复审；
3. **Gemini 始终作为代码主力**：已实测连通顺畅，承担全部具体代码重构与执行验证。

