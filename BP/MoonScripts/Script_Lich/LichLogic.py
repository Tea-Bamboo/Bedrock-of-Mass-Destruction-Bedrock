# -*- coding: utf-8 -*-
"""灵魂之星, 巫妖召唤与巫妖本体的纯逻辑 (不依赖引擎, 可单测): 指路目标点, 飞行积分, 祭坛中心, 永夜时间, 霜星发射点, 传送权重,
暴走坠星 / 暴走霜星的发射偏移, 暴走召唤的延迟."""
import math

from ..Config import Lich as Config
from ..Script_Common import MathLogic
from ..Script_Worldgen import WorldgenLogic

# SoulStarEntity.initTargetPos: 朝结构方向 12 格, 上方 8 格
_TARGET_DISTANCE = 12.0
_TARGET_HEIGHT = 8.0
# SoulStarEntity.tick
_SPEED_LERP = 0.0025
_VERTICAL_LERP = 0.014999999664723873
_ARRIVE_DISTANCE = 1.0
_ARRIVE_DAMPING = 0.8


def SoulStarTarget(pos, structurePos):
    """指路目标点 (SoulStarEntity.initTargetPos).

    :param tuple pos: 飞行实体生成位置
    :param tuple structurePos: Locate 返回的结构位置 (只用 x, z)
    :return: 目标点; 水平重合时取 pos 的水平位置 (原作为 NaN, 永不抵达)
    """
    f = structurePos[0] - pos[0]
    g = structurePos[2] - pos[2]
    h = math.hypot(f, g)
    if h == 0:
        return (pos[0], pos[1] + _TARGET_HEIGHT, pos[2])
    return (pos[0] + f / h * _TARGET_DISTANCE, pos[1] + _TARGET_HEIGHT, pos[2] + g / h * _TARGET_DISTANCE)


def SoulStarStep(pos, vel, target):
    """飞行一 tick (SoulStarEntity.tick 的服务端分支).

    :param tuple pos: 当前位置
    :param tuple vel: 当前速度 (初始为 0)
    :param tuple target: SoulStarTarget 的结果
    :return: (下一位置, 下一速度, 是否抵达); 抵达时原作在当前位置 (不是下一位置) 掉出物品并移除实体
    """
    nextPos = (pos[0] + vel[0], pos[1] + vel[1], pos[2] + vel[2])
    g = math.hypot(vel[0], vel[2])
    xd = target[0] - nextPos[0]
    zd = target[2] - nextPos[2]
    distance = math.hypot(xd, zd)
    k = math.atan2(zd, xd)
    speed = g + (distance - g) * _SPEED_LERP
    vy = vel[1]
    arrived = distance < _ARRIVE_DISTANCE
    if arrived:
        speed *= _ARRIVE_DAMPING
        vy *= _ARRIVE_DAMPING
    n = 1 if pos[1] < target[1] else -1
    return nextPos, (math.cos(k) * speed, vy + (n - vy) * _VERTICAL_LERP, math.sin(k) * speed), arrived


def AltarCenter(box, chestsInColumn, depth=16, search=2):
    """巫妖塔祭坛中心 (LichStructureRepair.altarCenter).

    :param tuple box: 结构包围盒
    :param chestsInColumn: chestsInColumn(x, z) -> 该列 minY..maxY 的箱子数
    :param int depth: 包围盒中心向下的格数
    :param int search: 中心 ±search 的方形范围内选列
    :return: 方块坐标; 箱子数并列时取 x 外层, z 内层遍历的第一个
    """
    cx, cy, cz = WorldgenLogic.BoxCenter(box)
    best = None
    bestCount = -1
    for x in xrange(cx - search, cx + search + 1):
        for z in xrange(cz - search, cz + search + 1):
            count = chestsInColumn(x, z)
            if count > bestCount:
                best = (x, z)
                bestCount = count
    return (best[0], cy - depth, best[1])


def TimeToNighttime(time):
    """永夜 (LichUtils.timeToNighttime): 保留天数, 时刻设为 16000.

    :param int time: 世界时间 (自存档新建起的 tick 数)
    :return: int
    """
    return time - time % Config.DAY_LENGTH + Config.NIGHT_TIME


