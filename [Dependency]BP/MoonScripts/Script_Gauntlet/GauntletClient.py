# -*- coding: utf-8 -*-
"""下界铁掌客户端 (原作 GauntletEntity 的 AnimationHolder, GauntletTextureProvider, GauntletClientEnergyShieldHandler,
GauntletClientLaserHandler, GauntletLaserRenderer, LaserParticleRenderer, GauntletBlindnessIndicatorParticles):
状态字节驱动动画控制器, 受伤贴图, 能量护盾 (转体拳), 激光光束与粒子, 致盲粒子.

控制器 (controller.animation.moon.gauntlet) 在序列号变化时切到对应动画, 播完接 idle (出拳接 punch_loop, 激光接
laser_eye_loop); 停止攻击 (6) 回 idle. 模型俯仰 (GauntletCodeAnimations) 由 gauntlet_code 动画按 Molang 计算.
受伤贴图: 原作 hurtTime > 0 (受伤后 10 tick) 用 gauntlet_hurt.png; 客户端 query.hurt_time 对它恒为 0 (实测),
改为生命下降时把 query.mod 受伤标记置 1, 10 tick 后清零, 渲染控制器按标记选贴图.
能量护盾: 服务端充能状态变化时下发 Config.ENERGY_EVENT; 透明度写入 query.mod 能量标记, 渲染控制器 gauntlet_energy 在其 > 0 时
叠加放大的红色模型 (加色, light_color_multiplier = 透明度). 原作其他同步数据变化也会把透明度清零 (缺陷), 这里只能感知生命变化.
激光光束: 原作守卫者式光束由实体渲染器逐帧画; 这里画在铁掌自身的附加模型 gauntlet_beam / gauntlet_beam_cap 上 (渲染控制器在
光束长度 > 0 时生效), 每帧把长度与世界方向写进 query.mod, 动画 gauntlet_beam 换算成骨骼的偏航, 俯仰, 自转与长度缩放.
光束随铁掌一起被视锥剔除 (模型 visible_bounds 放大到能容纳 30 格光束).
死亡 (GauntletOverlay): 服务端自管死亡并标记变种 1; 客户端实体的 pre_animation 据此计 variable.death_ticks 并按原作公式算出
variable.death_white, 主渲染控制器的 overlay_color 用它画白闪 (受伤标记期间与活着时交给引擎默认覆盖色)."""
import itertools
import random
import time

from ..QuModLibs.Client import *
from ..Config import Fx as FxConfig
from ..Config import Gauntlet as Config
from .. import clientUtil
from ..Script_Common import FxClient, MathLogic
from ..Script_Common.EventLogic import FrameLimiter, TimedEvent
from . import GauntletLogic

_RENDER_TICK = "GameRenderTickEvent"
_TICK_SECONDS = 0.05

# 全局递增, 保证每次收到状态时序列号都与控制器记下的不同
_animationSeq = itertools.count(1)
# 实体 -> 最近一次受伤的序号, 只有最后一次受伤的计时到期才清除标记
_hurtSeq = {}
_hurtCount = itertools.count(1)
# 实体 -> 护盾透明度 (> 0 才记录); 实体 -> 本次充能的标记 (结束或被新一次充能取代时失效)
_energyAlpha = {}
_energized = {}
# 实体 -> 正在画的光束 (_Laser)
_lasers = {}

_queryVariable = compFactory.CreateQueryVariable(levelId)
for _query in (Config.ANIMATION_QUERY, Config.ANIMATION_SEQ_QUERY, Config.HURT_QUERY, Config.ENERGY_QUERY,
               Config.BEAM_LEN_QUERY) + Config.BEAM_DIR_QUERIES:
    _queryVariable.Register(_query, 0.0)


