# -*- coding: utf-8 -*-
"""灵魂之星服务端: 击杀计数掉落 (LichKillCounter), 对空气使用时飞向最近的巫妖塔 (SoulStarItem.use), 指路实体飞行 (SoulStarEntity)."""
import random

from ..QuModLibs.Server import *
from ..Config import Lich as Config
from ..Config import Worldgen as WorldgenConfig
from .. import serverUtil
from ..Script_Common import FxServer, WorldServer
from ..Script_Common.EventLogic import TimedEvent
from ..Script_Settings import SettingsServer
from ..Script_Worldgen import WorldgenServer
from . import LichLogic

_PLAYER = "minecraft:player"
_INVENTORY = enum.ItemPosType.INVENTORY

# 指路实体 id -> [位置, 速度, 目标点, 维度]; 不存档
_stars = {}
# 定位当刻没查完, 之后每游戏刻接着查的玩家 -> (维度, 区域生成器); 不存档
_searches = {}
# 本 tick 已处理过灵魂之星使用的玩家 (点了祭坛或已尝试发射): 原作指着祭坛时 use 直接返回 pass (交给 useOnBlock)
_handledPlayers = set()


def MarkHandled(playerId):
    """让随后 4 tick 内的物品使用事件不再发射指路实体 (AltarServer 在方块交互时也调用).

    按住使用键时引擎重复上报使用事件, 原版 Java 的重复使用间隔为 4 tick (itemUseCooldown).
    """
    _handledPlayers.add(playerId)
    WorldServer.AddWorldEvent(TimedEvent(lambda: _handledPlayers.discard(playerId), Config.USE_COOLDOWN))


# ---------- 击杀计数 ----------

@Listen(Events.MobDieEvent)
def MobDieEvent(args):
    playerId = args["attacker"]
    if not playerId or not SettingsServer.Get("lich.summonMechanic.isEnabled"):
        return
    if compFactory.CreateEngineType(playerId).GetEngineTypeStr() != _PLAYER:
        return
    entityId = args["id"]
    if compFactory.CreateEngineType(entityId).GetEngineTypeStr() not in \
            SettingsServer.Get("lich.summonMechanic.entitiesThatCountToSummonCounter"):
        return
    extraData = compFactory.CreateExtraData(playerId)
    total = (extraData.GetExtraData(Config.KILL_COUNT_KEY) or 0) + 1
    extraData.SetExtraData(Config.KILL_COUNT_KEY, total)
    if total % SettingsServer.Get("lich.summonMechanic.numEntitiesKilledToDropSoulStar") != 0:
        return
    pos = compFactory.CreatePos(entityId).GetFootPos()
    if pos is None:
        return
    dim = compFactory.CreateDimension(entityId).GetEntityDimensionId()
    FxServer.SpawnParticle(Config.SOUL_FLAME, (pos[0], pos[1] + Config.KILL_PARTICLE_HEIGHT, pos[2]), dim,
                           Config.SOUL_FLAME_OFFSET, Config.KILL_PARTICLE_COUNT)
    System.CreateEngineItemEntity(dict(Config.SOUL_STAR_ITEM), dim, pos)


# ---------- 使用 ----------

@Listen(Events.ServerItemUseOnEvent)
def ServerItemUseOnEvent(args):
    # 对非祭坛方块使用 (引擎不再触发 ServerItemTryUseEvent): 原作 useOnBlock 返回 pass 后照样走 use
    if args["blockName"] != Config.ALTAR:
        _Use(args["entityId"], args["itemDict"])


@Listen(Events.ServerItemTryUseEvent)
def ServerItemTryUseEvent(args):
    item = args["itemDict"]
    if item and item["newItemName"] == Config.SOUL_STAR and args["playerId"] in _handledPlayers:
        args["cancel"] = True
        return
    _Use(args["playerId"], item)


def _Use(playerId, item):
    """SoulStarItem.use: 找到巫妖塔时在眼睛高度生成指路实体, 非创造扣 1; 找不到不消耗.
    当刻没查完 (群系缓存为空时定位远处的塔) 不算找不到: 之后每游戏刻接着查, 找到时再发射."""
    if not item or item["newItemName"] != Config.SOUL_STAR or playerId in _handledPlayers:
        return
    MarkHandled(playerId)
    if playerId in _searches:
        return
    footPos = compFactory.CreatePos(playerId).GetFootPos()
    dim = compFactory.CreateDimension(playerId).GetEntityDimensionId()
    if footPos is None:
        return
    regions = WorldgenServer.LocateRegions(WorldgenConfig.LICH_TOWER, footPos, Config.LOCATE_RADIUS)
    located = WorldgenServer.Locate(WorldgenConfig.LICH_TOWER, dim, footPos, Config.LOCATE_RADIUS,
                                    WorldgenConfig.LOCATE_MAX_EVALUATIONS, regions)
    if located is WorldgenServer.LOCATE_PENDING:
        _searches[playerId] = (dim, regions)
        serverUtil.AddGameTick(_SearchGameTick)
    elif located is not None:
        _Launch(playerId, located, item["count"])


