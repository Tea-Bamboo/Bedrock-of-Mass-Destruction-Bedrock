# -*- coding: utf-8 -*-
"""遁地尖矛服务端 (EarthdiveSpear, WallTeleport): 按住蓄力 10 tick 后每 tick 判断能否传送并发指示粒子,
松开时穿墙传送并扣 1 点耐久; 近战命中扣 1; 剩 1 点耐久时不能使用.
挖掘的耐久 (硬度不为 0 时 -2, postMine) 由引擎扣, 与原作一致 (实测), 脚本不处理."""
from ..QuModLibs.Server import *
from ..Config import Items as Config
from .. import serverUtil
from ..Script_Common import FxServer, WorldServer
from ..Script_Common.EventLogic import TimedEvent
from . import EarthdiveSpearLogic

_INVENTORY = enum.ItemPosType.INVENTORY
_CREATIVE = enum.GameType.Creative
_PLAYER = "minecraft:player"
_MELEE_CAUSE = "entity_attack"

# 正在使用尖矛的玩家 -> [已使用 tick 数, 物品栏槽位]
_using = {}


def _SelectedSpearSlot(playerId):
    """主手是遁地尖矛时返回物品栏槽位, 否则 None."""
    itemComp = compFactory.CreateItem(playerId)
    slot = itemComp.GetSelectSlotId()
    item = itemComp.GetPlayerItem(_INVENTORY, slot)
    return slot if item and item["newItemName"] == Config.EARTHDIVE_SPEAR else None


def _FindTeleport(playerId):
    """从眼睛 (再眼睛下 1 格) 沿视线找落点 (WallTeleport.tryTeleport 的判定部分)."""
    eyePos = compFactory.CreatePos(playerId).GetPos()
    rot = compFactory.CreateRot(playerId).GetRot()
    if eyePos is None or rot is None:
        return None, None, None
    dim = compFactory.CreateDimension(playerId).GetEntityDimensionId()
    direction = serverApi.GetDirFromRot(rot)
    landing = EarthdiveSpearLogic.FindTeleportFromEye(
        eyePos, direction, lambda pos: WorldServer.IsSolidBlock(pos, dim), lambda pos: WorldServer.IsAir(pos, dim),
        lambda pos: WorldServer.IsUnbreakable(pos, dim))
    return landing, eyePos, direction


def DamageSpear(playerId, slot, amount):
    """ItemStack.damage(amount, 玩家, MAINHAND): 创造模式不扣; 剩余耐久 <= 0 时物品损坏. 推迟到下一 tick 执行
    (物品事件里直接改耐久可能无效, 见 SetItemDurability 文档), 届时槽位里已不是尖矛则不扣."""
    WorldServer.AddWorldEvent(TimedEvent(lambda: _ApplyDamage(playerId, slot, amount), 0))


def _ApplyDamage(playerId, slot, amount):
    if GameComp.GetPlayerGameType(playerId) == _CREATIVE:
        return
    itemComp = compFactory.CreateItem(playerId)
    item = itemComp.GetPlayerItem(_INVENTORY, slot)
    if not item or item["newItemName"] != Config.EARTHDIVE_SPEAR:
        return
    durability = itemComp.GetItemDurability(_INVENTORY, slot) - amount
    if durability > 0:
        itemComp.SetItemDurability(_INVENTORY, slot, durability)
        return
    itemComp.SetInvItemNum(slot, 0)
    pos = compFactory.CreatePos(playerId).GetFootPos()
    if pos is not None:
        FxServer.PlaySoundInRange(pos, compFactory.CreateDimension(playerId).GetEntityDimensionId(),
                                  Config.ITEM_BREAK_SOUND)


# ---------- 使用 ----------

@Listen(Events.ServerItemTryUseEvent)
def ServerItemTryUseEvent(args):
    """use(): 剩余耐久 <= 1 时不能使用; 否则开始计蓄力."""
    item = args["itemDict"]
    if not item or item["newItemName"] != Config.EARTHDIVE_SPEAR:
        return
    playerId = args["playerId"]
    slot = _SelectedSpearSlot(playerId)
    if slot is None:
        return
    if compFactory.CreateItem(playerId).GetItemDurability(_INVENTORY, slot) <= Config.SPEAR_MIN_USE_DURABILITY:
        args["cancel"] = True
        return
    _using[playerId] = [0, slot]
    serverUtil.AddGameTick(_UsageGameTick)


def _UsageGameTick():
    """usageTick: 蓄力满后每 tick 判断能否传送, 能则发 1 个指示粒子 (只发粒子, 不传送)."""
    for playerId, state in _using.items():
        if _SelectedSpearSlot(playerId) != state[1]:
            del _using[playerId]
            continue
        if EarthdiveSpearLogic.IsCharged(state[0]):
            landing, eyePos, direction = _FindTeleport(playerId)
            if landing is not None:
                pos, vel = EarthdiveSpearLogic.IndicatorParticle(eyePos, direction)
                FxServer.SpawnParticle(Config.SPEAR_INDICATOR, pos,
                                       compFactory.CreateDimension(playerId).GetEntityDimensionId(), vel, 0,
                                       Config.SPEAR_INDICATOR_SPEED)
        state[0] += 1
    if not _using:
        serverUtil.RemoveGameTick(_UsageGameTick)


@Listen(Events.ItemReleaseUsingServerEvent)
def ItemReleaseUsingServerEvent(args):
    """onStoppedUsing: 蓄力满时穿墙传送到落点方块底部中心 (视角不变), 扣 1 点耐久, 在新位置播投掷音; 无冷却."""
    playerId = args["playerId"]
    state = _using.pop(playerId, None)
    if state is None or not EarthdiveSpearLogic.IsCharged(state[0]) or _SelectedSpearSlot(playerId) != state[1]:
        return
    landing = _FindTeleport(playerId)[0]
    if landing is None:
        return
    pos = EarthdiveSpearLogic.LandingPos(landing)
    compFactory.CreatePos(playerId).SetFootPos(pos)
    DamageSpear(playerId, state[1], Config.SPEAR_TELEPORT_DAMAGE)
    FxServer.PlaySoundInRange(pos, compFactory.CreateDimension(playerId).GetEntityDimensionId(),
                              Config.SPEAR_THROW_SOUND)


# ---------- 近战的耐久 ----------

@Listen(Events.ActuallyHurtServerEvent)
def ActuallyHurtServerEvent(args):
    """postHit: 玩家手持尖矛近战命中生物, 耐久 -1."""
    playerId = args["srcId"]
    if (args["cause"] != _MELEE_CAUSE or not playerId or args.get("projectileId") not in (None, "", "-1")
            or compFactory.CreateEngineType(playerId).GetEngineTypeStr() != _PLAYER):
        return
    slot = _SelectedSpearSlot(playerId)
    if slot is not None:
        DamageSpear(playerId, slot, Config.SPEAR_HIT_DAMAGE)

