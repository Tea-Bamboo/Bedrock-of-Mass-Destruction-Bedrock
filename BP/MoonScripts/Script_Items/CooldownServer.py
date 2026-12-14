# -*- coding: utf-8 -*-
"""道具的服务端物品冷却 (原版 ItemCooldownManager): 按玩家计时, 不存档, 创造模式同样冷却.
物品栏里的冷却显示由物品 JSON 的 netease:cooldown 负责."""
from ..Script_Common import WorldServer
from ..Script_Common.EventLogic import TimedEvent


class PlayerCooldown(object):
    def __init__(self, ticks):
        """
        :param int ticks: 冷却时长 (tick)
        """
        self._ticks = ticks
        self._players = set()

    def IsCooling(self, playerId):
        return playerId in self._players

    def Start(self, playerId):
        """在物品使用事件里调用: 第 ticks 个游戏刻后可再次使用."""
        self._players.add(playerId)
        # 引擎事件里加入的世界事件晚 1 tick 开始计时, TimedEvent(d) 在第 d + 1 tick 执行
        WorldServer.AddWorldEvent(TimedEvent(lambda: self._players.discard(playerId), self._ticks - 1))
