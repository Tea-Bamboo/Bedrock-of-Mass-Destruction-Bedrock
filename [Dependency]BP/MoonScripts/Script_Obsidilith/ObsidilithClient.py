# -*- coding: utf-8 -*-
"""黑曜巨石柱客户端 (原作 ObsidilithEntity.handleStatus, ObsidilithBoneLight, ObsidilithEffectHandler):
攻击状态字节驱动 middle_runes 着色与蓄力粒子, 铁砧尾迹, 死亡与竞技场重置的圆环粒子."""
import random

from ..QuModLibs.Client import *
from ..Config import Fx as FxConfig
from ..Config import Obsidilith as Config
from ..Script_Common import FxClient, MathLogic
from ..Script_Common.EventLogic import TimedEvent

_ATTACK_STATUSES = frozenset((
    FxConfig.OBSIDILITH_BURST,
    FxConfig.OBSIDILITH_WAVE,
    FxConfig.OBSIDILITH_SPIKE,
    FxConfig.OBSIDILITH_ANVIL,
    FxConfig.OBSIDILITH_PILLAR_DEFENSE,
))

_PILLAR_RING = MathLogic.CirclePoints(Config.DEATH_PILLAR_PARTICLE_RADIUS, Config.DEATH_PILLAR_PARTICLE_POINTS, MathLogic.Y_AXIS)

compFactory.CreateQueryVariable(levelId).Register(Config.CURRENT_ATTACK_QUERY, 0.0)


def _SetCurrentAttack(entityId, status):
    compFactory.CreateQueryVariable(entityId).Set(Config.CURRENT_ATTACK_QUERY, float(status))


def _BurstEffect(entityId, pos):
    """51 个橙色符文, 散布在眼睛周围半径 3 的球面上, 初速沿绕 y 轴的切线."""
    eyePos = (pos[0], pos[1] + Config.EYE_HEIGHT, pos[2])
    for _ in xrange(Config.CHARGE_PARTICLES):
        offset = MathLogic.VecMul(MathLogic.VecNormalize(MathLogic.RandVec()), Config.CHARGE_RADIUS)
        # (eyePos - 粒子位置) x Y * 0.1
        vel = MathLogic.VecMul(MathLogic.VecCross(MathLogic.VecMul(offset, -1.0), MathLogic.Y_AXIS), Config.CHARGE_SPEED)
        FxClient.SpawnParticle("enchant", MathLogic.VecAdd(eyePos, offset), vel, color0=Config.ORANGE,
                               color1=Config.ORANGE, color_var=Config.CHARGE_COLOR_VAR)


def _SpiralEffect(pos, color, spin, getOffsetY, getRise):
    """51 个符文, 在 pos 周围半径 3 的水平圆上, 每 tick 速度按位置重算, 绕 Boss 螺旋外扩上升."""
    for _ in xrange(Config.CHARGE_PARTICLES):
        offset = MathLogic.VecMul(MathLogic.VecNormalize(MathLogic.PlaneProject(MathLogic.RandVec(), MathLogic.Y_AXIS)),
                                  Config.CHARGE_RADIUS)
        FxClient.SpawnParticle("enchant_spiral", pos, off_x=offset[0], off_y=getOffsetY(), off_z=offset[2], spin=spin,
                               rise=getRise(), color0=color, color1=color, color_var=Config.CHARGE_COLOR_VAR)


def _WaveEffect(entityId, pos):
    """红色, 脚底周围 (高 0..1), 逆转螺旋."""
    _SpiralEffect(pos, Config.RED, 1, random.random, lambda: random.random() * Config.CHARGE_SPEED)


def _SpikeEffect(entityId, pos):
    """冰蓝, 同火浪但旋转方向相反."""
    _SpiralEffect(pos, Config.COMET_BLUE, -1, random.random, lambda: random.random() * Config.CHARGE_SPEED)


def _AnvilEffect(entityId, pos):
    """紫色, 眼高的水平圆, 固定上升速度; 之后 80 tick 每 tick 一个跟随 Boss 速度的尾迹粒子."""
    eyePos = (pos[0], pos[1] + Config.EYE_HEIGHT, pos[2])
    _SpiralEffect(eyePos, Config.ENDER_PURPLE, -1, lambda: 0.0, lambda: Config.ANVIL_CHARGE_RISE)
    FxClient.AddWorldEvent(TimedEvent(lambda: _AnvilTrail(entityId), 0, Config.ANVIL_TRAIL_TICKS,
                                      lambda: not GameComp.IsEntityAlive(entityId)))


def _AnvilTrail(entityId):
    pos = compFactory.CreatePos(entityId).GetFootPos()
    motion = compFactory.CreateActorMotion(entityId).GetMotion()
    if pos is None or motion is None:
        return
    FxClient.SpawnParticle(Config.ANVIL_TRAIL,
                           MathLogic.VecAdd(pos, MathLogic.VecMul(MathLogic.RandVec(), Config.ANVIL_TRAIL_SPREAD)),
                           MathLogic.VecMul(motion, Config.ANVIL_TRAIL_VELOCITY_SCALE))


_CHARGE_EFFECTS = {
    FxConfig.OBSIDILITH_BURST: _BurstEffect,
    FxConfig.OBSIDILITH_WAVE: _WaveEffect,
    FxConfig.OBSIDILITH_SPIKE: _SpikeEffect,
    FxConfig.OBSIDILITH_ANVIL: _AnvilEffect,
}


def _PillarParticles(center):
    """死亡 / 竞技场重置的圆环 (spawnPillarParticles): 第 i 层与柱子同步, 在 center 上方 i 格画一圈."""
    for i in xrange(Config.DEATH_PILLAR_TOP_LAYER + 1):
        layer = (center[0], center[1] + i, center[2])
        FxClient.AddWorldEvent(TimedEvent(lambda layer=layer: _SpawnRing(layer), i * Config.DEATH_PILLAR_LAYER_TICKS))


def _SpawnRing(center):
    for point in _PILLAR_RING:
        FxClient.SpawnParticle(Config.DEATH_PILLAR_PARTICLE, MathLogic.VecAdd(center, point))


def _OnStatus(entityId, status):
    if status not in _ATTACK_STATUSES:
        return
    effect = _CHARGE_EFFECTS.get(status)
    pos = compFactory.CreatePos(entityId).GetFootPos()
    if effect is not None and pos is not None:
        effect(entityId, pos)
    _SetCurrentAttack(entityId, status)
    # 每次都排一个独立的归零事件, 同原作: 40 tick 内再收到状态时由前一个事件先归零
    FxClient.AddWorldEvent(TimedEvent(lambda: _SetCurrentAttack(entityId, 0), Config.CURRENT_ATTACK_RESET_TICKS))


FxClient.RegisterStatusHandler(Config.IDENTIFIER, _OnStatus)
FxClient.RegisterHandler(FxConfig.OBSIDILITH_REVIVE, _PillarParticles)
