# -*- coding: utf-8 -*-
"""世界相关纯逻辑 (不依赖引擎, 可单测): 位置选择, 放置尝试, 经验拆分, 玩家位置历史与预判, 找地面, 功能方块位置缓存, 被发现距离."""
import math

from ..Config import Blocks as BlocksConfig
from . import MathLogic
from .BossLogic import HistoricalData

# ExperienceOrbEntity.roundToOrbSize 的档位, 不足 3 时取 1
_ORB_SIZES = (2477, 1237, 617, 307, 149, 73, 37, 17, 7, 3)
# PlayerMoveHistory.kt: 记录最近 10 tick; 一 tick 位移平方超过 5 视为瞬移 / 换维度
_HISTORY_SIZE = 10
_TELEPORT_DISTANCE_SQ = 5
# LivingEntity.getAttackDistanceScalingFactor: 潜行 x 0.8; 隐身 x 0.7 x 护甲可见度 (穿戴件数 / 4, 至少 0.1)
_SNEAK_SCALE = 0.8
_INVISIBLE_SCALE = 0.7
_ARMOR_SLOTS = 4
_MIN_ARMOR_VISIBILITY = 0.1


def _Clamp(value, minValue, maxValue):
    # coerceAtLeast(min).coerceAtMost(max): min > max 时取 max
    return min(max(value, minValue), maxValue)


def RangedSpawnPosition(center, minDist, maxDist, randVec=MathLogic.RandVec):
    """在 center 周围取一个位置 (RangedSpawnPosition.kt): 方向 = normalize(randVec()), 距离 = |randVec()| 夹到 [minDist, maxDist].

    默认 randVec 的长度不超过 0.866, 所以 minDist 不小于它时距离恒为 minDist (原作缺陷, 保留).

    :param tuple center: 中心
    :param float minDist: 最小距离
    :param float maxDist: 最大距离
    :param randVec: 无参函数, 返回随机向量
    :return: 位置
    """
    v = randVec()
    distance = _Clamp(MathLogic.VecLength(v), minDist, maxDist)
    return MathLogic.VecAdd(center, MathLogic.VecMul(MathLogic.VecNormalize(v), distance))


def HorizontalRangedSpawnPosition(center, minDist, maxDist, randVec=MathLogic.RandVec):
    """在 center 周围取一个偏水平的位置 (HorizontalRangedSpawnPosition.kt).

    方向 = normalize(n + 水平投影方向), n = normalize(randVec()), 仰角不超过 45 度;
    距离 = |n| (即 1) 夹到 [minDist, maxDist], minDist >= 1 时恒为 minDist (原作缺陷, 保留).

    :param tuple center: 中心
    :param float minDist: 最小距离
    :param float maxDist: 最大距离
    :param randVec: 无参函数, 返回随机向量
    :return: 位置
    """
    n = MathLogic.VecNormalize(randVec())
    horizontal = MathLogic.VecNormalize(MathLogic.PlaneProject(n, MathLogic.Y_AXIS))
    distance = _Clamp(MathLogic.VecLength(n), minDist, maxDist)
    return MathLogic.VecAdd(center, MathLogic.VecMul(MathLogic.VecNormalize(MathLogic.VecAdd(n, horizontal)), distance))


def TryPlacement(tries, getPosition, predicate, spawner):
    """最多尝试 tries 次, 首个通过谓词的位置交给 spawner (MobPlacementLogic.tryPlacement).

    基岩不能先创建未加入世界的实体, 所以没有原作的 entityProvider, 谓词和 spawner 只接收位置.

    :param int tries: 最多尝试次数
    :param getPosition: 无参函数, 返回候选位置
    :param predicate: predicate(位置) -> bool
    :param spawner: spawner(位置)
    :return: 是否放置成功
    """
    for _ in xrange(tries):
        pos = getPosition()
        if predicate(pos):
            spawner(pos)
            return True
    return False


def SplitExperience(amount):
    """把经验拆成多个经验球的数值 (VanillaCopies.kt awardExperience 的 roundToOrbSize 循环).

    :param int amount: 总经验
    :return: list of int, 从大到小, 总和为 amount; amount <= 0 时为空
    """
    orbs = []
    while amount > 0:
        size = next((orbSize for orbSize in _ORB_SIZES if amount >= orbSize), 1)
        orbs.append(size)
        amount -= size
    return orbs


def NewPositionHistory():
    """新建玩家位置历史 (PlayerMoveHistory.kt): 容量 10, 初始含 (0, 0, 0) (原作缺陷, 保留).

    :return: BossLogic.HistoricalData
    """
    return HistoricalData(MathLogic.ZERO, _HISTORY_SIZE)


def RecordPosition(history, pos):
    """追加本 tick 的位置; 与上一条的距离平方 > 5 时先清空.

    :param HistoricalData history: NewPositionHistory() 的返回值
    :param tuple pos: 玩家脚底位置
    """
    if MathLogic.VecDistanceSq(history.Get(), pos) > _TELEPORT_DISTANCE_SQ:
        history.Clear()
    history.Set(pos)


