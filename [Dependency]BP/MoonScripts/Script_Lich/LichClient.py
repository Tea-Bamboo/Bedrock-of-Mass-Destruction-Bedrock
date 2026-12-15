# -*- coding: utf-8 -*-
"""暗夜巫妖客户端 (原作 LichEntity 的 AnimationHolder, LichParticleHandler 的待机, 血量阶段, 坠星, 霜星, 幻翼, 传送, 死亡粒子):
状态字节驱动动画控制器, 每 tick 10% 的待机蓝火, 血量跨过阶段时眼睛处的 20 个蓝火, 坠星与霜星发射点的蓄力粒子,
召唤幻翼时头顶的白火, 传送前后眼睛周围的紫色旋涡, 暴走三招的蓄力点, 圆环与召唤环, 死亡后 10 tick 眼睛处的蓝火,
玩家近战打中彗星的视线判定.

动画控制器 (controller.animation.moon.lich) 在序列号变化时切到对应动画, 播完接 idle (传送接 teleporting);
float, skull_float, book_idle 常驻; 身体前倾与头部俯仰由 lich_code 动画按 Molang 计算 (LichCodeAnimations).
彗星与冰球的模型, 自转, 轨迹粒子在资源包里 (comet / blue_fireball 的客户端实体)."""
import itertools
import random

from ..QuModLibs.Client import *
from ..Config import Fx as FxConfig
from ..Config import Lich as Config
from ..Script_Common import FxClient, MathLogic
from ..Script_Common.EventLogic import Event, TimedEvent
from . import LichLogic

# 全局递增, 保证每次收到状态时序列号都与控制器记下的不同
_animationSeq = itertools.count(1)

_queryVariable = compFactory.CreateQueryVariable(levelId)
_queryVariable.Register(Config.ANIMATION_QUERY, 0.0)
_queryVariable.Register(Config.ANIMATION_SEQ_QUERY, 0.0)

# 客户端已加载的彗星, 用于近战判定
_comets = set()
# 暴走坠星圆环, 暴走霜星蓄力的偏移, 见 _ByDirection
_ringCache = [None, None]
_volleyCache = [None, None]


def _OnStatus(entityId, status):
    if status == FxConfig.LICH_HP_BELOW_THRESHOLD:
        _ThresholdEffect(entityId)
    elif status == FxConfig.LICH_COMET:
        _ChargeEffect(entityId, _CometCharge, Config.COMET_CHARGE_DELAY, Config.COMET_THROW_DELAY)
    elif status == FxConfig.LICH_VOLLEY:
        # 原作缺陷: 攻击取消时发的也是 6, 同样会放这些粒子
        _ChargeEffect(entityId, _VolleyCharge, Config.VOLLEY_CHARGE_DELAY, Config.VOLLEY_THROW_DELAY)
    elif status == FxConfig.LICH_MINION:
        _ChargeEffect(entityId, _MinionCharge, Config.MINION_PARTICLE_DELAY, Config.MINION_SUMMON_DELAY)
    elif status == FxConfig.LICH_TELEPORT:
        _ChargeEffect(entityId, _TeleportSwirl, Config.TELEPORT_PARTICLE_DELAY,
                      Config.TELEPORT_PARTICLE_DELAY + Config.TELEPORT_PARTICLE_DURATION)
    elif status == FxConfig.LICH_END_TELEPORT:
        _ChargeEffect(entityId, _TeleportSwirl, Config.END_TELEPORT_PARTICLE_DELAY,
                      Config.END_TELEPORT_PARTICLE_DELAY + Config.TELEPORT_PARTICLE_DURATION)
    elif status == FxConfig.LICH_COMET_RAGE:
        _CometRageEffect(entityId)
    elif status == FxConfig.LICH_VOLLEY_RAGE:
        for wave in xrange(Config.RAGE_VOLLEY_COUNT):
            delay = Config.RAGE_VOLLEY_PARTICLE_DELAY + wave * Config.RAGE_VOLLEY_BETWEEN_DELAY
            _ChargeEffect(entityId, lambda e, eye, w=wave: _RageVolleyCharge(e, eye, w), delay,
                          delay + Config.RAGE_VOLLEY_BETWEEN_DELAY)
    elif status == FxConfig.LICH_MINION_RAGE:
        FxClient.AddWorldEvent(TimedEvent(lambda: _SummonRings(entityId), Config.RAGE_SUMMON_RING_DELAY,
                                          shouldCancel=lambda: not GameComp.IsEntityAlive(entityId)))
    elif status == FxConfig.LICH_DEATH:
        _ChargeEffect(entityId, _DeathFlames, 0, Config.DEATH_PARTICLE_TICKS, False)
    animation = Config.ANIMATIONS.get(status)
    if animation is None:
        return
    comp = compFactory.CreateQueryVariable(entityId)
    comp.Set(Config.ANIMATION_QUERY, float(animation))
    comp.Set(Config.ANIMATION_SEQ_QUERY, float(next(_animationSeq)))


