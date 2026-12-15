# -*- coding: utf-8 -*-
"""充能末影珍珠服务端 (ChargedEnderPearlItem, ChargedEnderPearlEntity): 使用时抛出珍珠, 不消耗, 冷却 180 tick (创造也冷却);
落地 (命中方块或实体) 时传送主人, 给抗性提升 II 与缓降, 击退周围生物, 下发落点粒子, 播着地音; 主人死亡时珍珠消失.
珍珠由引擎 minecraft:projectile (runtime minecraft:snowball) 飞行, 与原作 ThrownEntity 一致."""
import random

from ..QuModLibs.Server import *
from ..Config import Fx as FxConfig
from ..Config import Items as Config
from .. import serverUtil
from ..Script_Common import FxServer, MathLogic, WorldServer
from ..Script_Common.EventLogic import TimedEvent
from . import ChargedEnderPearlLogic
from .CooldownServer import PlayerCooldown

_PLAYER = "minecraft:player"
_SPECTATOR = enum.GameType.Spectator
_ENTITY_HIT = "ENTITY"

_projectileComp = compFactory.CreateProjectile(levelId)
_cooldown = PlayerCooldown(Config.PEARL_COOLDOWN_TICKS)
# 本脚本抛出且仍在飞行的珍珠 -> 主人; 只用于 "主人死亡时消失"
_pearls = {}
# 已结算的珍珠: 引擎同一 tick 可能上报两次碰撞, 原作 isRemoved 后不再结算
_landed = set()


# ---------- 使用 ----------

@Listen(Events.ServerItemTryUseEvent)
def ServerItemTryUseEvent(args):
    _Throw(args["playerId"], args["itemDict"])


@Listen(Events.ServerItemUseOnEvent)
def ServerItemUseOnEvent(args):
    # 对方块使用时引擎不再触发 ServerItemTryUseEvent; 原作物品没有 useOnBlock, 照样走 use
    _Throw(args["entityId"], args["itemDict"])


def _Throw(playerId, item):
    """ChargedEnderPearlItem.use: 抛出音, 冷却, 从眼睛下 0.1 格以 1.5 的速度抛出珍珠; 不消耗物品."""
    if not item or item["newItemName"] != Config.CHARGED_ENDER_PEARL or _cooldown.IsCooling(playerId):
        return
    footPos = compFactory.CreatePos(playerId).GetFootPos()
    eyePos = compFactory.CreatePos(playerId).GetPos()
    rot = compFactory.CreateRot(playerId).GetRot()
    if footPos is None or eyePos is None or rot is None:
        return
    dim = compFactory.CreateDimension(playerId).GetEntityDimensionId()
    _cooldown.Start(playerId)
    FxServer.PlaySoundInRange(footPos, dim, Config.PEARL_THROW_SOUND, Config.PEARL_THROW_VOLUME,
                              0.4 / (random.random() * 0.4 + 0.8))
    velocity = ChargedEnderPearlLogic.ThrowVelocity(rot[0], rot[1])
    # 引擎按 归一化方向 * power 设初速度
    pearlId = _projectileComp.CreateProjectileEntity(playerId, Config.CHARGED_ENDER_PEARL, {
        "position": MathLogic.VecAdd(eyePos, Config.PEARL_SPAWN_OFFSET),
        "direction": velocity,
        "power": MathLogic.VecLength(velocity),
    })
    if pearlId and pearlId != "-1":
        _pearls[pearlId] = playerId
        serverUtil.AddGameTick(_PearlGameTick)


def _PearlGameTick():
    """ChargedEnderPearlEntity.tick: 主人是玩家且已死亡时珍珠消失 (离线的主人不算)."""
    players = serverApi.GetPlayerList()
    for pearlId, ownerId in _pearls.items():
        if compFactory.CreatePos(pearlId).GetFootPos() is None:
            del _pearls[pearlId]
        elif ownerId in players and not GameComp.IsEntityAlive(ownerId):
            del _pearls[pearlId]
            DestroyEntity(pearlId)
    if not _pearls:
        serverUtil.RemoveGameTick(_PearlGameTick)


