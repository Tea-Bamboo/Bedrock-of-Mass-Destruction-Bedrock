# -*- coding: utf-8 -*-
"""配置项校验 (双端共用, 不依赖引擎)."""
import math

from ..Config import Settings as Config

_ITEMS = dict((item["key"], item) for item in Config.ITEMS)


def Normalize(key, value):
    """校验并规范化一个配置值.

    :param str key: 配置键 (见 Config/Settings.py)
    :param value: 待校验的值
    :return: 规范化后的值 (float 项统一为 float, 列表项为去重保序的新 list); 未知键或不合法时为 None
    """
    item = _ITEMS.get(key)
    result = None
    if item is None:
        pass
    elif item["type"] == "bool":
        result = value if isinstance(value, bool) else None
    elif item["type"] == "list":
        result = _NormalizeList(value)
    else:
        result = _NormalizeNumber(item, value)
    return result


def _NormalizeNumber(item, value):
    allowedTypes = (int, long, float) if item["type"] == "float" else (int, long)
    if isinstance(value, bool) or not isinstance(value, allowedTypes):
        return None
    if item["type"] == "float":
        value = float(value)
        if math.isnan(value) or math.isinf(value):
            return None
    low = item["min"]
    high = item["max"]
    tooLow = low is not None and (value < low or (value == low and item.get("minExclusive", False)))
    tooHigh = high is not None and value > high
    return None if tooLow or tooHigh else value


def _NormalizeList(value):
    if not isinstance(value, (list, tuple)) or not all(isinstance(element, basestring) and element for element in value):
        return None
    result = []
    for element in value:
        if element not in result:
            result.append(element)
    return result
