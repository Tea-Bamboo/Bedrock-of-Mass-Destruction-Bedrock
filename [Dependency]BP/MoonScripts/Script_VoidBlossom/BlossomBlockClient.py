# -*- coding: utf-8 -*-
"""回复花的客户端粒子 (原作 VoidBlossomBlock 的 handleVoidBlossomPlace, handleVoidBlossomHeal, onBreak):
放置时的花瓣, 治疗时飞向 Boss 的螺旋与花上的蓄力粒子, 本地玩家破坏时的线条粒子."""
from ..QuModLibs.Client import *
from ..Config import Fx as FxConfig
from ..Config import VoidBlossom as Config
from ..Script_Common import FxClient, MathLogic
from ..Script_Common.EventLogic import TimedEvent
from . import VoidBlossomLogic

_BLOCK_CENTER = (0.5, 0.5, 0.5)


def _SpawnRising(name, center, speedRange):
    """方块中心 + 水平随机方向 * 0.5 处, 向上初速 range(speedRange) (randVec().planeProject(Y).normalize())."""
    offset = MathLogic.VecNormalize(MathLogic.PlaneProject(MathLogic.RandVec(), MathLogic.Y_AXIS))
    FxClient.SpawnParticle(name, MathLogic.VecAdd(center, MathLogic.VecMul(offset, Config.BLOSSOM_PARTICLE_RADIUS)),
                           (0.0, MathLogic.RandRangeFloat(*speedRange), 0.0))


def _OnPlace(center):
    for _ in xrange(Config.BLOSSOM_PLACE_COUNT):
        _SpawnRising(Config.BLOSSOM_PLACE_PARTICLE, center, Config.BLOSSOM_PLACE_SPEED)


def _SpawnHealParticle(pos):
    FxClient.SpawnParticle(Config.HEAL_PARTICLE, pos, **Config.HEAL_PARTICLE_VARS)


def _OnHeal(source, dest):
    points = iter(VoidBlossomLogic.HealSpiralPoints(source, dest))

    def spiralStep():
        _SpawnHealParticle(next(points))
        _SpawnHealParticle(next(points))

    FxClient.AddWorldEvent(TimedEvent(spiralStep, 0, Config.HEAL_SPIRAL_POINTS // 2))
    chargePos = MathLogic.VecAdd(source, Config.HEAL_CHARGE_OFFSET)
    FxClient.AddWorldEvent(TimedEvent(
        lambda: _SpawnHealParticle(MathLogic.VecAdd(chargePos, MathLogic.VecMul(MathLogic.RandVec(),
                                                                                Config.HEAL_CHARGE_SPREAD))),
        Config.HEAL_CHARGE_DELAY, Config.HEAL_CHARGE_TICKS))


@Listen(Events.PlayerTryDestroyBlockClientEvent)
def PlayerTryDestroyBlockClientEvent(args):
    if args["blockName"] != Config.HEAL_BLOSSOM:
        return
    center = MathLogic.VecAdd((args["x"], args["y"], args["z"]), _BLOCK_CENTER)
    for _ in xrange(Config.BLOSSOM_BREAK_COUNT):
        _SpawnRising(Config.BLOSSOM_BREAK_PARTICLE, center, Config.BLOSSOM_BREAK_SPEED)


FxClient.RegisterHandler(FxConfig.VOID_BLOSSOM_PLACE, _OnPlace)
FxClient.RegisterHandler(FxConfig.VOID_BLOSSOM_HEAL, _OnHeal)
