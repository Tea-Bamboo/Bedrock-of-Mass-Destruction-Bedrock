# -*- coding: utf-8 -*-
"""硫磺花蜜纯逻辑 (BrimstoneNectarItemEffects): 使用粒子的光杆位置与朝向, 旋转粒子参数."""
from ..Config import Items as Config
from ..Script_Common import MathLogic


def RodParticles(pos):
    """spawnHorizontalRods: 半径 1, 2, 3 的圆环各 半径 * 6 个点, 每点水平抖动 [-0.5, 0.5),
    面片朝向 -directionToYaw(偏移) + 90 度.

    :param tuple pos: 玩家位置 (脚底)
    :return: list of (位置, 朝向角度)
    """
    center = MathLogic.VecAdd(pos, (0.0, Config.BRIMSTONE_ROD_HEIGHT, 0.0))
    jitter = Config.BRIMSTONE_ROD_JITTER
    rods = []
    for radius in Config.BRIMSTONE_ROD_RADII:
        for point in MathLogic.CirclePoints(float(radius), radius * Config.BRIMSTONE_ROD_POINTS_PER_RADIUS,
                                            MathLogic.Y_AXIS):
            offset = MathLogic.VecAdd(point, (MathLogic.RandRangeFloat(-jitter, jitter), 0.0,
                                              MathLogic.RandRangeFloat(-jitter, jitter)))
            rods.append((MathLogic.VecAdd(center, offset),
                         -MathLogic.DirectionToYaw(offset) + Config.BRIMSTONE_ROD_YAW_OFFSET))
    return rods


def OrbitParticles(pos):
    """两组各 31 个 spawnRotatingParticles: 发射点高 range(0, 1.5), 起始角 nextInt(360), 半径与转速按组的范围.

    :param tuple pos: 玩家位置 (脚底)
    :return: list of (发射点, 起始角, 半径, 每 tick 转速 (度), 粒子变量)
    """
    orbits = []
    for radiusRange, speedRange, vars in Config.BRIMSTONE_ORBITS:
        for _ in xrange(Config.BRIMSTONE_ORBIT_COUNT):
            emitter = MathLogic.VecAdd(pos, (0.0, MathLogic.RandRangeFloat(*Config.BRIMSTONE_ORBIT_HEIGHT), 0.0))
            orbits.append((emitter, MathLogic.RandRange(0, 360), MathLogic.RandRangeFloat(*radiusRange),
                           MathLogic.RandRangeFloat(*speedRange), vars))
    return orbits