def _SearchGameTick():
    """续查定位; 玩家离线, 换维度或主手已不是灵魂之星时放弃."""
    for playerId, (dim, regions) in _searches.items():
        itemComp = compFactory.CreateItem(playerId)
        item = itemComp.GetPlayerItem(_INVENTORY, itemComp.GetSelectSlotId())
        if not item or item["newItemName"] != Config.SOUL_STAR or \
                compFactory.CreateDimension(playerId).GetEntityDimensionId() != dim:
            del _searches[playerId]
            continue
        located = WorldgenServer.Locate(WorldgenConfig.LICH_TOWER, dim, None, Config.LOCATE_RADIUS,
                                        Config.LOCATE_TICK_EVALUATIONS, regions)
        if located is WorldgenServer.LOCATE_PENDING:
            continue
        del _searches[playerId]
        if located is not None:
            _Launch(playerId, located, item["count"])
    if not _searches:
        serverUtil.RemoveGameTick(_SearchGameTick)


def _Launch(playerId, located, count):
    """在玩家眼睛高度生成飞向 located 的指路实体, 非创造时把主手的灵魂之星设为 count - 1."""
    footPos = compFactory.CreatePos(playerId).GetFootPos()
    eyePos = compFactory.CreatePos(playerId).GetPos()
    dim = compFactory.CreateDimension(playerId).GetEntityDimensionId()
    if footPos is None or eyePos is None:
        return
    spawnPos = (footPos[0], eyePos[1], footPos[2])
    entityId = System.CreateEngineEntityByTypeStr(Config.SOUL_STAR, spawnPos, (0, 0), dim)
    if entityId is None:
        return
    _stars[entityId] = [spawnPos, (0.0, 0.0, 0.0), LichLogic.SoulStarTarget(spawnPos, located), dim]
    serverUtil.AddGameTick(_SoulStarGameTick)
    FxServer.PlaySoundInRange(footPos, dim, Config.LAUNCH_SOUND, Config.LAUNCH_VOLUME,
                              0.4 / (random.random() * 0.4 + 0.8))
    if GameComp.GetPlayerGameType(playerId) != enum.GameType.Creative:
        itemComp = compFactory.CreateItem(playerId)
        itemComp.SetInvItemNum(itemComp.GetSelectSlotId(), count - 1)


# ---------- 指路实体 ----------

def _SoulStarGameTick():
    for entityId, star in _stars.items():
        posComp = compFactory.CreatePos(entityId)
        # 被卸载或移除: 卸载后重新加载时由 AddEntityServerEvent 变回物品
        if posComp.GetFootPos() is None:
            del _stars[entityId]
            continue
        pos, vel, target, dim = star
        nextPos, star[1], arrived = LichLogic.SoulStarStep(pos, vel, target)
        if arrived:
            del _stars[entityId]
            FxServer.PlaySoundInRange(pos, dim, Config.SOUL_STAR_SOUND, Config.LAND_VOLUME, Config.LAND_PITCH)
            DestroyEntity(entityId)
            System.CreateEngineItemEntity(dict(Config.SOUL_STAR_ITEM), dim, pos)
            continue
        star[0] = nextPos
        posComp.SetFootPos(nextPos)
    if not _stars:
        serverUtil.RemoveGameTick(_SoulStarGameTick)


@Listen(Events.AddEntityServerEvent)
def AddEntityServerEvent(args):
    """从存档加载 (或 /summon) 的指路实体没有飞行状态: 下一 tick 原地变回灵魂之星物品, 不丢物品."""
    if args["engineTypeStr"] == Config.SOUL_STAR:
        entityId = args["id"]
        WorldServer.AddWorldEvent(TimedEvent(lambda: _DropOrphan(entityId), 0))


def _DropOrphan(entityId):
    if entityId in _stars:
        return
    pos = compFactory.CreatePos(entityId).GetFootPos()
    if pos is None:
        return
    dim = compFactory.CreateDimension(entityId).GetEntityDimensionId()
    DestroyEntity(entityId)
    System.CreateEngineItemEntity(dict(Config.SOUL_STAR_ITEM), dim, pos)
