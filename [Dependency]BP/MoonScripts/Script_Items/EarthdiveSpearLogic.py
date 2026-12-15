# -*- coding: utf-8 -*-
"""遁地尖矛纯逻辑 (WallTeleport.kt): 沿视线找墙, 再沿视线找墙后第一个两格高的空位; 方块判定由调用方传入."""
import math

from ..Config import Items as Config
from ..Script_Common import MathLogic


def _Floor(v):
    """BlockPos.ofFloored."""
    return tuple(int(math.floor(c)) for c in v)


def IsCharged(useTicks):
    """isCharged: 已使用 (按住) 的 tick 数 >= 10.

    :param int useTicks: 开始使用后经过的 tick 数
    :return: bool
    """
    return useTicks >= Config.SPEAR_CHARGE_TICKS


def TeleportStart(position, direction, isSolidBlock):
    """getTeleportStart: floor(position) 到 floor(position + direction * 3) 的 Bresenham 线上第一个实心方块.

    :param tuple position: 起点 (眼睛位置)
    :param tuple direction: 视线方向 (单位向量)
    :param isSolidBlock: isSolidBlock(方块坐标) -> bool, Java isSolidBlock
    :return: 方块坐标; 没有时为 None
    """
    end = _Floor(MathLogic.VecAdd(position, MathLogic.VecMul(direction, Config.SPEAR_START_RANGE)))
    for pos in MathLogic.GetBlocksInLine(_Floor(position), end):
        if isSolidBlock(pos):
            return pos
    return None


def TeleportEnd(start, direction, isAir, isUnbreakable):
    """getTeleportEnd: start 到 start + floor(direction * 20) 的 Bresenham 线上 (含 start) 第一个自身与上方都是空气的方块;
    先遇到不可破坏的方块 (硬度 < 0) 时失败.

    :param tuple start: 墙起点方块
    :param tuple direction: 视线方向
    :param isAir: isAir(方块坐标) -> bool
    :param isUnbreakable: isUnbreakable(方块坐标) -> bool
    :return: 方块坐标; 没有时为 None
    """
    end = MathLogic.VecAdd(start, _Floor(MathLogic.VecMul(direction, Config.SPEAR_END_RANGE)))
    for pos in MathLogic.GetBlocksInLine(start, end):
        if isAir(pos) and isAir((pos[0], pos[1] + 1, pos[2])):
            return pos
        if isUnbreakable(pos):
            return None
    return None


def FindTeleport(position, direction, isSolidBlock, isAir, isUnbreakable):
    """tryTeleport 的判定部分: 墙起点与落点都找到时返回落点.

    :return: 落点方块坐标; 失败为 None
    """
    start = TeleportStart(position, direction, isSolidBlock)
    if start is None:
        return None
    return TeleportEnd(start, direction, isAir, isUnbreakable)


def FindTeleportFromEye(eyePos, direction, isSolidBlock, isAir, isUnbreakable):
    """先从眼睛, 再从眼睛下方 1 格尝试 (onStoppedUsing / usageTick).

    :return: 落点方块坐标; 都失败为 None
    """
    for position in (eyePos, MathLogic.VecAdd(eyePos, Config.SPEAR_LOWER_OFFSET)):
        landing = FindTeleport(position, direction, isSolidBlock, isAir, isUnbreakable)
        if landing is not None:
            return landing
    return None


def LandingPos(blockPos):
    """teleportTo: 方块底部中心.

    :param tuple blockPos: 落点方块
    :return: 脚底位置
    """
    return MathLogic.VecAdd(blockPos, Config.SPEAR_LANDING_OFFSET)


def IndicatorParticle(eyePos, direction, randVec=MathLogic.RandVec):
    """spawnTeleportParticles 的位置与速度方向 (服务端粒子 count 0, speed 0.07, 由 FxServer 乘速度).

    :return: (位置, 速度方向)
    """
    pos = MathLogic.VecAdd(MathLogic.VecAdd(eyePos, MathLogic.VecMul(direction, Config.SPEAR_INDICATOR_FORWARD)),
                           randVec())
    target = MathLogic.VecAdd(eyePos, MathLogic.VecMul(direction, Config.SPEAR_INDICATOR_TARGET))
    return pos, MathLogic.VecSub(target, pos)
