# -*- coding: utf-8 -*-
"""升腾台座服务端 (原作 LevitationBlockEntity.tickFlight, 由 ServerPlayerEntityMixin 每 tick 调用):
玩家脚底在任一台座的生效柱内时给予飞行能力, 离开时收回 (创造 / 旁观不收回). 集合不持久化 (原作缺陷保留)."""
from ..QuModLibs.Server import *
from ..Config import Blocks as Config
from ..Script_Common import WorldServer
from ..Script_Settings import SettingsServer
from .. import serverUtil
from . import LevitationLogic

_KEEP_FLIGHT = (enum.GameType.Creative, enum.GameType.Spectator)

# 原作静态集合 flight: 进入过生效柱, 尚未离开的玩家
_flight = set()


def _InAnyColumn(blocks, pos, dim, radius):
    bottomY = Config.MIN_BUILD_HEIGHT.get(dim, 0)
    height = Config.LEVITATION_MAX_Y.get(dim, Config.LEVITATION_DEFAULT_MAX_Y)
    return any(LevitationLogic.InChunkWindow(b, pos, Config.LEVITATION_CHUNK_RANGE)
               and LevitationLogic.Contains(LevitationLogic.AffectingBox(b, radius, bottomY, height), pos)
               for b in blocks)


def _FlightGameTick():
    radius = SettingsServer.Get(Config.LEVITATION_RADIUS_KEY)
    blocksByDim = {}
    for playerId in serverApi.GetPlayerList():
        pos = compFactory.CreatePos(playerId).GetFootPos()
        if pos is None:
            continue
        dim = compFactory.CreateDimension(playerId).GetEntityDimensionId()
        if dim not in blocksByDim:
            blocksByDim[dim] = WorldServer.CachedBlocks(dim, Config.LEVITATION)
        if not _InAnyColumn(blocksByDim[dim], pos, dim, radius):
            if playerId in _flight:
                if GameComp.GetPlayerGameType(playerId) not in _KEEP_FLIGHT:
                    compFactory.CreateFly(playerId).ChangePlayerFlyState(False)
                _flight.discard(playerId)
        elif playerId not in _flight:
            _flight.add(playerId)
            flyComp = compFactory.CreateFly(playerId)
            if not flyComp.IsPlayerCanFly():
                flyComp.ChangePlayerFlyState(True, False)
    if not _flight and not WorldServer.HasCachedBlocks(Config.LEVITATION):
        serverUtil.RemoveGameTick(_FlightGameTick)


@Listen(Events.ServerBlockEntityTickEvent)
def ServerBlockEntityTickEvent(args):
    if args["blockName"] == Config.LEVITATION:
        WorldServer.CacheBlock((args["posX"], args["posY"], args["posZ"]), args["dimension"], Config.LEVITATION)
        serverUtil.AddGameTick(_FlightGameTick)


@Listen(Events.DelServerPlayerEvent)
def DelServerPlayerEvent(args):
    """原作集合存的是玩家对象, 重新进入的玩家是新对象; ChangePlayerFlyState 给的能力不随存档保存 (实测)."""
    _flight.discard(args["id"])