def _OnStatus(entityId, status):
    if status == FxConfig.GAUNTLET_LASER:
        _StartLaserCharge(entityId)
    elif status == FxConfig.GAUNTLET_LASER_STOP:
        _StopLaser(entityId)
    elif status == FxConfig.GAUNTLET_BLINDNESS_ATTACK:
        _StartCastFlames(entityId)
    elif status == FxConfig.GAUNTLET_DEATH:
        # 自管死亡拦下了致死一击的生命变化, 客户端看不到掉血; 补上原作致死一击的受伤贴图与护盾清零.
        # 火花原作在 !isAlive 时即停, 引擎实体此时仍活着, 这里让本次充能失效
        _energized.pop(entityId, None)
        _OnHealthChanged(entityId)
        _ShowHurt(entityId)
    animation = Config.ANIMATIONS.get(status)
    if animation is None:
        return
    comp = compFactory.CreateQueryVariable(entityId)
    comp.Set(Config.ANIMATION_QUERY, float(animation))
    comp.Set(Config.ANIMATION_SEQ_QUERY, float(next(_animationSeq)))


def _EndHurt(entityId, seq):
    if _hurtSeq.get(entityId) == seq:
        del _hurtSeq[entityId]
        compFactory.CreateQueryVariable(entityId).Set(Config.HURT_QUERY, 0.0)


def _SetEnergyAlpha(entityId, alpha):
    if alpha > 0:
        _energyAlpha[entityId] = alpha
    else:
        _energyAlpha.pop(entityId, None)
    compFactory.CreateQueryVariable(entityId).Set(Config.ENERGY_QUERY, alpha)


def _OnEnergized(entityId, energized):
    """isEnergized 变化 (onTrackedDataSet): 变为充能时透明度 10 tick 内每 tick +0.1, 并每 tick 放 1 个火花直到不再充能;
    结束充能时透明度归零. 服务端最迟在转体拳张手时结束充能, 离开下发范围收不到结束通知时到点自行结束."""
    if not energized:
        _energized.pop(entityId, None)
        _SetEnergyAlpha(entityId, 0.0)
        return
    token = _energized[entityId] = object()

    def Inactive():
        return _energized.get(entityId) is not token or not GameComp.IsEntityAlive(entityId)

    FxClient.AddWorldEvent(TimedEvent(
        lambda: _SetEnergyAlpha(entityId, _energyAlpha.get(entityId, 0.0) + Config.ENERGY_ALPHA_STEP), 0,
        Config.ENERGY_FADE_TICKS, lambda: not GameComp.IsEntityAlive(entityId)))
    FxClient.AddWorldEvent(TimedEvent(lambda: _EnergyParticle(entityId), 0, Config.SWIRL_OPEN_HAND_DELAY, Inactive))
    FxClient.AddWorldEvent(TimedEvent(lambda: _OnEnergized(entityId, False), Config.SWIRL_OPEN_HAND_DELAY,
                                      shouldCancel=Inactive))


def _EnergyParticle(entityId):
    pos = compFactory.CreatePos(entityId).GetFootPos()
    rot = compFactory.CreateRot(entityId).GetRot()
    if pos is None or rot is None:
        return
    offset, velocity = GauntletLogic.EnergyParticle(GauntletLogic.LookDirection(rot[1], rot[0]),
                                                    MathLogic.RandRange(0, Config.ENERGY_PARTICLE_ANGLE))
    eyePos = (pos[0], pos[1] + Config.EYE_HEIGHT, pos[2])
    FxClient.SpawnParticle(Config.ENERGY_PARTICLE, MathLogic.VecAdd(eyePos, offset), velocity,
                           **Config.ENERGY_PARTICLE_VARS)


def _EyePos(entityId):
    pos = compFactory.CreatePos(entityId).GetFootPos()
    return None if pos is None else (pos[0], pos[1] + Config.EYE_HEIGHT, pos[2])


def _BoxCenter(entityId):
    pos = compFactory.CreatePos(entityId).GetFootPos()
    size = compFactory.CreateCollisionBox(entityId).GetSize()
    return None if pos is None or not size else (pos[0], pos[1] + size[1] * 0.5, pos[2])


# ---------- 激光 (GauntletClientLaserHandler, GauntletLaserRenderer, LaserParticleRenderer) ----------

