# -*- coding: utf-8 -*-
"""配置数据层服务端: 世界级存储, 读取, 带权限的修改, 同步给客户端."""
from ..QuModLibs.Server import *
from ..Config import Settings as Config
from . import SettingsLogic

_DATA_KEY = "moon_settings"
_CLIENT_SYNC = "Script_Settings.SettingsClient.OnSettingsSync"
_CLIENT_CHANGED = "Script_Settings.SettingsClient.OnSettingChanged"
_CLIENT_STATE = "Script_Settings.SettingsScreenClient.OnSettingsState"
_CLIENT_SAVED = "Script_Settings.SettingsScreenClient.OnSettingsSaved"

_extraDataComp = compFactory.CreateExtraData(levelId)


def _Load():
    """读档并与默认值合并: 缺的键补默认, 多余的键丢掉, 校验不过的值回退默认."""
    saved = _extraDataComp.GetExtraData(_DATA_KEY)
    if not isinstance(saved, dict):
        saved = {}
    values = {}
    for item in Config.ITEMS:
        key = item["key"]
        value = SettingsLogic.Normalize(key, saved.get(key))
        if value is None:
            # 经规范化取默认值, 列表项得到新 list, 不与 Config 共享
            value = SettingsLogic.Normalize(key, item["default"])
        values[key] = value
    if values != saved:
        _extraDataComp.SetExtraData(_DATA_KEY, values)
    return values


_values = _Load()


def _CanEdit(playerId):
    """房主或拥有操作员权限的玩家可改."""
    if playerId and playerId == serverApi.GetHostPlayerId():
        return True
    abilities = compFactory.CreatePlayer(playerId).GetPlayerAbilities() if playerId else None
    return isinstance(abilities, dict) and bool(abilities.get("op", False))


def Get(key):
    """读取配置值, 列表项返回副本.

    :param str key: 配置键 (见 Config/Settings.py)
    """
    value = _values[key]
    return list(value) if isinstance(value, list) else value


def Set(key, value, playerId):
    """修改配置值: 先判权限, 再校验; 成功则落盘并广播给所有客户端.

    :param str key: 配置键
    :param value: 新值
    :param str playerId: 发起修改的玩家
    :return: 是否修改成功; 失败时不改任何东西
    """
    value = SettingsLogic.Normalize(key, value) if _CanEdit(playerId) else None
    success = False
    if value is not None:
        newValues = dict(_values)
        newValues[key] = value
        success = bool(_extraDataComp.SetExtraData(_DATA_KEY, newValues))
    if success:
        _values[key] = value
        Call("*", _CLIENT_CHANGED, key, value)
    return success


@Listen(Events.ClientLoadAddonsFinishServerEvent)
def ClientLoadAddonsFinishServerEvent(args):
    """玩家客户端加载完成时下发全量配置."""
    Call(args["playerId"], _CLIENT_SYNC, _values)


@AllowCall
@InjectRPCPlayerId
def SettingsOpen(playerId):
    """设置页打开: 回复全量配置与该玩家能否修改 (playerId 由引擎注入, 不信任客户端参数)."""
    Call(playerId, _CLIENT_STATE, _values, _CanEdit(playerId))


@AllowCall
@InjectRPCPlayerId
def SettingsSave(playerId, changes):
    """设置页保存: 逐项经 Set 提交 (权限与校验都在 Set 里), 回复全量配置, 失败的键与该玩家能否修改.

    :param dict changes: 配置键 -> 新值
    """
    changes = changes if isinstance(changes, dict) else {}
    failed = [key for key in sorted(changes) if not Set(key, changes[key], playerId)]
    Call(playerId, _CLIENT_SAVED, _values, failed, _CanEdit(playerId))
