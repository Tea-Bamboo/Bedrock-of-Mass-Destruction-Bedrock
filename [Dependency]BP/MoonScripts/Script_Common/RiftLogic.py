# -*- coding: utf-8 -*-
"""裂隙 (原作 obsidilith/RiftBurst.kt, void_blossom/Spikes.kt) 的纯逻辑 (不依赖引擎, 可单测): 落点查找,
同批裂隙的取消与柱子时序, 柱子格与实体盒相交. 引擎部分见 RiftServer."""
import math

from . import WorldLogic

# 柱子: 爆发后连续 7 tick, 第 k 次判定裂隙格上方 2k 格的 1 格
COLUMN_TICKS = 7
COLUMN_STEP = 2

# 虚空之花地刺 (Spikes.tryPlaceRift): 点上方 0, 6, 12 格各找一次落点, 落点最多比起点低 5 格;
# 伤害判定盒为裂隙格竖直外扩 4 格
SPIKE_SEARCH_HEIGHTS = (0, 6, 12)
SPIKE_MAX_DROP = 5
SPIKE_EXPAND_Y = 4


def FindRiftPos(point, blockName, isTopSolid, isOpen, bottomY, searchHeight=14, maxDrop=28, openGround=False):
    """裂隙落点 (原作 defaultPosFinder): 从 point 上方 searchHeight 格向下找顶面完整实心的方块, 其上一格可替换,
    且不低于起点 maxDrop 格时放置.

    更低处的地面一定会被拒绝, 所以只向下搜到能被接受的最低一格 (结果与原作搜到维度底部相同).

    :param tuple point: 圆心 + 偏移 (浮点)
    :param blockName: blockName(方块坐标) -> 方块名
    :param isTopSolid: isTopSolid(方块坐标, 方块名) -> bool
    :param isOpen: isOpen(方块坐标, 方块名) -> bool
    :param int bottomY: 维度最低建筑高度
    :param int searchHeight: 起点上移格数; 虚空之花孢子为 2
    :param int maxDrop: 落点最多比起点低多少格; 虚空之花孢子为 8
    :param bool openGround: True 时向下找第一个上方可替换的实心顶面 (虚空之花地刺 findGroundBelow(above, isOpenBlock));
        找不到时落到维度底部且不再检查可替换 (同原作)
    :return: 裂隙方块坐标, 不放置时为 None
    """
    above = (int(math.floor(point[0])), int(math.floor(point[1] + searchHeight)), int(math.floor(point[2])))
    ground = WorldLogic.FindGroundBelow(above, max(bottomY, above[1] - maxDrop - 2), blockName, isTopSolid,
                                        isOpen if openGround else None)
    up = (ground[0], ground[1] + 1, ground[2])
    if up[1] + maxDrop >= above[1] and (openGround or isOpen(up, blockName(up))):
        return up
    return None


def FindSpikeRifts(point, blockName, isTopSolid, isOpen, bottomY):
    """虚空之花地刺的裂隙 (Spikes.tryPlaceRift): 凹凸地形上同一点可放下多层, 平地只有 0 格那次成立.

    :param tuple point: 圆心 + 偏移 (浮点)
    :param blockName: blockName(方块坐标) -> 方块名
    :param isTopSolid: isTopSolid(方块坐标, 方块名) -> bool
    :param isOpen: isOpen(方块坐标, 方块名) -> bool
    :param int bottomY: 维度最低建筑高度
    :return: list of 裂隙方块坐标 (地面上一格), 可能重复
    """
    rifts = (FindRiftPos(point, blockName, isTopSolid, isOpen, bottomY, height, SPIKE_MAX_DROP, True)
             for height in SPIKE_SEARCH_HEIGHTS)
    return [rift for rift in rifts if rift is not None]


class RiftGroup(object):
    """同一 tick 放下的一批裂隙, 作为 EventScheduler 事件使用.

    原作每个裂隙各排一个 TimedEvent(riftTime, shouldCancel), 爆发时再排 TimedEvent(0, 7); 同批的时序完全相同,
    合成一个事件以便批量下发粒子, 每层只查一次实体. 以加入后的第一次更新为第 0 tick:
    第 0..riftTime tick 每 tick 检查, 主人已死则全部取消, 方块不再可替换的裂隙取消;
    第 riftTime+1+k tick (k = 0..6) 为柱子第 k 层, 主人死亡不再影响.
    """

    def __init__(self, cells, riftTime, isOpen, isOwnerAlive, onLayer):
        """
        :param list cells: 裂隙方块坐标
        :param int riftTime: 预警时长 (tick)
        :param isOpen: isOpen(方块坐标) -> bool
        :param isOwnerAlive: 无参函数, 主人是否存活
        :param onLayer: onLayer(判定格列表), 柱子每层调用一次
        """
        self.cells = list(cells)
        self.riftTime = riftTime
        self._isOpen = isOpen
        self._isOwnerAlive = isOwnerAlive
        self._onLayer = onLayer
        self.age = 0

    def ShouldDoEvent(self):
        return True

    def DoEvent(self):
        age = self.age
        self.age += 1
        if age <= self.riftTime:
            if not self._isOwnerAlive():
                self.cells = []
            else:
                self.cells = [cell for cell in self.cells if self._isOpen(cell)]
            return
        dy = (age - self.riftTime - 1) * COLUMN_STEP
        self._onLayer([(x, y + dy, z) for x, y, z in self.cells])

    def ShouldRemoveEvent(self):
        return not self.cells or self.age > self.riftTime + COLUMN_TICKS

    def TickSize(self):
        return 1


def CellsInBox(box):
    """与盒体相交的方块格 (表面相接不算, 同 Box.intersects).

    :param tuple box: (minX, minY, minZ, maxX, maxY, maxZ)
    :return: list of (x, y, z) int tuple
    """
    xs = xrange(int(math.floor(box[0])), int(math.ceil(box[3])))
    ys = xrange(int(math.floor(box[1])), int(math.ceil(box[4])))
    zs = xrange(int(math.floor(box[2])), int(math.ceil(box[5])))
    return [(x, y, z) for x in xs for y in ys for z in zs]


def LayerBounds(cells):
    """包住全部格子的查询盒, 端点为整数 (GetEntitiesInSquareArea 的 startPos, endPos).

    :param list cells: 非空方块坐标列表
    :return: (start, end)
    """
    xs, ys, zs = zip(*cells)
    return (min(xs), min(ys), min(zs)), (max(xs) + 1, max(ys) + 1, max(zs) + 1)
