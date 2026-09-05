# -*- coding: utf-8 -*-
import sys
from django.conf import settings


class MasterSlaveDBRouter(object):
    """数据库读写路由"""

    def db_for_read(self, model, **hints):
        """读所使用的服务器"""
        # 测试运行环境下统一读 default，保证测试事务隔离与新建记录一致性
        if 'test' in sys.argv:
            return "default"
        default_name = settings.DATABASES.get('default', {}).get('NAME', '')
        if default_name and default_name.startswith('test_'):
            return "default"
        return "slave"

    def db_for_write(self, model, **hints):
        """写所使用的服务器"""
        return "default"

    def allow_relation(self, obj1, obj2, **hints):
        """是否允许关联操作"""
        db_set = {'default', 'slave'}
        if obj1._state.db in db_set and obj2._state.db in db_set:
            return True
        return None

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        """控制迁移只在 default 主库运行"""
        return db == 'default'