class _Laser(object):
    """一只铁掌的光束: 目标, 每 tick 记录的 (目标碰撞盒中心, 上一 tick 的中心), 由最旧一条算出的 (新终点, 旧终点)."""

    def __init__(self, target):
        self.target = target
        self.ticks = 0
        self.history = []
        self.lastCenter = None
        self.ends = None
        self.tickTime = 0.0
        self.limiter = FrameLimiter(Config.LASER_PARTICLE_FPS)


def _OnLaserStart(entityId, target):
    """laserTarget 变为目标: 从空历史开始记录, 多于 1 条才画光束 (原作客户端在 laserTarget 为 0 时每 tick 清空历史)."""
    if not _lasers:
        clientUtil.AddGameTick(_LaserGameTick)
        ListenForEvent(_RENDER_TICK, None, _LaserRenderTick)
    _lasers[entityId] = _Laser(target)


def _StopLaser(entityId):
    if _lasers.pop(entityId, None) is None:
        return
    compFactory.CreateQueryVariable(entityId).Set(Config.BEAM_LEN_QUERY, 0.0)
    if not _lasers:
        clientUtil.RemoveGameTick(_LaserGameTick)
        UnListenForEvent(_RENDER_TICK, None, _LaserRenderTick)


def _LaserGameTick():
    for entityId, laser in _lasers.items():
        laser.ticks += 1
        if laser.ticks > Config.LASER_CLIENT_TIMEOUT or not GameComp.IsEntityAlive(entityId):
            _StopLaser(entityId)
        else:
            _UpdateLaser(entityId, laser)


def _UpdateLaser(entityId, laser):
    """每 tick 记录目标碰撞盒中心 (客户端找不到目标时清空); 多于 1 条时从当前眼睛射向最旧一条 (及其上一 tick 的位置),
    延长到 30 格, 碰到方块取命中点, 得到新旧两个终点."""
    center = _BoxCenter(laser.target)
    if center is None:
        del laser.history[:]
    else:
        laser.history.append((center, laser.lastCenter or center))
        del laser.history[:-Config.LASER_HISTORY_SIZE]
    laser.lastCenter = center
    eyePos = _EyePos(entityId)
    if len(laser.history) < 2 or eyePos is None:
        laser.ends = None
        compFactory.CreateQueryVariable(entityId).Set(Config.BEAM_LEN_QUERY, 0.0)
        return
    laser.ends = tuple(_BeamEnd(eyePos, aim) for aim in laser.history[0])
    laser.tickTime = time.time()


def _BeamEnd(eyePos, aim):
    end = GauntletLogic.ExtendLaser(eyePos, aim)
    return clientUtil.Raycast(eyePos, end) or end


def _LaserRenderTick(_=None):
    """每帧: 终点在旧终点与新终点之间按本 tick 已过的时间插值, 把光束长度与世界方向写给模型 (gauntlet_beam 动画按实体偏航换算);
    光束粒子限 20 帧/秒."""
    now = time.time()
    for entityId, laser in _lasers.items():
        eyePos = _EyePos(entityId)
        if laser.ends is None or eyePos is None:
            continue
        new, prev = laser.ends
        end = MathLogic.VecLerp(min(max((now - laser.tickTime) / _TICK_SECONDS, 0.0), 1.0), prev, new)
        beam = MathLogic.VecSub(end, eyePos)
        length = MathLogic.VecLength(beam)
        comp = compFactory.CreateQueryVariable(entityId)
        comp.Set(Config.BEAM_LEN_QUERY, length)
        if length > 0:
            for query, component in zip(Config.BEAM_DIR_QUERIES, beam):
                comp.Set(query, component / length)
        if laser.limiter.CanDoFrame():
            velocity = MathLogic.VecMul(MathLogic.VecNormalize(MathLogic.VecSub(new, prev)), Config.LASER_PARTICLE_SPEED)
            FxClient.SpawnParticle(Config.LASER_PARTICLE, MathLogic.VecAdd(eyePos, MathLogic.VecMul(beam, random.random())),
                                   velocity, **Config.LASER_PARTICLE_VARS)


def _StartLaserCharge(entityId):
    FxClient.AddWorldEvent(TimedEvent(lambda: _LaserChargeParticles(entityId), 0, Config.LASER_CHARGE_TICKS,
                                      lambda: not GameComp.IsEntityAlive(entityId)))


