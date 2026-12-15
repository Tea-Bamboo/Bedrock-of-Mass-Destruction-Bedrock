# -*- coding: utf-8 -*-
"""虚空之花客户端 (原作 VoidBlossomEntity 的 AnimationHolder, VoidBlossomClientSpikeHandler, ClientSporeEffectHandler,
ClientDeathEffectHandler, SporeBallProjectile.handleStatus, VoidBlossomStructureRepair.handleVoidBlossomRevivePacket):
状态字节驱动动画控制器, 地刺与刺浪的立体尖刺, 孢子蓄力粒子, 孢子球落地旋涡, 死亡烟雾, 洞窟复活特效.

控制器 (controller.animation.moon.void_blossom) 在序号变化时切到对应动画, 播完接 idle; 停止状态回 idle;
spawn 是初始状态 (客户端每次创建实体都播, 同原作); death 由死亡标记变种 (自管死亡, 引擎里仍活着) 触发,
渲染控制器按同一标记去掉受击红色并渐暗 (VoidBlossomBoneLight, NoRedOnDeathOverlay).
孢子球与花瓣刃的模型, 轨迹粒子, 落地放大变白都在资源包里 (spore_ball / petal_blade 的客户端实体与动画控制器)."""
import itertools
import time

from ..QuModLibs.Client import *
from ..Config import Fx as FxConfig
from ..Config import VoidBlossom as Config
from ..Script_Common import FxClient, MathLogic
from ..Script_Common.EventLogic import TimedEvent
from . import VoidBlossomLogic

_ANIMATION_STATUSES = frozenset((
    FxConfig.VOID_BLOSSOM_SPIKE,
    FxConfig.VOID_BLOSSOM_SPIKE_WAVE,
    FxConfig.VOID_BLOSSOM_STOP_ATTACK,
    FxConfig.VOID_BLOSSOM_SPORE,
    FxConfig.VOID_BLOSSOM_BLADE,
    FxConfig.VOID_BLOSSOM_BLOSSOM,
))
# 全局递增, 保证每次收到状态时序号都与控制器记下的不同
_animationSeq = itertools.count(1)
_SWIRL_POINTS = MathLogic.CirclePoints(Config.SPORE_SWIRL_RADIUS, Config.SPORE_SWIRL_COUNT, MathLogic.Y_AXIS)
_REVIVE_INDICATOR_POINTS = MathLogic.BuildBlockCircle(Config.REVIVE_INDICATOR_RADIUS)

_queryVariable = compFactory.CreateQueryVariable(levelId)
_queryVariable.Register(Config.ANIMATION_QUERY, 0.0)
_queryVariable.Register(Config.ANIMATION_SEQ_QUERY, 0.0)


def _OnStatus(entityId, status):
    if status == FxConfig.VOID_BLOSSOM_DEATH:
        _DeathEffect(entityId)
    elif status == FxConfig.VOID_BLOSSOM_DEATH_PARTICLES:
        _DeathParticles(entityId)
    if status not in _ANIMATION_STATUSES:
        return
    comp = compFactory.CreateQueryVariable(entityId)
    comp.Set(Config.ANIMATION_QUERY, float(status))
    comp.Set(Config.ANIMATION_SEQ_QUERY, float(next(_animationSeq)))
    if status == FxConfig.VOID_BLOSSOM_SPORE:
        FxClient.AddWorldEvent(TimedEvent(lambda: _SporeChargeParticle(entityId), Config.SPORE_CHARGE_DELAY,
                                          Config.SPORE_CHARGE_TICKS))


def _SporeChargeParticle(entityId):
    pos = compFactory.CreatePos(entityId).GetFootPos()
    rot = compFactory.CreateRot(entityId).GetRot()
    if pos is None or rot is None:
        return
    eyePos = (pos[0], pos[1] + Config.EYE_HEIGHT, pos[2])
    back = MathLogic.VecMul(clientApi.GetDirFromRot(rot), Config.SPORE_CHARGE_BACK)
    spread = MathLogic.VecMul(MathLogic.RandVec(), Config.SPORE_CHARGE_SPREAD)
    FxClient.SpawnParticle(Config.SPORE_CHARGE_PARTICLE, MathLogic.VecSub(MathLogic.VecAdd(eyePos, spread), back),
                           Config.SPORE_CHARGE_VELOCITY, **Config.SPORE_CHARGE_VARS)


def _DeathEffect(entityId):
    """死亡烟雾 (ClientDeathEffectHandler): 第 31..70 tick 每 tick 1 个深灰 fluff, 在倒下方向 0..12 格处散开上飘."""
    pos = compFactory.CreatePos(entityId).GetFootPos()
    rot = compFactory.CreateRot(entityId).GetRot()
    if pos is None or rot is None:
        return
    origin = MathLogic.VecAdd(pos, Config.DEATH_ORIGIN_OFFSET)
    fallDirection = VoidBlossomLogic.FallDirection(rot)

    def spawn():
        vel = MathLogic.VecMul(MathLogic.VecAdd(MathLogic.RandVec(), MathLogic.Y_AXIS), Config.DEATH_FLUFF_SPEED)
        FxClient.SpawnParticle(Config.DEATH_FLUFF,
                               VoidBlossomLogic.DeathScatterPos(origin, fallDirection, Config.DEATH_FLUFF_SPREAD), vel,
                               **Config.DEATH_FLUFF_VARS)

    FxClient.AddWorldEvent(TimedEvent(spawn, Config.DEATH_FLUFF_DELAY, Config.DEATH_TICKS - Config.DEATH_FLUFF_DELAY))


