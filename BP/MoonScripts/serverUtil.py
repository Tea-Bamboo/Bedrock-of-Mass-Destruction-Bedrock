# -*- coding: utf-8 -*-
"""服务端通用工具."""
from .QuModLibs.Server import *
from .Script_Common.EventLogic import GameTicker


def _ServerUtilScriptTick(_=None):
    _gameTicker.OnScriptTick()


_gameTicker = GameTicker(lambda: ListenForEvent(TickEvent, None, _ServerUtilScriptTick),
                         lambda: UnListenForEvent(TickEvent, None, _ServerUtilScriptTick))
# 服务端游戏刻回调 (20 次/秒), 用法见 GameTicker.Add / Remove
AddGameTick = _gameTicker.Add
RemoveGameTick = _gameTicker.Remove
