# -*- coding: utf-8 -*-
"""客户端通用工具."""
from .QuModLibs.Client import *
from .Script_Common import MathLogic
from .Script_Common.EventLogic import GameTicker

_blockInfo = compFactory.CreateBlockInfo(levelId)


def _ClientUtilScriptTick(_=None):
    _gameTicker.OnScriptTick()


_gameTicker = GameTicker(lambda: ListenForEvent(TickEvent, None, _ClientUtilScriptTick),
                         lambda: UnListenForEvent(TickEvent, None, _ClientUtilScriptTick))
# 客户端游戏刻回调 (20 次/秒), 用法见 GameTicker.Add / Remove
AddGameTick = _gameTicker.Add
RemoveGameTick = _gameTicker.Remove


def _BlockBox(pos):
    collision = _blockInfo.GetBlockCollision(pos)
    if not collision:
        return None
    low, high = collision["min"], collision["max"]
    # 无碰撞的方块返回全 0 的盒
    return tuple(low) + tuple(high) if low != high else None


def Raycast(start, end):
    """客户端 world.raycast(COLLIDER, FluidHandling.NONE) 的命中点, 每格按一个碰撞外接盒 (同 WorldServer.Raycast).

    :param tuple start: 起点
    :param tuple end: 终点
    :return: 命中点; 没碰到方块为 None
    """
    return MathLogic.RaycastBoxes(start, end, _BlockBox)