def _LaserChargeParticles(entityId):
    eyePos = _EyePos(entityId)
    rot = compFactory.CreateRot(entityId).GetRot()
    if eyePos is None or rot is None:
        return
    look = GauntletLogic.LookDirection(rot[1], rot[0])
    velocity = compFactory.CreateActorMotion(entityId).GetMotion() or MathLogic.ZERO
    for _ in xrange(Config.LASER_CHARGE_COUNT):
        offset, speed = GauntletLogic.LaserChargeParticle(look, MathLogic.RandRange(0, Config.LASER_CHARGE_ANGLE),
                                                          velocity)
        FxClient.SpawnParticle(Config.LASER_PARTICLE, MathLogic.VecAdd(eyePos, offset), speed,
                               **Config.LASER_PARTICLE_VARS)


# ---------- 致盲 (GauntletBlindnessIndicatorParticles) ----------

def _StartCastFlames(entityId):
    FxClient.AddWorldEvent(TimedEvent(lambda: _CastFlames(entityId), 0, Config.CAST_FLAME_TICKS,
                                      lambda: not GameComp.IsEntityAlive(entityId)))


def _CastFlames(entityId):
    eyePos = _EyePos(entityId)
    if eyePos is None:
        return
    for _ in xrange(Config.CAST_FLAME_COUNT):
        pos = MathLogic.VecAdd(eyePos, MathLogic.VecMul(MathLogic.VecNormalize(MathLogic.RandVec()),
                                                        Config.CAST_FLAME_RADIUS))
        velocity = MathLogic.VecAdd(MathLogic.VecMul(MathLogic.RandVec(), Config.CAST_FLAME_SPEED),
                                    Config.CAST_FLAME_RISE)
        FxClient.SpawnParticle(Config.CAST_FLAME, pos, velocity, **Config.CAST_FLAME_VARS)


def _OnBlindness(entityId, players):
    """GauntletBlindnessPacket: 每个被选中的玩家身边 21 个绕着转的眼睛, 发射器绑在玩家身上 (粒子跟随玩家)."""
    if not GameComp.IsEntityAlive(entityId):
        return
    for playerId in players:
        if not GameComp.IsEntityAlive(playerId):
            continue
        for i in xrange(Config.BLINDNESS_EYES):
            FxClient.SpawnBoundParticle(Config.BLINDNESS_EYE, playerId, (0.0, i * Config.BLINDNESS_EYE_STEP, 0.0),
                                        start_rot=MathLogic.RandRange(0, 360), radius=Config.BLINDNESS_EYE_RADIUS,
                                        rot_speed=Config.BLINDNESS_EYE_SPEED)


def _OnHealthChanged(entityId):
    """原作缺陷: 同步数据变化把护盾透明度清零, 粒子照旧."""
    if entityId in _energyAlpha:
        _SetEnergyAlpha(entityId, 0.0)


def _ShowHurt(entityId):
    """hurtTime 置 10: 受伤贴图 10 tick, 期间再受伤则重新计时."""
    seq = _hurtSeq[entityId] = next(_hurtCount)
    compFactory.CreateQueryVariable(entityId).Set(Config.HURT_QUERY, 1.0)
    FxClient.AddWorldEvent(TimedEvent(lambda: _EndHurt(entityId, seq), Config.HURT_TEXTURE_TICKS))


@Listen(Events.HealthChangeClientEvent)
def HealthChangeClientEvent(args):
    entityId = args["entityId"]
    if args["to"] != args["from"]:
        _OnHealthChanged(entityId)
    if args["to"] < args["from"] and compFactory.CreateEngineType(entityId).GetEngineTypeStr() == Config.IDENTIFIER:
        _ShowHurt(entityId)


FxClient.RegisterStatusHandler(Config.IDENTIFIER, _OnStatus)
FxClient.RegisterHandler(Config.ENERGY_EVENT, _OnEnergized)
FxClient.RegisterHandler(Config.LASER_EVENT, _OnLaserStart)
FxClient.RegisterHandler(FxConfig.GAUNTLET_BLINDNESS, _OnBlindness)
