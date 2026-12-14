# -*- coding: utf-8 -*-
"""硫磺花蜜服务端 (BrimstoneNectarItem.use): 站在 Boss 结构内且该结构需要重置时, 30 tick 后重置所有符合的结构,
立刻播硫磺音, 冷却 80 tick, 下发使用粒子, 非创造扣 1; 都不符合时无效果."""
from ..QuModLibs.Server import *
from ..Config import Fx as FxConfig
from ..Config import Items as Config
from ..Config import Worldgen as WorldgenConfig
from ..Script_Common import FxServer, WorldServer
from ..Script_Common.EventLogic import TimedEvent
from ..Script_Gauntlet import RepairServer as GauntletRepair
from ..Script_Lich import RepairServer as LichRepair
from ..Script_Obsidilith import RepairServer as ObsidilithRepair
from ..Script_VoidBlossom import RepairServer as VoidBlossomRepair
from ..Script_Worldgen import WorldgenServer
from .CooldownServer import PlayerCooldown

_CREATIVE = enum.GameType.Creative
# 原作构造参数顺序: 虚空之花, 下界铁掌, 黑曜巨石柱, 巫妖
_REPAIRS = (
    (WorldgenConfig.VOID_BLOSSOM, VoidBlossomRepair),
    (WorldgenConfig.GAUNTLET_ARENA, GauntletRepair),
    (WorldgenConfig.OBSIDILITH_ARENA, ObsidilithRepair),
    (WorldgenConfig.LICH_TOWER, LichRepair),
)

_cooldown = PlayerCooldown(Config.BRIMSTONE_COOLDOWN_TICKS)


@Listen(Events.ServerItemTryUseEvent)
def ServerItemTryUseEvent(args):
    _Use(args["playerId"], args["itemDict"])


@Listen(Events.ServerItemUseOnEvent)
def ServerItemUseOnEvent(args):
    # 对方块使用时引擎不再触发 ServerItemTryUseEvent; 原作物品没有 useOnBlock, 照样走 use
    _Use(args["entityId"], args["itemDict"])


def _Use(playerId, item):
    if not item or item["newItemName"] != Config.BRIMSTONE_NECTAR or _cooldown.IsCooling(playerId):
        return
    pos = compFactory.CreatePos(playerId).GetFootPos()
    if pos is None:
        return
    dim = compFactory.CreateDimension(playerId).GetEntityDimensionId()
    targets = []
    for structureType, repair in _REPAIRS:
        record = WorldgenServer.GetStructureAt(structureType, dim, pos)
        if record is not None and repair.ShouldRepair(record):
            targets.append((repair, record))
    if not targets:
        return
    # 原作修复时按使用位置重新取结构, 结构记录不会变, 直接沿用; 世界事件晚 1 tick 开始计时, 减 1 与原作同刻
    WorldServer.AddWorldEvent(TimedEvent(lambda: _RepairAll(targets), Config.BRIMSTONE_REPAIR_DELAY - 1))
    FxServer.PlaySoundInRange(pos, dim, Config.BRIMSTONE_SOUND)
    _cooldown.Start(playerId)
    FxServer.Send(FxConfig.CLIENT_VEC3D, pos, dim, (pos,))
    if GameComp.GetPlayerGameType(playerId) != _CREATIVE:
        itemComp = compFactory.CreateItem(playerId)
        itemComp.SetInvItemNum(itemComp.GetSelectSlotId(), item["count"] - 1)


def _RepairAll(targets):
    for repair, record in targets:
        repair.Repair(record)
