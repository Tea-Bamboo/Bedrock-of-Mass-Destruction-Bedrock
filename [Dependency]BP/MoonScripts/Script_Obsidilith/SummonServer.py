# -*- coding: utf-8 -*-
"""黑曜石祭坛服务端 (原作 ObsidilithSummonBlock.onEnderEyeUsed): 手持末影之眼使用未放眼的祭坛时放眼, 100 tick 后祭坛消失并生成黑曜巨石柱."""
from ..QuModLibs.Server import *
from ..Config import Obsidilith as Config
from ..Script_Common import FxServer, WorldServer
from ..Script_Common.EventLogic import TimedEvent

_CLIENT_SUMMON_EFFECTS = "Script_Obsidilith.SummonClient.SummonEffects"
_AIR_BLOCK = {"name": "minecraft:air", "aux": 0}

_blockState = compFactory.CreateBlockState(levelId)
_blockInfo = compFactory.CreateBlockInfo(levelId)
# 本 tick 刚放眼的玩家: 方块交互之后引擎还会走物品使用 (扔出末影之眼), 要一并取消
_eyePlacedPlayers = set()


@Listen(Events.ServerItemTryUseEvent)
def ServerItemTryUseEvent(args):
    if args["playerId"] in _eyePlacedPlayers:
        args["cancel"] = True


@Listen(Events.ServerBlockUseEvent)
def ServerBlockUseEvent(args):
    item = args["itemDict"]
    if args["blockName"] != Config.ALTAR or not item or item["newItemName"] != Config.ENDER_EYE:
        return
    pos = (args["x"], args["y"], args["z"])
    dim = args["dimensionId"]
    states = _blockState.GetBlockStates(pos, dim)
    if not states or states.get(Config.ALTAR_EYE_STATE):
        return
    args["cancel"] = True
    states[Config.ALTAR_EYE_STATE] = True
    _blockState.SetBlockStates(pos, states, dim)
    playerId = args["playerId"]
    _eyePlacedPlayers.add(playerId)
    WorldServer.AddWorldEvent(TimedEvent(lambda: _eyePlacedPlayers.discard(playerId), 0))
    # 原作 stack.decrement(1), 创造模式也扣
    itemComp = compFactory.CreateItem(playerId)
    itemComp.SetInvItemNum(itemComp.GetSelectSlotId(), item["count"] - 1)
    center = (pos[0] + 0.5, pos[1] + 0.5, pos[2] + 0.5)
    FxServer.PlaySoundInRange(center, dim, Config.EYE_FILL_SOUND, 1.0, 1.0)
    FxServer.Send(Config.EYE_FILL_EVENT, center, dim, pos)
    Call(playerId, _CLIENT_SUMMON_EFFECTS, pos)
    WorldServer.AddWorldEvent(TimedEvent(lambda: _Summon(pos, dim), Config.SUMMON_DELAY))


def _Summon(pos, dim):
    _blockInfo.SetBlockNew(pos, _AIR_BLOCK, 0, dim)
    System.CreateEngineEntityByTypeStr(Config.IDENTIFIER, (pos[0] + 0.5, pos[1], pos[2] + 0.5), (0, 0), dim)
