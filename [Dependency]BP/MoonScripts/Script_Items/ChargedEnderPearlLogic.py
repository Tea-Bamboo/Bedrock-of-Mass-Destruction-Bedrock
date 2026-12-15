# -*- coding: utf-8 -*-
"""充能末影珍珠纯逻辑 (ChargedEnderPearlItem / ChargedEnderPearlEntity): 投掷速度, 击退范围判定 (含原作 || 缺陷)."""
import math
import random

from ..Config import Items as Config
from ..Script_Common import MathLogic


def _Triangular(deviation):
    """Random.nextTriangular(0, deviation)."""
    return deviation * (random.random() - random.random())


def ThrowVelocity(pitch, yaw, speed=Config.PEARL_SPEED, divergence=Config.PEARL_DIVERGENCE, triangular=_Triangular):
    """ProjectileEntity.setVelocity(shooter, pitch, yaw, 0, speed, divergence) 不含主人速度:
    normalize(视线) + 各轴 nextTriangular(0, 0.0172275 * divergence), 再乘 speed.

    :param float pitch: 俯仰 (度, 正值低头)
    :param float yaw: 偏航 (度)
    :return: 速度, 格/tick
    """
    p = math.radians(pitch)
    y = math.radians(yaw)
    direction = MathLogic.VecNormalize((-math.sin(y) * math.cos(p), -math.sin(p), math.cos(y) * math.cos(p)))
    spread = 0.0172275 * divergence
    direction = MathLogic.VecAdd(direction, (triangular(spread), triangular(spread), triangular(spread)))
    return MathLogic.VecMul(direction, speed)


def QueryBox(pos, radius=Config.PEARL_RADIUS, impactHeight=Config.PEARL_IMPACT_HEIGHT):
    """Box(pos, pos).expand(radius * 2, impactHeight * 2, radius * 2).

    :return: 盒体 (minX, minY, minZ, maxX, maxY, maxZ)
    """
    return (pos[0] - radius * 2, pos[1] - impactHeight * 2, pos[2] - radius * 2,
            pos[0] + radius * 2, pos[1] + impactHeight * 2, pos[2] + radius * 2)


def _BoxContains(box, point):
    """Box.contains: min <= p < max."""
    return all(box[i] <= point[i] < box[i + 3] for i in xrange(3))


def IsInXzDistance(entityPos, entityBox, pearlPos, radius=Config.PEARL_RADIUS):
    """isInXzDistance: 实体位置的水平投影在半径内; 否则半径圆上朝向实体的点 (高度为珍珠高度) 在实体碰撞盒 (上下各扩 10) 内.

    :param tuple entityPos: 实体脚底位置
    :param tuple entityBox: 实体碰撞盒
    :param tuple pearlPos: 珍珠位置
    :return: bool
    """
    line = (entityPos[0] - pearlPos[0], 0.0, entityPos[2] - pearlPos[2])
    if MathLogic.VecLengthSq(line) < radius * radius:
        return True
    point = MathLogic.VecAdd(MathLogic.VecMul(MathLogic.VecNormalize(line), radius), pearlPos)
    expanded = (entityBox[0], entityBox[1] - 10.0, entityBox[2], entityBox[3], entityBox[4] + 10.0, entityBox[5])
    return _BoxContains(expanded, point)


def IsInYDistance(entityBox, pearlPos, impactHeight=Config.PEARL_IMPACT_HEIGHT):
    """isInYDistance: maxY > 珍珠 y - 1 || minY < 珍珠 y + 3. 原作用 ||, 几乎恒真 (缺陷保留).

    :return: bool
    """
    return entityBox[4] > pearlPos[1] - 1 or entityBox[1] < pearlPos[1] + impactHeight


def ShouldKnockback(entityPos, entityBox, pearlPos):
    """击退对象的范围判定 (isInXzDistance && isInYDistance); 先由 QueryBox 查询盒粗筛."""
    return IsInXzDistance(entityPos, entityBox, pearlPos) and IsInYDistance(entityBox, pearlPos)


def FluffOrbits(count=Config.PEARL_FLUFF_COUNT):
    """spawnTeleportParticles 的旋转雾气参数: 第 i 个 (高度 i / 15, 起始角 nextInt(360), 半径 range(2, 3), 每 tick range(3, 4) 度).

    :return: list of (高度, 起始角, 半径, 转速)
    """
    return [(i * Config.PEARL_FLUFF_HEIGHT_STEP, MathLogic.RandRange(0, 360),
             MathLogic.RandRangeFloat(*Config.PEARL_FLUFF_RADIUS), MathLogic.RandRangeFloat(*Config.PEARL_FLUFF_SPEED))
            for i in xrange(count)]


def RodPositions(pos):
    """spawnVerticalRods: 4 层圆环, 第 y 层 30 - 3y 个点, 高度 y + range(0, 1).

    :param tuple pos: 落点
    :return: list of 位置
    """
    positions = []
    for layer in xrange(Config.PEARL_ROD_LAYERS):
        points = Config.PEARL_ROD_POINTS - layer * Config.PEARL_ROD_POINTS_PER_LAYER
        for point in MathLogic.CirclePoints(Config.PEARL_RADIUS, points, MathLogic.Y_AXIS):
            positions.append(MathLogic.VecAdd(MathLogic.VecAdd(pos, point),
                                              (0.0, layer + MathLogic.RandRangeFloat(0.0, 1.0), 0.0)))
    return positions
