# -*- coding: utf-8 -*-
"""爆裂激化器服务端 (原作 MonolithBlock.getExplosionPower + ExplosionMixin): 64 格立方内的爆炸威力 x 1.3, 不叠加.

本模组的爆炸在 WorldServer.CreateExplosion 发起处放大. 原版爆炸没有爆炸前改威力的事件: 在 ExplosionServerEvent 里
按来源实体查出原威力, 在原位用 CreateExplosion 重放 (自动 x 1.3), 重放成功后取消原爆炸的全部方块破坏;
实体被两次爆炸命中, 无敌帧内只结算差值. 认不出来源的爆炸不处理."""
import math

from ..QuModLibs.Server import *
from ..Config import Blocks as Config
from ..Script_Common import WorldServer
from . import MonolithLogic


def _SourceInfo(entityId):
    """来源实体对应的 (威力, 起火, 受 mobGriefing 控制); 不是已知来源为 None."""
    entityType = compFactory.CreateEngineType(entityId).GetEngineTypeStr()
    info = Config.VANILLA_EXPLOSIONS.get(entityType)
    if info is not None and entityType == Config.CREEPER \
            and compFactory.CreateExtraData(entityId).GetExtraData(Config.CHARGED_CREEPER_KEY):
        info = (Config.CHARGED_CREEPER_POWER,) + info[1:]
    return info


def _FindSource(sourceId, center, dim):
    """sourceId 为 None (TNT, 苦力怕) 时取爆炸点附近最近的已知来源实体; 有 sourceId 时只认它.

    :return: (实体 id, (威力, 起火, 受 mobGriefing 控制)); 认不出为 None
    """
    if sourceId is not None:
        info = _SourceInfo(sourceId)
        return None if info is None else (sourceId, info)
    r = Config.EXPLOSION_SOURCE_RADIUS
    start = tuple(int(math.floor(c - r)) for c in center)
    end = tuple(int(math.ceil(c + r)) for c in center)
    candidates = []
    for entityId in GameComp.GetEntitiesInSquareArea(None, start, end, dim):
        info = _SourceInfo(entityId)
        pos = compFactory.CreatePos(entityId).GetFootPos() if info is not None else None
        if pos is not None:
            candidates.append((pos, (entityId, info)))
    return MonolithLogic.NearestSource(candidates, center, r)


@Listen(Events.ExplosionServerEvent)
def ExplosionServerEvent(args):
    # CreateExplosion 进行中 (本模组的爆炸与这里的重放) 时同步触发, 已在发起处放大过
    if WorldServer.CurrentExplosionPos(None) is not None:
        return
    dim = args["dimensionId"]
    center = tuple(args["explodePos"])
    if not WorldServer.CachedBlockNear(center, dim, Config.MONOLITH):
        return
    source = _FindSource(args["sourceId"], center, dim)
    if source is None:
        return
    sourceId, (power, fire, griefing) = source
    if WorldServer.CreateExplosion(center, dim, power, fire, sourceId, None if griefing else True):
        blocks = args["blocks"]
        for i, block in enumerate(blocks):
            blocks[i] = (block[0], block[1], block[2], True)


@Listen(Events.EntityDefinitionsEventServerEvent)
def EntityDefinitionsEventServerEvent(args):
    """苦力怕被闪电击中变为闪电苦力怕 (威力 6); 实体事件不能事后查询, 记进 ExtraData (随存档)."""
    if args["eventName"] == Config.CREEPER_CHARGE_EVENT:
        compFactory.CreateExtraData(args["entityId"]).SetExtraData(Config.CHARGED_CREEPER_KEY, True)
