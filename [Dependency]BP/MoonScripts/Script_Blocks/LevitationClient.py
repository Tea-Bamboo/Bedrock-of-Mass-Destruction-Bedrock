# -*- coding: utf-8 -*-
"""升腾台座客户端 (LevitationBlockEntity.tick 客户端部分): 生效柱内每个非旁观玩家, 柱四条边上每 tick 各 1 个线条粒子."""
from ..QuModLibs.Client import *
from ..Config import Blocks as Config
from ..Script_Common import FxClient, MathLogic
from ..Script_Settings import SettingsClient
from . import LevitationLogic

_SPECTATOR = enum.GameType.Spectator


@Listen("ModBlockEntityTickClientEvent")
def ModBlockEntityTickClientEvent(args):
    if args["blockName"] != Config.LEVITATION:
        return
    dim = args["dimensionId"]
    box = LevitationLogic.AffectingBox((args["posX"], args["posY"], args["posZ"]),
                                       SettingsClient.Get(Config.LEVITATION_RADIUS_KEY),
                                       Config.MIN_BUILD_HEIGHT.get(dim, 0),
                                       Config.LEVITATION_MAX_Y.get(dim, Config.LEVITATION_DEFAULT_MAX_Y))
    for playerId in clientApi.GetPlayerList():
        footPos = compFactory.CreatePos(playerId).GetFootPos()
        if footPos is None or not LevitationLogic.Intersects(box, footPos) \
                or GameComp.GetPlayerGameType(playerId) == _SPECTATOR:
            continue
        for pos in LevitationLogic.EdgeParticlePositions(box, footPos, MathLogic.RandDouble):
            FxClient.SpawnParticle(Config.LEVITATION_PARTICLE, pos)
