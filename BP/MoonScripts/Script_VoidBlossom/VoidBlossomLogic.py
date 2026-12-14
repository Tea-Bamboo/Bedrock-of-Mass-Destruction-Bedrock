# -*- coding: utf-8 -*-
"""虚空之花的纯逻辑 (不依赖引擎, 可单测)."""
import math
import struct

from ..Config import Blocks as BlocksConfig
from ..Config import VoidBlossom as Config
from ..Script_Common import MathLogic

_FLOAT = struct.Struct("<f")


def _Columns(heights):
    """3x3 去掉中心列的 8 列, 每列 heights 各一格; 循环顺序 x 外层, z 中层, y 内层 (同原作)."""
    return [(x, y, z) for x in (-1, 0, 1) for z in (-1, 0, 1) for y in heights if x or z]


# 禁壁相对苔藓的 24 格, 剥落时检查的相对回复花的 24 格
VINE_WALL_OFFSETS = _Columns(Config.VINE_WALL_HEIGHTS)
VINE_DECAY_OFFSETS = _Columns(Config.VINE_DECAY_HEIGHTS)


def BlossomPositions(pos):
    """开花的 8 个苔藓位置 (BlossomAction.blossomPositions): 各方向归一化后 x 15 加 pos, 向下取整; 未打乱.

    :param tuple pos: Boss 脚底位置
    :return: list of int tuple
    """
    return [tuple(int(math.floor(c)) for c in MathLogic.VecAdd(
        pos, MathLogic.VecMul(MathLogic.VecNormalize(direction), Config.BLOSSOM_DISTANCE)))
        for direction in Config.BLOSSOM_DIRECTIONS]


def ProtectedBlossomCount(hpRatio):
    """出招时要用禁壁围住的花数: 血量比例 < 0.25 时 6, < 0.5 时 3, 否则 0.

    :param float hpRatio: 血量 / 最大血量
    :return: int
    """
    return next((count for index, count in Config.BLOSSOM_PROTECTED if hpRatio < Config.HP_MILESTONES[index]), 0)


def VineDecayDelay(dy):
    """禁壁剥落延迟 (VoidBlossomBlock.onBroken): (2 - dy) * 20 + range(0, 19), 上层先碎.

    :param int dy: 禁壁相对回复花的高度 (-1..1)
    :return: int, tick
    """
    return (Config.VINE_DECAY_TOP - dy) * Config.VINE_DECAY_LAYER_TICKS + MathLogic.RandRange(0, Config.VINE_DECAY_RANDOM)


def VineWallConnects(name, sideSolid):
    """禁壁 (PaneBlock) 是否连向相邻方块 (PaneBlock.connectsTo).

    :param str name: 相邻方块名
    :param bool sideSolid: 相邻方块朝向禁壁的面是否完整实心
    :return: bool
    """
    if name == Config.VINE_WALL or name in BlocksConfig.PANE_CONNECT or name.endswith(BlocksConfig.PANE_CONNECT_SUFFIXES):
        return True
    return (sideSolid and name not in BlocksConfig.CANNOT_CONNECT
            and not name.endswith(BlocksConfig.CANNOT_CONNECT_SUFFIXES))


def HealSpiralPoints(source, dest):
    """治疗粒子的螺旋 (VoidBlossomBlock.spawnHealParticle): source 到 dest 的 32 个等距点, 第 i 个加上
    半径 0.5, 法向为连线方向的 16 点圆上的第 i % 16 个点.

    :param tuple source: 回复花中心
    :param tuple dest: Boss 脚底 + 5
    :return: list
    """
    circle = MathLogic.CirclePoints(Config.HEAL_SPIRAL_RADIUS, Config.HEAL_SPIRAL_CIRCLE,
                                    MathLogic.VecNormalize(MathLogic.VecSub(dest, source)))
    return [MathLogic.VecAdd(point, circle[i % len(circle)])
            for i, point in enumerate(MathLogic.LinePoints(source, dest, Config.HEAL_SPIRAL_POINTS))]


def _F32(x):
    """舍入到 float32 (原作 Kotlin Float 运算每步都舍入)."""
    return _FLOAT.unpack(_FLOAT.pack(x))[0]