# ---------- 落地 ----------

@Listen(Events.ProjectileDoHitEffectEvent)
def ProjectileDoHitEffectEvent(args):
    """onEntityHit (0 伤害) 与 onCollision -> serverCollision. 事件里珍珠的位置是碰撞前的位置 (实测), 即原作的 pos;
    结算后由引擎移除 (remove_on_hit)."""
    pearlId = args["id"]
    if compFactory.CreateEngineType(pearlId).GetEngineTypeStr() != Config.CHARGED_ENDER_PEARL or pearlId in _landed:
        return
    pos = compFactory.CreatePos(pearlId).GetFootPos()
    if pos is None:
        return
    _landed.add(pearlId)
    WorldServer.AddWorldEvent(TimedEvent(lambda: _landed.discard(pearlId), 1))
    _pearls.pop(pearlId, None)
    ownerId = args["srcId"]
    if ownerId in (None, "", "-1") or compFactory.CreatePos(ownerId).GetFootPos() is None:
        ownerId = None
    if args["hitTargetType"] == _ENTITY_HIT and args["targetId"]:
        compFactory.CreateHurt(args["targetId"]).Hurt(0, Config.PEARL_HIT_CAUSE, ownerId, pearlId, True)
    dim = compFactory.CreateDimension(pearlId).GetEntityDimensionId()
    _TeleportOwner(ownerId, pos, dim)
    _ApplyImpact(ownerId, pos, dim)
    FxServer.Send(FxConfig.CHARGED_ENDER_PEARL_IMPACT, pos, dim, (pos,))
    FxServer.PlaySoundInRange(pos, dim, Config.PEARL_IMPACT_SOUND,
                              pitch=MathLogic.RandomPitch() * Config.PEARL_IMPACT_PITCH_SCALE)


def _TeleportOwner(ownerId, pos, dim):
    """teleportEntity: 玩家主人需在同一维度, 骑乘时先下坐骑; 没有落地伤害."""
    if ownerId is None:
        return
    if compFactory.CreateEngineType(ownerId).GetEngineTypeStr() == _PLAYER:
        if compFactory.CreateDimension(ownerId).GetEntityDimensionId() != dim:
            return
        # 没在骑乘时返回 False, 不做事
        compFactory.CreateRide(ownerId).StopEntityRiding()
    compFactory.CreatePos(ownerId).SetFootPos(pos)


def _ApplyImpact(ownerId, pos, dim):
    """applyStatusEffects: 主人是生物时给抗性提升 II 6 秒与缓降 1 秒; 再击退查询盒内除主人外的生物 (远离珍珠, 0.4)."""
    if ownerId is not None and WorldServer.IsMob(ownerId):
        effectComp = compFactory.CreateEffect(ownerId)
        for name, seconds, amplifier in Config.PEARL_EFFECTS:
            effectComp.AddEffectToEntity(name, seconds, amplifier, True)
    box = ChargedEnderPearlLogic.QueryBox(pos)
    for entityId in GameComp.GetEntitiesInSquareArea(None, box[:3], box[3:], dim) or []:
        if entityId == ownerId or not WorldServer.IsMob(entityId):
            continue
        if (compFactory.CreateEngineType(entityId).GetEngineTypeStr() == _PLAYER
                and GameComp.GetPlayerGameType(entityId) == _SPECTATOR):
            continue
        entityPos = compFactory.CreatePos(entityId).GetFootPos()
        entityBox = WorldServer.GetEntityBox(entityId)
        if entityPos is None or entityBox is None:
            continue
        if ChargedEnderPearlLogic.ShouldKnockback(entityPos, entityBox, pos):
            WorldServer.TakeKnockback(entityId, Config.PEARL_KNOCKBACK, pos[0] - entityPos[0], pos[2] - entityPos[2])