def _ThresholdEffect(entityId):
    pos = compFactory.CreatePos(entityId).GetFootPos()
    if pos is None:
        return
    eyePos = (pos[0], pos[1] + Config.EYE_HEIGHT, pos[2])
    for _ in xrange(Config.THRESHOLD_PARTICLE_COUNT):
        FxClient.SpawnParticle(Config.SOUL_FLAME, eyePos, MathLogic.RandVec(), **Config.THRESHOLD_PARTICLE_VARS)


def _ChargeEffect(entityId, spawn, delay, throwDelay, stopOnDeath=True):
    """蓄力粒子 (cometEffect, volleyEffect): 收到状态后第 delay + 1 .. throwDelay tick 每 tick 调用 spawn(实体, 眼睛),
    stopOnDeath 时巫妖死亡即停; 实体已移除的 tick 跳过."""
    def Spawn():
        pos = compFactory.CreatePos(entityId).GetFootPos()
        if pos is not None:
            spawn(entityId, (pos[0], pos[1] + Config.EYE_HEIGHT, pos[2]))

    cancel = (lambda: not GameComp.IsEntityAlive(entityId)) if stopOnDeath else None
    FxClient.AddWorldEvent(TimedEvent(Spawn, delay, throwDelay - delay, cancel))


def _CometCharge(entityId, eyePos):
    FxClient.SpawnParticle(Config.COMET_CHARGE_PARTICLE, MathLogic.VecAdd(eyePos, Config.COMET_LAUNCH_OFFSET))


def _VolleyCharge(entityId, eyePos):
    rot = compFactory.CreateRot(entityId).GetRot()
    if rot is None:
        return
    for offset in LichLogic.MissileLaunchOffsets(clientApi.GetDirFromRot(rot)):
        FxClient.SpawnParticle(Config.SOUL_FLAME, MathLogic.VecAdd(eyePos, offset), **Config.VOLLEY_CHARGE_VARS)


def _MinionCharge(entityId, eyePos):
    horizontal = MathLogic.VecNormalize(MathLogic.PlaneProject(MathLogic.RandVec(), MathLogic.Y_AXIS))
    pos = MathLogic.VecAdd(MathLogic.VecAdd(eyePos, Config.MINION_PARTICLE_OFFSET),
                           MathLogic.VecMul(horizontal, random.gauss(0.0, 1.0)))
    speed = MathLogic.RandDouble(Config.MINION_PARTICLE_SPEED) + Config.MINION_PARTICLE_SPEED
    FxClient.SpawnParticle(Config.SOUL_FLAME, pos, (0.0, speed, 0.0), **Config.MINION_PARTICLE_VARS)


def _TeleportSwirl(entityId, eyePos):
    FxClient.SpawnParticle(Config.TELEPORT_PARTICLE,
                           MathLogic.VecAdd(eyePos, MathLogic.VecMul(MathLogic.RandVec(), Config.TELEPORT_PARTICLE_SPREAD)))


def _DeathFlames(entityId, eyePos):
    for _ in xrange(Config.DEATH_PARTICLE_COUNT):
        FxClient.SpawnParticle(Config.SOUL_FLAME, eyePos, MathLogic.RandVec(), **Config.DEATH_PARTICLE_VARS)


def _Direction(entityId):
    rot = compFactory.CreateRot(entityId).GetRot()
    return None if rot is None else clientApi.GetDirFromRot(rot)


def _CometRageEffect(entityId):
    """cometRageEffect: 6 个发射点依次蓄力 60 tick (按当前朝向重算), 同时 240 tick 内每 tick 画眼睛周围的 72 点白色圆环."""
    for i in xrange(Config.RAGE_COMET_COUNT):
        delay = i * Config.RAGE_COMET_BETWEEN_DELAY
        _ChargeEffect(entityId, lambda e, eye, index=i: _RageCometCharge(e, eye, index), delay,
                      delay + Config.RAGE_COMET_INITIAL_DELAY)
    _ChargeEffect(entityId, _RageRing, 0, Config.COMET_RAGE_COOLDOWN)


def _RageCometCharge(entityId, eyePos, index):
    direction = _Direction(entityId)
    if direction is not None:
        offset = LichLogic.RageCometOffsets(direction)[index]
        FxClient.SpawnParticle(Config.COMET_CHARGE_PARTICLE, MathLogic.VecAdd(eyePos, offset))


def _RageRing(entityId, eyePos):
    direction = _Direction(entityId)
    if direction is None:
        return
    points = _ByDirection(_ringCache, direction,
                          lambda d: MathLogic.CirclePoints(Config.RAGE_RING_RADIUS, Config.RAGE_RING_POINTS, d))
    FxClient.SpawnParticles(Config.SOUL_FLAME, [MathLogic.VecAdd(eyePos, point) for point in points],
                            **Config.RAGE_RING_VARS)