def _DeathParticles(entityId):
    """移除实体时的原版死亡烟雾 (addDeathParticles), 范围按原作包围盒."""
    pos = compFactory.CreatePos(entityId).GetFootPos()
    if pos is not None:
        FxClient.SpawnParticle(Config.DEATH_PARTICLES, pos, **Config.DEATH_PARTICLES_AABB)


def _OnRevive(center):
    """洞窟复活特效 (handleVoidBlossomRevivePacket): 50 tick 内每 tick 一个绕中心旋转的紫色火花, 另铺一圈地刺预警."""
    FxClient.AddWorldEvent(TimedEvent(lambda: _ReviveSparkle(center), 0, Config.REVIVE_SPARKLE_TICKS))
    base = MathLogic.VecAdd(center, Config.REVIVE_INDICATOR_OFFSET)
    for point in _REVIVE_INDICATOR_POINTS:
        FxClient.SpawnParticle(Config.REVIVE_INDICATOR, MathLogic.VecAdd(base, point), **Config.REVIVE_INDICATOR_VARS)


def _ReviveSparkle(center):
    """spawnRotatingParticles: 起始角 nextInt(360) 度, 半径 range(1, 2), 每 tick range(3, 4) 度."""
    height = MathLogic.RandRangeFloat(*Config.REVIVE_SPARKLE_HEIGHT)
    FxClient.SpawnParticle(Config.REVIVE_SPARKLE, (center[0], center[1] + height, center[2]),
                           start_rot=MathLogic.RandRange(0, 360),
                           radius=MathLogic.RandRangeFloat(*Config.REVIVE_SPARKLE_RADIUS),
                           rot_speed=MathLogic.RandRangeFloat(*Config.REVIVE_SPARKLE_SPEED))


def _OnSporeBallStatus(entityId, status):
    if status != FxConfig.SPORE_BALL_LAND:
        return
    pos = compFactory.CreatePos(entityId).GetFootPos()
    if pos is None:
        return
    for point in _SWIRL_POINTS:
        FxClient.SpawnParticle(Config.SPORE_SWIRL, MathLogic.VecAdd(pos, point),
                               MathLogic.VecMul(point, Config.SPORE_SWIRL_SPEED))


def _OnSpikes(coords):
    """一批尖刺 (VoidBlossomSpikesPacket): coords 为地面方块坐标展平序列, 只生成离本地玩家 32 格内的.
    离本地玩家 SPIKE_FULL_DETAIL_RADIUS 格外的只画一片面片, 也不放火花; 整批按 SPIKES_PER_FRAME 拆到连续几个渲染帧,
    晚生成的补上已过去的时间 (粒子变量 age_offset), 钻出与换帧的进度与当帧生成的一致."""
    playerPos = compFactory.CreatePos(playerId).GetFootPos()
    grounds = FxClient.NearbyPositions(coords)
    if not grounds:
        return
    radiusSq = Config.SPIKE_FULL_DETAIL_RADIUS * Config.SPIKE_FULL_DETAIL_RADIUS
    spikes = [(pos, MathLogic.VecDistanceSq(pos, playerPos) < radiusSq) for pos in grounds]
    start = time.time()
    FxClient.RunOverFrames([lambda chunk=chunk, late=i > 0: _SpawnSpikes(chunk, start if late else None)
                            for i, chunk in enumerate(_Chunks(spikes))])
    near = [pos for pos, full in spikes if full]
    if near:
        FxClient.AddWorldEvent(TimedEvent(lambda: _SpikeSparkles(near), Config.SPIKE_SPARKLE_DELAY))


def _Chunks(items):
    size = Config.SPIKES_PER_FRAME
    return [items[i:i + size] for i in xrange(0, len(items), size)]


def _SpawnSpikes(spikes, start):
    """:param start: 这批尖刺收到时的 time.time(); None 为当帧生成, 不补时间"""
    extra = {} if start is None else {"age_offset": time.time() - start}
    for (x, y, z), full in spikes:
        height = Config.SPIKE_HEIGHT + MathLogic.RandDouble(Config.SPIKE_HEIGHT_VAR)
        dx, dy, dz = MathLogic.VecNormalize(MathLogic.VecAdd(MathLogic.RandVec(), (0.0, height, 0.0)))
        items = FxClient.VarItems(dir_x=dx, dir_y=dy, dir_z=dz, height=height, **extra)
        pos = (x + 0.5, y + 0.5, z + 0.5)
        for particle in Config.SPIKE_PARTICLES if full else Config.SPIKE_PARTICLES[:1]:
            FxClient.EmitParticle(particle, pos, items)


def _SpikeSparkles(grounds):
    FxClient.RunOverFrames([lambda chunk=chunk: _SpawnSparkles(chunk) for chunk in _Chunks(grounds)])


def _SpawnSparkles(grounds):
    for pos in grounds:
        rise = Config.SPIKE_SPARKLE_HEIGHT + MathLogic.RandDouble(Config.SPIKE_SPARKLE_HEIGHT_VAR)
        offset = MathLogic.VecAdd(MathLogic.RandVec(), (0.0, rise, 0.0))
        FxClient.EmitParticle(Config.SPIKE_SPARKLE, MathLogic.VecAdd(pos, offset), ())


FxClient.RegisterStatusHandler(Config.IDENTIFIER, _OnStatus)
FxClient.RegisterStatusHandler(Config.SPORE_BALL, _OnSporeBallStatus)
FxClient.RegisterHandler(FxConfig.VOID_BLOSSOM_SPIKES, _OnSpikes)
FxClient.RegisterHandler(FxConfig.VOID_BLOSSOM_REVIVE, _OnRevive)
