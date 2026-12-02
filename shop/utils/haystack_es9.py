# -*- coding: utf-8 -*-
"""
适配 Elasticsearch 9.x（elasticsearch>=9,<10）的 django-haystack 自定义搜索引擎后端。

设计目标：
1. 兼容 django-haystack 3.4.0 的 SearchIndex / SearchView / SearchQuerySet / rebuild_index 接口；
2. 原生支持 ES 9.5.7 HTTPS + CA 证书校验 + Basic Auth；
3. 自动为 text 字段启用 analysis-ik 分词器（ik_max_word / ik_smart），不可用时优雅回退 standard；
4. 仅操作本连接配置的独立 INDEX_NAME（默认 shop），严禁触碰集群中其他项目索引。
"""

from __future__ import annotations

import logging
from typing import Any, Iterable

from django.apps import apps
from elasticsearch import ApiError, Elasticsearch, helpers
from haystack import connections
from haystack.backends import BaseEngine, BaseSearchBackend, BaseSearchQuery
from haystack.constants import DJANGO_CT, DJANGO_ID, ID
from haystack.models import SearchResult
from haystack.utils import get_identifier

logger = logging.getLogger(__name__)


class Elasticsearch9SearchBackend(BaseSearchBackend):
    """基于官方 elasticsearch 9.x 客户端的 Haystack 后端实现。"""

    def __init__(self, connection_alias: str, **connection_options: Any) -> None:
        super().__init__(connection_alias, **connection_options)
        url = connection_options.get("URL", "https://127.0.0.1:9200")
        self.index_name: str = connection_options.get("INDEX_NAME", "shop")
        timeout = connection_options.get("TIMEOUT", 10)
        kwargs: dict[str, Any] = dict(connection_options.get("KWARGS") or {})
        kwargs.setdefault("request_timeout", timeout)
        self.conn = Elasticsearch(hosts=[url], **kwargs)
        self.setup_complete = False

    def _build_index_body(self, use_ik: bool) -> dict[str, Any]:
        text_mapping: dict[str, Any] = {"type": "text"}
        if use_ik:
            text_mapping["analyzer"] = "ik_max_word"
            text_mapping["search_analyzer"] = "ik_smart"
        return {
            "settings": {
                "number_of_shards": 1,
                "number_of_replicas": 0,
            },
            "mappings": {
                "properties": {
                    ID: {"type": "keyword"},
                    DJANGO_CT: {"type": "keyword"},
                    DJANGO_ID: {"type": "keyword"},
                    "text": text_mapping,
                }
            },
        }

    def setup(self) -> None:
        """幂等创建 shop 专用索引，优先使用 IK 中文分词。"""
        if self.conn.indices.exists(index=self.index_name):
            self.setup_complete = True
            return
        try:
            body = self._build_index_body(use_ik=True)
            self.conn.indices.create(
                index=self.index_name,
                settings=body["settings"],
                mappings=body["mappings"],
            )
        except ApiError as exc:
            # 仅在未安装 IK 分词插件时回退 standard 分词，避免吞掉权限/网络异常
            if "ik_max_word" in str(exc) or "analyzer" in str(exc):
                logger.warning("IK analyzer unavailable, falling back to standard: %s", exc)
                body = self._build_index_body(use_ik=False)
                self.conn.indices.create(
                    index=self.index_name,
                    settings=body["settings"],
                    mappings=body["mappings"],
                )
            else:
                raise
        self.setup_complete = True

    def update(self, index: Any, iterable: Iterable[Any], commit: bool = True) -> None:
        if not self.setup_complete:
            self.setup()
        actions = []
        for obj in iterable:
            try:
                doc = index.full_prepare(obj)
                doc[DJANGO_CT] = f"{obj._meta.app_label}.{obj._meta.model_name}"
                doc[DJANGO_ID] = str(obj.pk)
                doc[ID] = get_identifier(obj)
                actions.append(
                    {
                        "_op_type": "index",
                        "_index": self.index_name,
                        "_id": doc[ID],
                        "_source": doc,
                    }
                )
            except Exception as exc:
                if not self.silently_fail:
                    raise
                logger.error("Failed preparing document for %r: %s", obj, exc)
        if actions:
            helpers.bulk(
                self.conn,
                actions,
                refresh="wait_for" if commit else False,
            )

    def remove(self, obj_or_string: Any, commit: bool = True) -> None:
        doc_id = get_identifier(obj_or_string)
        try:
            self.conn.delete(
                index=self.index_name,
                id=doc_id,
                refresh="wait_for" if commit else False,
            )
        except ApiError as exc:
            if exc.status_code != 404:
                if not self.silently_fail:
                    raise
                logger.error("Failed deleting document %s: %s", doc_id, exc)

    def clear(self, models: list[Any] | None = None, commit: bool = True) -> None:
        if not self.conn.indices.exists(index=self.index_name):
            self.setup_complete = False
            return
        if not models:
            self.conn.indices.delete(index=self.index_name)
            self.setup_complete = False
            self.setup()
            return
        cts = [f"{m._meta.app_label}.{m._meta.model_name}" for m in models]
        self.conn.delete_by_query(
            index=self.index_name,
            query={"terms": {DJANGO_CT: cts}},
            refresh=commit,
        )

    def search(self, query_string: str, **kwargs: Any) -> dict[str, Any]:
        if not query_string:
            return {"results": [], "hits": 0}
        if not self.setup_complete:
            try:
                self.setup()
            except Exception:
                if not self.silently_fail:
                    raise
                return {"results": [], "hits": 0}

        start_offset = int(kwargs.get("start_offset") or 0)
        end_offset = kwargs.get("end_offset")
        size = int(end_offset - start_offset) if end_offset is not None else 20
        size = max(1, min(size, 1000))

        models = kwargs.get("models")
        must_clauses: list[dict[str, Any]] = []
        if query_string.strip() in ("*:*", "*"):
            must_clauses.append({"match_all": {}})
        else:
            must_clauses.append(
                {
                    "multi_match": {
                        "query": query_string,
                        "fields": ["text"],
                        "type": "best_fields",
                    }
                }
            )

        filter_clauses: list[dict[str, Any]] = []
        if models:
            cts = [f"{m._meta.app_label}.{m._meta.model_name}" for m in models]
            filter_clauses.append({"terms": {DJANGO_CT: cts}})

        es_query: dict[str, Any] = {"bool": {"must": must_clauses}}
        if filter_clauses:
            es_query["bool"]["filter"] = filter_clauses

        resp = self.conn.search(
            index=self.index_name,
            query=es_query,
            from_=start_offset,
            size=size,
        )
        hits_obj = resp.get("hits", {})
        total_raw = hits_obj.get("total", 0)
        total_hits = total_raw.get("value", 0) if isinstance(total_raw, dict) else int(total_raw)

        results: list[SearchResult] = []
        result_class = kwargs.get("result_class") or SearchResult
        unified_index = connections[self.connection_alias].get_unified_index()
        indexed_models = unified_index.get_indexed_models()

        for hit in hits_obj.get("hits", []):
            src = hit.get("_source") or {}
            ct = src.get(DJANGO_CT, "")
            pk = src.get(DJANGO_ID, "")
            if "." not in ct:
                continue
            app_label, model_name = ct.split(".", 1)
            model = apps.get_model(app_label, model_name)
            if model is None or model not in indexed_models:
                continue
            score = float(hit.get("_score") or 0.0)
            results.append(result_class(app_label, model_name, pk, score, **src))

        return {"results": results, "hits": total_hits}

    def prep_value(self, value: Any) -> Any:
        return value


class Elasticsearch9SearchQuery(BaseSearchQuery):
    """将 Haystack QueryNode 转为简洁查询字符串，交由 ES 9 后端检索。"""

    def build_query_fragment(self, field: str, filter_type: str, value: Any) -> str:
        val = str(value).strip()
        if not val:
            return ""
        return val

    def build_query(self) -> str:
        q = super().build_query()
        return q.strip() if q else "*:*"


class Elasticsearch9SearchEngine(BaseEngine):
    backend = Elasticsearch9SearchBackend
    query = Elasticsearch9SearchQuery