def _RageVolleyCharge(entityId, eyePos, wave):
    direction = _Direction(entityId)
    if direction is None:
        return
    offsets = _ByDirection(_volleyCache, direction, LichLogic.RageMissileVolleys)[wave]
    FxClient.SpawnParticles(Config.SOUL_FLAME, [MathLogic.VecAdd(eyePos, offset) for offset in offsets],
                            **Config.VOLLEY_CHARGE_VARS)


def _ByDirection(cache, direction, compute):
    """按朝向缓存的偏移 (巫妖不转身时每 tick 相同, 只算一次); cache 为 [朝向, 结果], 只记最近一个朝向."""
    if cache[0] != direction:
        cache[0], cache[1] = direction, compute(direction)
    return cache[1]


def _SummonRings(entityId):
    """minionRageEffect / animatedParticleMagicCircle: 以此刻脚底为圆心逐点画 3 个环, 画完时整环再放一次白火.
    原作环 2, 3 的旋转结果被丢弃, 这里同样不转."""
    pos = compFactory.CreatePos(entityId).GetFootPos()
    direction = _Direction(entityId)
    if pos is None or direction is None:
        return
    for radius, points, time in Config.RAGE_SUMMON_RINGS:
        circle = [MathLogic.VecAdd(pos, p) for p in MathLogic.CirclePoints(radius, points, direction)]
        timeScale = time / float(points)
        for j, point in enumerate(circle):
            FxClient.AddWorldEvent(TimedEvent(
                lambda p=point: FxClient.SpawnParticle(Config.SOUL_FLAME, p, **Config.RAGE_SUMMON_RING_VARS),
                int(j * timeScale)))
        FxClient.AddWorldEvent(TimedEvent(lambda c=circle: _SummonRingComplete(c), int(points * timeScale)))


def _SummonRingComplete(circle):
    for point in circle:
        FxClient.SpawnParticle(Config.SOUL_FLAME, point, **Config.RAGE_SUMMON_RING_COMPLETE_VARS)


class _IdleFlames(object):
    """待机粒子: 每 tick 10% 在脚底下方 1 格周围放 1 个蓝火, 速度同巫妖."""

    def __init__(self, entityId):
        self.posComp = compFactory.CreatePos(entityId)
        self.lastPos = self.posComp.GetFootPos()

    def IsRemoved(self):
        return self.posComp.GetFootPos() is None

    def Spawn(self):
        pos = self.posComp.GetFootPos()
        if pos is None:
            return
        # 客户端拿不到服务端速度, 用每 tick 位移代替
        velocity = MathLogic.VecSub(pos, self.lastPos)
        self.lastPos = pos
        if random.random() <= Config.IDLE_PARTICLE_CHANCE:
            return
        offset = MathLogic.VecAdd(Config.IDLE_PARTICLE_OFFSET,
                                  MathLogic.VecMul(MathLogic.RandVec(), Config.IDLE_PARTICLE_SPREAD))
        FxClient.SpawnParticle(Config.SOUL_FLAME, MathLogic.VecAdd(pos, offset), velocity, **Config.IDLE_PARTICLE_VARS)


@Listen(Events.AddEntityClientEvent)
def AddEntityClientEvent(args):
    if args["engineTypeStr"] == Config.COMET:
        _comets.add(args["id"])
    if args["engineTypeStr"] != Config.LICH:
        return
    flames = _IdleFlames(args["id"])
    if flames.lastPos is not None:
        FxClient.AddWorldEvent(Event(lambda: True, flames.Spawn, flames.IsRemoved))


@Listen(Events.LeftClickBeforeClientEvent)
def LeftClickBeforeClientEvent(args):
    """玩家按攻击键时视线 (眼睛起 5 格) 穿过彗星碰撞盒则通知服务端 (原作彗星可被玩家打中而引爆);
    基岩雪球 runtime 的投射物准星选不中 (实测). 经典触屏的点按攻击不走这个事件, 不处理."""
    if not _comets:
        return
    eyePos = compFactory.CreatePos(playerId).GetPos()
    rot = compFactory.CreateRot(playerId).GetRot()
    if eyePos is None or rot is None:
        return
    end = MathLogic.VecAdd(eyePos, MathLogic.VecMul(clientApi.GetDirFromRot(rot), Config.COMET_CREATIVE_REACH))
    for cometId in _comets:
        pos = compFactory.CreatePos(cometId).GetFootPos()
        if pos is not None and MathLogic.SegmentHitsBox(eyePos, end, MathLogic.BoxOffset(Config.COMET_BOX, pos)):
            Call("CometAttacked", cometId)
            return


@Listen(Events.RemoveEntityClientEvent)
def RemoveEntityClientEvent(args):
    _comets.discard(args["id"])


FxClient.RegisterStatusHandler(Config.LICH, _OnStatus)