def PathLength(positions):
    """相邻位置距离之和 (LichMoveLogic.getTeleportWeight 的 distanceTraveled).

    :param list positions: 位置, 旧到新
    :return: float
    """
    return sum(MathLogic.VecLength(MathLogic.VecSub(b, a)) for a, b in zip(positions, positions[1:]))


def MissileLaunchOffsets(direction):
    """霜星的 5 个发射偏移 (VolleyAction.getMissileLaunchOffsets): 以巫妖朝向为前方, 眼睛上方一道中间高两边低的横向弧线.

    :param tuple direction: 巫妖朝向 (rotationVector, 含俯仰)
    :return: list of 偏移, 加到眼睛位置上为发射点
    """
    return [MathLogic.AxisOffset(direction, offset) for offset in Config.MISSILE_LAUNCH_OFFSETS]


def MissileAimPoint(targetCenter, offset):
    """霜星瞄准点: 目标包围盒中心 + 发射偏移的水平分量 (offset.planeProject(yAxis)), 5 枚扇形射向目标周围.

    :param tuple targetCenter: 目标包围盒中心
    :param tuple offset: MissileLaunchOffsets 的一项
    :return: tuple
    """
    return MathLogic.VecAdd(targetCenter, MathLogic.PlaneProject(offset, MathLogic.Y_AXIS))


def RageCometOffsets(direction):
    """暴走坠星的 6 个发射偏移 (CometRageAction.getRageCometOffsets): 半径 3, 垂直于 direction 的圆上 6 等分点.

    :param tuple direction: 巫妖朝向 (rotationVector)
    :return: list of 偏移, 加到眼睛位置上为发射点
    """
    return MathLogic.CirclePoints(Config.RAGE_COMET_RADIUS, Config.RAGE_COMET_COUNT, direction)


def RageMissileVolleys(direction):
    """暴走霜星的 4 波发射偏移 (VolleyRageAction.getRageMissileVolleys): 横线 9, 竖线 9, 十字 18 (中心两发重合), X 18.

    :param tuple direction: 巫妖朝向 (rotationVector)
    :return: list of 4 个偏移列表; 同一偏移既加到眼睛上作发射点, 也加到目标中心上作瞄准点
    """
    across = MathLogic.LinePoints(MathLogic.AxisOffset(direction, Config.RAGE_VOLLEY_LINE_START),
                                  MathLogic.AxisOffset(direction, Config.RAGE_VOLLEY_LINE_END),
                                  Config.RAGE_VOLLEY_LINE_POINTS)
    upDown = [MathLogic.RotateVector(v, direction, Config.RAGE_VOLLEY_UP_DOWN_DEGREES) for v in across]
    cross = across + upDown
    xVolley = [MathLogic.RotateVector(v, direction, Config.RAGE_VOLLEY_X_DEGREES) for v in cross]
    return [across, upDown, cross, xVolley]


def RageMinionDelays():
    """暴走召唤 9 只幻翼各自的延迟 (MinionRageAction.delayTimes): 40 + 40k - 3 * (0 + .. + k).

    :return: list of int: 40, 77, 111, 142, 170, 195, 217, 236, 252
    """
    return [Config.RAGE_MINION_INITIAL_DELAY + k * Config.RAGE_MINION_BETWEEN_DELAY
            - MathLogic.ConsecutiveSum(0, k) * Config.RAGE_MINION_DELAY_DECREASE
            for k in xrange(Config.RAGE_MINION_COUNT)]


def TeleportWeight(targetSeesLich, distanceTraveled, targetDistance):
    """常规选招里传送的权重 (LichMoveLogic.getTeleportWeight), 0..20.

    :param bool targetSeesLich: 原作 inLineOfSight: 视线不被方块挡住且目标朝向巫妖一侧
    :param float distanceTraveled: 最近 10 tick 的移动距离
    :param float targetDistance: 与目标脚底的距离
    :return: float
    """
    return ((0.0 if targetSeesLich else Config.TELEPORT_WEIGHT_UNSEEN)
            + (0.0 if distanceTraveled > Config.STUCK_DISTANCE else Config.TELEPORT_WEIGHT_STUCK)
            + (Config.TELEPORT_WEIGHT_CLOSE if targetDistance < Config.TELEPORT_CLOSE_DISTANCE else 0.0))