def _RoundHalfEven(x):
    """kotlin.math.round: 四舍六入, .5 取偶."""
    low = math.floor(x)
    diff = x - low
    if diff > 0.5 or (diff == 0.5 and low % 2 == 1):
        low += 1
    return int(low)


def DeathLightLevel(deathTime):
    """死亡第 deathTime tick 写入的光源等级 (LightBlockRemover): round((1 - ratioLerp(t, 0.5, 70, 0) * 0.7) * 15).
    按 Float 逐步舍入, 第 40 / 50 / 60 / 70 tick 恰为 .5, 取偶得 14 / 10 / 8 / 4.

    :param int deathTime: 1..70
    :return: int, 0..15
    """
    ratio = _F32(Config.DEATH_LIGHT_RATIO)
    current = _F32(min(1.0, max(0.0, _F32(float(deathTime) / Config.DEATH_TICKS))))
    lerp = _F32(_F32(max(0.0, _F32(current - ratio))) / _F32(1.0 - ratio))
    intercepted = _F32(lerp * _F32(Config.DEATH_LIGHT_DIM))
    return _RoundHalfEven(_F32(_F32(1.0 - intercepted) * 15))


def FallDirection(rot):
    """倒下方向 (rotationVecClient.planeProject(Y).rotateY(180f)): 朝向的水平分量 (长度 cos pitch) 再按 Vec3d.rotateY
    转 180 弧度 (原作缺陷, 约 233.25 度, 保留).

    :param tuple rot: 实体 (pitch, yaw), 度
    :return: 水平向量
    """
    pitch, yaw = math.radians(rot[0]), math.radians(rot[1])
    x = -math.sin(yaw) * math.cos(pitch)
    z = math.cos(yaw) * math.cos(pitch)
    cos, sin = math.cos(Config.FALL_ROTATION_RADIANS), math.sin(Config.FALL_ROTATION_RADIANS)
    return (x * cos + z * sin, 0.0, z * cos - x * sin)


def DeathScatterPos(origin, fallDirection, spread):
    """死亡经验 / 烟雾的位置: origin + randVec * spread + 倒下方向 * (RandDouble(6) + 6).

    :param tuple origin: 死亡时脚底 + (0, 2, 0)
    :param tuple fallDirection: FallDirection 的结果
    :param float spread: randVec 的倍数 (经验 2, 烟雾 5)
    :return: 位置
    """
    pos = MathLogic.VecAdd(origin, MathLogic.VecMul(MathLogic.RandVec(), spread))
    distance = MathLogic.RandDouble(Config.FALL_DISTANCE) + Config.FALL_DISTANCE
    return MathLogic.VecAdd(pos, MathLogic.VecMul(fallDirection, distance))


def DeathExperiencePerTick(total):
    """每次发放的经验 (expPerTick = (exp / 20f).toInt()).

    :param int total: 配置的经验总量
    :return: int
    """
    return int(_F32(total / _F32(Config.DEATH_EXPERIENCE_TICKS)))


def BladeTargets(eyePos, center, rotation):
    """叶刃一轮的目标点 (BladeAction.kt): 过 center, 垂直于 "center -> eyePos", 绕该方向转 rotation 度的直线上
    等距 BLADE_COUNT 个点, 两端距 center BLADE_HALF_LENGTH 格, 从 +angled 一端起.

    :param tuple eyePos: Boss 眼睛位置
    :param tuple center: 目标包围盒中心
    :param float rotation: 倾斜角 (度), 原作 randSign() * 20
    :return: list of 点
    """
    direction = MathLogic.VecSub(eyePos, center)
    left = MathLogic.VecNormalize(MathLogic.VecCross(direction, MathLogic.Y_AXIS))
    angled = MathLogic.RotateVector(left, direction, rotation)
    return MathLogic.LinePoints(MathLogic.VecAdd(center, MathLogic.VecMul(angled, Config.BLADE_HALF_LENGTH)),
                                MathLogic.VecAdd(center, MathLogic.VecMul(angled, -Config.BLADE_HALF_LENGTH)),
                                Config.BLADE_COUNT)
