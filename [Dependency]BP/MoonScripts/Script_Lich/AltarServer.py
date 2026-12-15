# -*- coding: utf-8 -*-
"""雕纹石头祭坛服务端: 灵魂之星点亮祭坛 (SoulStarItem.useOnBlock), 第 4 个点亮后 21 tick 拆祭坛并召唤巫妖 (spawnLich),
环境粒子 (ChiseledStoneAltarBlock.randomDisplayTick) 的触发."""
import random

from ..QuModLibs.Server import *
from ..Config import Blocks as BlocksConfig
from ..Config import Fx as FxConfig
from ..Config import Lich as Config
from ..Script_Common import FxServer, MathLogic, WorldLogic, WorldServer
from ..Script_Common.EventLogic import TimedEvent
from . import SoulStarServer

_CLIENT_LIGHT_EFFECTS = "Script_Lich.AltarClient.LightEffects"

_blockInfo = compFactory.CreateBlockInfo(levelId)
_blockState = compFactory.CreateBlockState(levelId)


def _AltarLit(pos, dim):
    """不是祭坛为 None, 否则为是否已点亮. 原作按 "带 lit 属性的方块" 判定, 这里只认祭坛."""
    if _blockInfo.GetBlockNew(pos, dim)["name"] != Config.ALTAR:
        return None
    return bool((_blockState.GetBlockStates(pos, dim) or {}).get(Config.ALTAR_LIT_STATE))


@Listen(Events.ServerBlockUseEvent)
def ServerBlockUseEvent(args):
    item = args["itemDict"]
    if args["blockName"] != Config.ALTAR or not item or item["newItemName"] != Config.SOUL_STAR:
        return
    playerId = args["playerId"]
    SoulStarServer.MarkHandled(playerId)
    pos = (args["x"], args["y"], args["z"])
    dim = args["dimensionId"]
    states = _blockState.GetBlockStates(pos, dim)
    if not states or states.get(Config.ALTAR_LIT_STATE):
        return
    args["cancel"] = True
    states[Config.ALTAR_LIT_STATE] = True
    _blockState.SetBlockStates(pos, states, dim)
    # 原作 stack.decrement(1), 创造模式也扣
    itemComp = compFactory.CreateItem(playerId)
    itemComp.SetInvItemNum(itemComp.GetSelectSlotId(), item["count"] - 1)
    hitPos = (pos[0] + args["clickX"], pos[1] + args["clickY"], pos[2] + args["clickZ"])
    FxServer.PlaySoundInRange(hitPos, dim, Config.SOUL_STAR_SOUND, Config.PLACE_VOLUME)
    Call(playerId, _CLIENT_LIGHT_EFFECTS, pos)
    litCount = sum(1 for offset in Config.ALTAR_OFFSETS if _AltarLit(MathLogic.VecAdd(pos, offset), dim))
    if litCount == Config.ALTARS_LIT_TO_SUMMON:
        WorldServer.AddWorldEvent(TimedEvent(lambda: _BreakAndSummon(pos, dim), Config.SUMMON_DELAY))


def _BreakAndSummon(pos, dim):
    for offset in Config.ALTAR_OFFSETS:
        altarPos = MathLogic.VecAdd(pos, offset)
        if _AltarLit(altarPos, dim) is not None:
            WorldServer.BreakBlock(altarPos, dim)
    WorldServer.BreakBlock(pos, dim)
    _SpawnLich(pos, dim)


def _SpawnLich(blockPos, dim):
    """spawnLich: 祭坛方块角为中心, 距离恒 15 格 (原作缺陷); 200 次都不合格时放在角点 + (5, 0, 0)."""
    spawnPos = tuple(float(c) for c in blockPos)
    placed = WorldLogic.TryPlacement(
        Config.SUMMON_TRIES,
        lambda: WorldLogic.HorizontalRangedSpawnPosition(spawnPos, Config.SUMMON_MIN_DISTANCE,
                                                         Config.SUMMON_MAX_DISTANCE),
        lambda candidate: WorldServer.CanSpawn(candidate, dim, Config.LICH_SIZE),
        lambda candidate: _CreateLich(candidate, dim, True))
    if not placed:
        _CreateLich(MathLogic.VecAdd(spawnPos, Config.SUMMON_FALLBACK_OFFSET), dim, False)


def _CreateLich(pos, dim, spawnEffects):
    entityId = System.CreateEngineEntityByTypeStr(Config.LICH, pos, (0, 0), dim)
    if entityId is not None and spawnEffects:
        FxServer.Send(Config.SUMMON_SMOKE_EVENT, pos, dim, (pos, Config.LICH_SIZE))


@Listen(Events.ServerBlockEntityTickEvent)
def ServerBlockEntityTickEvent(args):
    if args["blockName"] != Config.ALTAR or random.random() >= BlocksConfig.RANDOM_DISPLAY_CHANCE:
        return
    pos = (args["posX"], args["posY"], args["posZ"])
    dim = args["dimension"]
    lit = _AltarLit(pos, dim)
    if lit and MathLogic.RandRange(0, Config.ALTAR_LIT_FIRE_ODDS) != 0:
        return
    FxServer.Send(Config.ALTAR_DISPLAY_EVENT, pos, dim, (pos, lit), FxConfig.PARTICLE_RADIUS)
