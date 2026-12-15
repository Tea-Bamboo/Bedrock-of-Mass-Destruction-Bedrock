# -*- coding: utf-8 -*-
"""虚空百合花粉 (原作 VoidLilyBlockEntity.spawnVoidLilyParticles): 每 tick 1 个 pollen 粒子, 共 7~9 个,
沿缓存方向漂移 1.2~1.6 格并带正弦侧摆."""
from ..Config import Fx as FxConfig
from ..Config import VoidBlossom as Config
from ..Script_Common import FxClient, MathLogic
from ..Script_Common.EventLogic import TimedEvent


def _SpawnPollen(streakPos, direction, right, sinCurve, curveLength):
    pos = MathLogic.VecAdd(streakPos, MathLogic.VecMul(MathLogic.RandVec(), Config.POLLEN_JITTER))
    FxClient.SpawnParticle(Config.POLLEN_PARTICLE, pos, dir_x=direction[0], dir_y=direction[1], dir_z=direction[2],
                           right_x=right[0], right_z=right[2], curve_len=curveLength, sin_curve=sinCurve)


def _OnPollen(blockPos, direction):
    streakPos = MathLogic.VecAdd(MathLogic.VecAdd(blockPos, Config.POLLEN_OFFSET),
                                 MathLogic.VecMul(MathLogic.RandVec(), Config.POLLEN_SPREAD))
    right = MathLogic.VecNormalize(MathLogic.VecCross(direction, MathLogic.Y_AXIS))
    sinCurve = MathLogic.RandRangeFloat(*Config.POLLEN_SIN_CURVE) * MathLogic.RandSign()
    curveLength = MathLogic.RandRangeFloat(*Config.POLLEN_CURVE_LENGTH)
    amount = MathLogic.RandRange(*Config.POLLEN_AMOUNT)
    FxClient.AddWorldEvent(TimedEvent(lambda: _SpawnPollen(streakPos, direction, right, sinCurve, curveLength),
                                      0, amount))


FxClient.RegisterHandler(FxConfig.VOID_LILY_POLLEN, _OnPollen)
