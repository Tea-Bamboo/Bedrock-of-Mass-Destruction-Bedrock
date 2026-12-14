# -*- coding: utf-8 -*-
"""配置数据层客户端: 缓存服务端下发的只读副本."""
from ..QuModLibs.Client import *
from ..Config import Settings as Config

# 未收到下发前为默认值
_values = dict((item["key"], item["default"]) for item in Config.ITEMS)


@AllowCall
def OnSettingsSync(values):
    """服务端下发全量配置."""
    _values.update(values)


@AllowCall
def OnSettingChanged(key, value):
    """服务端广播单项变更."""
    _values[key] = value


def Get(key):
    """读取配置值, 列表项返回副本.

    :param str key: 配置键 (见 Config/Settings.py)
    """
    value = _values[key]
    return list(value) if isinstance(value, list) else value