def ApproximatePlayerNextPosition(history, cur):
    """预判玩家位置 (ObsidilithUtils.kt approximatePlayerNextPosition): cur + 0.5 * sum(cur - p) 的水平分量, y 不变.

    :param list history: 历史位置 (含当前), 旧到新
    :param tuple cur: 当前位置
    :return: 预判位置; 匀速 v 且历史满 10 条时约为 cur + 22.5 * v
    """
    total = MathLogic.ZERO
    for pos in history:
        total = MathLogic.VecAdd(total, MathLogic.PlaneProject(MathLogic.VecSub(pos, cur), MathLogic.Y_AXIS))
    return MathLogic.VecAdd(MathLogic.VecMul(total, -0.5), cur)


def FindGroundBelow(pos, bottomY, blockName, isTopSolid, isOpenBlock=None):
    """自 pos 向下到 bottomY + 1, 找第一个顶面完整实心且上方满足 isOpenBlock 的方块 (ModUtils.kt findGroundBelow).

    每格只读一次方块名: 空气的顶面不完整, 直接跳过; 上方格的名字沿用上一格读到的 (起点上方那格用到时才读);
    两个判定都不改世界, 先判 isOpenBlock 只是省去多数实心格的碰撞查询, 结果不变.

    :param tuple pos: 起始方块坐标 (int)
    :param int bottomY: 维度最低建筑高度
    :param blockName: blockName(方块坐标) -> 方块名
    :param isTopSolid: isTopSolid(方块坐标, 方块名) -> bool, 只对非空气调用
    :param isOpenBlock: isOpenBlock(上方方块坐标, 方块名) -> bool; None 为不限制 (同原作默认)
    :return: 方块坐标; 找不到时为 (x, bottomY, z)
    """
    x, y, z = pos
    aboveName = None
    for i in xrange(y, bottomY, -1):
        name = blockName((x, i, z))
        if name != BlocksConfig.AIR:
            if isOpenBlock is None:
                if isTopSolid((x, i, z), name):
                    return (x, i, z)
            else:
                if aboveName is None:
                    aboveName = blockName((x, i + 1, z))
                if isOpenBlock((x, i + 1, z), aboveName) and isTopSolid((x, i, z), name):
                    return (x, i, z)
        aboveName = name
    return (x, bottomY, z)


class BlockCache(object):
    """已加载的功能方块位置 (ChunkCacheBlockEntity + ChunkBlockCacheComponent), 只在内存里, 不存档.

    按 (维度, 方块名) 分组; 查询时才确认方块是否还在原位, 不在就移除 (原作在方块实体 markRemoved 时移除)."""

    def __init__(self):
        self._blocks = {}

    def Add(self, dim, name, pos):
        self._blocks.setdefault((dim, name), set()).add(pos)

    def AnyNear(self, dim, name, pos, radius, exists):
        """是否有登记的方块与 floor(pos) 三轴距离都 < radius 且仍在原位.

        :param tuple pos: 查询位置, 可为小数 (原作 BlockPos.ofFloored)
        :param int radius: 半边长 (不含)
        :param exists: exists(方块坐标) -> bool, 为 False 的登记点被移除
        :return: bool
        """
        blocks = self._blocks.get((dim, name))
        if not blocks:
            return False
        center = tuple(int(math.floor(c)) for c in pos)
        for blockPos in [p for p in blocks if all(abs(p[i] - center[i]) < radius for i in xrange(3))]:
            if exists(blockPos):
                return True
            blocks.discard(blockPos)
        return False

    def Existing(self, dim, name, exists):
        """登记的 name 方块中仍在原位的坐标列表; exists 为 False 的登记点被移除.

        :param exists: exists(方块坐标) -> bool
        :return: list
        """
        blocks = self._blocks.get((dim, name))
        if not blocks:
            return []
        gone = [p for p in blocks if not exists(p)]
        blocks.difference_update(gone)
        return list(blocks)

    def HasAny(self, name):
        """任一维度是否有登记的 name 方块 (未确认是否仍在原位)."""
        return any(blocks for (_, blockName), blocks in self._blocks.items() if blockName == name)


def AttackDistanceScale(sneaking, invisible, armorPieces):
    """被发现的距离系数 (LivingEntity.getAttackDistanceScalingFactor), 不含戴对应头颅时对骷髅等生物的减半.

    :param bool sneaking: 是否潜行
    :param bool invisible: 是否隐身
    :param int armorPieces: 穿戴的护甲件数 (0..4)
    :return: float
    """
    scale = 1.0
    if sneaking:
        scale *= _SNEAK_SCALE
    if invisible:
        scale *= _INVISIBLE_SCALE * max(float(armorPieces) / _ARMOR_SLOTS, _MIN_ARMOR_VISIBILITY)
    return scale
