# Shop 智能导购 Agent 能力设计与实现方案（2026-12 基线）

## 1. 方案背景与设计目标

为 `shop` 商城（`Django 6.1.3 + DRF 3.18.3 + Python 3.13.18`）提供轻量、可扩展的智能导购与订单查询 Agent 接口，底层数据直连 PostgreSQL 18.7、RustFS 媒体路径及 Elasticsearch 9.5.7 中文检索。

### 核心设计原则
- **接口契约稳定**：统一返回 `{code, message, data}`，通过 `drf-spectacular` 纳入 OpenAPI 3.0 Schema 校验；
- **同源媒体兼容**：商品图片 URL 均返回 `/media/...` 同源相对路径（由 Nginx 反代至 RustFS `shop-media` 桶）；
- **只读安全优先**：Agent 工具仅执行受控只读查询，严禁未授权写操作。

## 2. 模块结构（`shop/apps/agent/`）

- `tools.py`：定义 OpenAI Function Calling 规范工具集（`TOOL_DEFINITIONS`）
- `services.py`：`AgentService` 工具路由与对话编排
- `views.py`：`AgentChatView`（`POST /agent/chat/`）、`AgentToolsView`（`GET /agent/tools/`），已补充 `@extend_schema` 文档注解
- `urls.py`：挂载于 `/agent/`

## 3. 标准工具集定义 (`TOOL_DEFINITIONS`)

1. **`search_goods`**：按关键词检索 SKU 商品（名称、副标题、价格、销量、`/media/...` 图片）
2. **`get_sku_detail`**：查询指定 SKU 的规格、库存、所属 SPU 详情
3. **`query_order_status`**：校验登录态后查询当前用户的订单状态与金额
4. **`get_hot_goods`**：按销量排行返回热销商品推荐

## 4. REST API 接口

- **`GET /agent/tools/`**：获取可用工具清单与数量（已实测 `HTTP 200`，`count=4`）
- **`POST /agent/chat/`**：提交 `{query, history}` 进行智能导购对话
- **OpenAPI 文档入口**：`http://192.168.20.5:8049/shop_admin/swagger/`（标签 `Agent`）
