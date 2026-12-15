# -*- coding: utf-8 -*-
"""配置项校验与设置页草稿 (双端共用, 不依赖引擎)."""
import math
import re

from ..Config import Settings as Config

_ITEMS = dict((item["key"], item) for item in Config.ITEMS)
_ENTITY_ID = re.compile(r"^[a-z0-9_.\-]+:[a-z0-9_.\-/]+$")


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


def ParseInput(key, text):
    """数值输入框的文字转为配置值: int 项只收整数, float 项收整数或小数, 再按 Normalize 校验.

    :return: 规范化后的值; 不合法时为 None
    """
    text = text.strip()
    try:
        value = int(text) if _ITEMS[key]["type"] == "int" else float(text)
    except ValueError:
        return None
    return Normalize(key, value)


def FormatValue(key, value):
    """配置值在输入框里的显示文字 (float 去掉末尾的 .0, 可由 ParseInput 原样读回)."""
    if _ITEMS[key]["type"] == "int":
        return str(value)
    text = repr(float(value))
    return text[:-2] if text.endswith(".0") else text


def RangeHint(key):
    """数值项的范围说明.

    :return: ("between", 下限, 上限) / ("above", 下限) (不含下限) / ("atLeast", 下限); 无下限时为 None
    """
    item = _ITEMS[key]
    if item["min"] is None:
        return None
    low = FormatValue(key, item["min"])
    if item["max"] is not None:
        return "between", low, FormatValue(key, item["max"])
    return ("above", low) if item.get("minExclusive", False) else ("atLeast", low)


def SliderSteps(key):
    """滑条项的间隔数 (步长 1)."""
    return _ITEMS[key]["max"] - _ITEMS[key]["min"]


def SliderValue(key, index):
    """滑条格索引转为配置值."""
    item = _ITEMS[key]
    return max(item["min"], min(item["max"], item["min"] + int(round(index))))


def NormalizeEntityId(text):
    """把输入的实体 id 规范成 "命名空间:名称" (小写, 缺省命名空间为 minecraft).

    :return: 实体 id; 不合法时为 None
    """
    entityId = text.strip().lower()
    if ":" not in entityId:
        entityId = "minecraft:" + entityId
    return entityId if _ENTITY_ID.match(entityId) else None


def _Copy(value):
    return list(value) if isinstance(value, list) else value


def _Same(key, a, b):
    # 实体列表只看成员, 不看顺序
    return set(a) == set(b) if _ITEMS[key]["type"] == "list" else a == b


class SettingsDraft(object):
    """设置页草稿: 服务端已保存的值, 编辑中的值, 脏检查, 实体列表的勾选与新增."""

    def __init__(self, saved):
        self.saved = {}
        self.values = {}
        # 本次打开新增的实体 id (取消勾选后仍保留一行)
        self.addedEntities = []
        self.Rebase(saved)

    def Rebase(self, saved):
        """换成新的已保存值: 没改过的项跟随新值, 改过的项保留编辑.

        :param dict saved: 配置键 -> 已保存的值; 未知键忽略, 缺的键保持原状
        """
        for key, value in saved.items():
            if key in _ITEMS:
                if key not in self.values or _Same(key, self.values[key], self.saved[key]):
                    self.values[key] = _Copy(value)
                self.saved[key] = _Copy(value)

    def Set(self, key, value):
        """改一个值, 先经 Normalize 校验.

        :return: 是否修改成功 (不合法时不改)
        """
        value = Normalize(key, value)
        if value is None:
            return False
        self.values[key] = value
        return True

    def Changes(self):
        """与已保存值不同的项: 配置键 -> 编辑中的值."""
        return dict((key, _Copy(value)) for key, value in self.values.items()
                    if not _Same(key, value, self.saved[key]))

    def IsDirty(self):
        return bool(self.Changes())

    def EntityRows(self):
        """实体勾选框列表的各行: 默认 14 种, 已保存的, 编辑中的, 本次新增的, 依次去重.

        :return: [(实体 id, 是否勾选), ...]
        """
        key = Config.ENTITY_LIST_KEY
        order = []
        for source in (_ITEMS[key]["default"], self.saved[key], self.values[key], self.addedEntities):
            for entityId in source:
                if entityId not in order:
                    order.append(entityId)
        return [(entityId, entityId in self.values[key]) for entityId in order]

    def SetEntity(self, entityId, checked):
        """勾选 / 取消勾选一个实体 (勾选时追加到列表末尾)."""
        current = list(self.values[Config.ENTITY_LIST_KEY])
        if checked and entityId not in current:
            current.append(entityId)
        elif not checked and entityId in current:
            current.remove(entityId)
        self.Set(Config.ENTITY_LIST_KEY, current)

    def AddEntity(self, text):
        """新增一个实体 id 并勾选.

        :return: 规范化后的实体 id; 不合法时为 None
        """
        entityId = NormalizeEntityId(text)
        if entityId is not None:
            if entityId not in self.addedEntities:
                self.addedEntities.append(entityId)
            self.SetEntity(entityId, True)
        return entityId
