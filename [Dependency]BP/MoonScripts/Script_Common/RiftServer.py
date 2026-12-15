# -*- coding: utf-8 -*-
"""裂隙 (原作 obsidilith/RiftBurst.kt, void_blossom/Spikes.kt) 的服务端部分: 落点, 预警与柱子粒子批量下发,
柱子逐层命中实体. RiftBurst 供黑曜巨石柱的迸发 / 火浪 / 地刺与虚空之花的孢子共用, Spikes 供虚空之花的地刺 / 刺浪."""
from ..QuModLibs.Server import *
from ..Config import Blocks as BlocksConfig
from . import FxServer, MathLogic, RiftLogic, WorldServer
from .EventLogic import TimedEvent

# 预警粒子在裂隙格内的位置; 柱子粒子在判定格中心 + randVec() * 0.25
_INDICATOR_OFFSET = (0.5, 0.1, 0.5)
_COLUMN_SPREAD = 0.25


class RiftBurst(object):
    """一种裂隙的参数 (原作 RiftBurst 实例), 可多次放置."""

    def __init__(self, owner, dim, indicatorFx, columnFx, riftTime, onImpact, isOpen=None, findPos=None):
        """
        :param owner: 主人 Boss (BossServer.BossBase): 不受柱子影响, 死亡时取消还没爆发的裂隙
        :param int dim: 维度
        :param str indicatorFx: 预警粒子 (原作粒子名)
        :param str columnFx: 柱子粒子
        :param int riftTime: 预警到爆发的 tick 数
        :param onImpact: onImpact(实体 id), 柱子每层与实体盒每相交一格调用一次 (原作逐格逐实体调用)
        :param isOpen: isOpen(方块坐标, 方块名=None) -> bool, 默认 WorldServer.IsOpenBlock
        :param findPos: findPos(点, blockName) -> 方块坐标或 None, 默认 RiftLogic.FindRiftPos 的原作参数;
            blockName 为本批共用的方块名读取函数
        """
        self.owner = owner
        self.dim = dim
        self.indicatorFx = indicatorFx
        self.columnFx = columnFx
        self.riftTime = riftTime
        self.onImpact = onImpact
        self.isOpen = isOpen or (lambda pos, name=None: WorldServer.IsOpenBlock(pos, dim, name))
        self.findPos = findPos or self._DefaultFindPos

    def _DefaultFindPos(self, point, blockName):
        dim = self.dim
        return RiftLogic.FindRiftPos(point, blockName, lambda pos, name: WorldServer.IsTopSolid(pos, dim, name),
                                     self.isOpen, BlocksConfig.MIN_BUILD_HEIGHT.get(dim, 0))

    def TryPlaceRifts(self, points):
        """对每个点 tryPlaceRift, 放下的裂隙立即出预警粒子, 合成一个世界级事件计时.

        :param list points: 点 (浮点坐标)
        """
        blockName = WorldServer.BlockNameReader(self.dim)
        cells = [cell for cell in (self.findPos(point, blockName) for point in points) if cell is not None]
        if not cells:
            return
        FxServer.SpawnParticles(self.indicatorFx, [MathLogic.VecAdd(cell, _INDICATOR_OFFSET) for cell in cells],
                                self.dim)
        WorldServer.AddWorldEvent(RiftLogic.RiftGroup(cells, self.riftTime, self.isOpen, self.owner.IsAlive,
                                                      self._OnLayer))

    def _OnLayer(self, cells):
        FxServer.SpawnParticles(self.columnFx, [_ColumnParticlePos(cell) for cell in cells], self.dim)
        HitEntities(cells, self.dim, self.owner.entityId, self.onImpact)


class Spikes(object):
    """虚空之花的地刺裂隙 (原作 void_blossom/Spikes.kt), 可多次放置: 落点见 RiftLogic.FindSpikeRifts, 没有柱子.

    原作每个裂隙在主人的 preTickEvents 上各排一个 TimedEvent(riftTime, 取消攻击时取消), 到时判定裂隙格竖直外扩
    4 格的盒; 同批时序完全相同, 这里合成一个事件, 实体只查一次.
    """

    def __init__(self, owner, dim, indicatorFx, riftTime, onImpact, isOpen):
        """
        :param owner: 主人 Boss (BossServer.BossBase): 不受伤害; ShouldCancelAttack 为真时取消还没到时的裂隙
        :param int dim: 维度
        :param str indicatorFx: 预警粒子
        :param int riftTime: 预警到判定的 tick 数
        :param onImpact: onImpact(实体 id), 每个与判定盒相交的 (裂隙, 实体) 调用一次
        :param isOpen: isOpen(方块坐标, 方块名) -> bool
        """
        self.owner = owner
        self.dim = dim
        self.indicatorFx = indicatorFx
        self.riftTime = riftTime
        self.onImpact = onImpact
        self.isOpen = isOpen

    def TryPlaceRifts(self, points):
        """对每个点 tryPlaceRift, 放下的裂隙立即出预警粒子.

        :param list points: 点 (浮点坐标)
        :return: list of 放下裂隙的地面方块坐标 (裂隙格下一格, 原作 tryPlaceRift 的返回值), 可能重复
        """
        dim = self.dim
        bottomY = BlocksConfig.MIN_BUILD_HEIGHT.get(dim, 0)
        blockName = WorldServer.BlockNameReader(dim)
        isTopSolid = lambda pos, name: WorldServer.IsTopSolid(pos, dim, name)
        cells = [cell for point in points
                 for cell in RiftLogic.FindSpikeRifts(point, blockName, isTopSolid, self.isOpen, bottomY)]
        if not cells:
            return []
        FxServer.SpawnParticles(self.indicatorFx, [MathLogic.VecAdd(cell, _INDICATOR_OFFSET) for cell in cells], dim)
        self.owner.preTickEvents.AddEvent(TimedEvent(
            lambda: HitEntities(cells, dim, self.owner.entityId, self.onImpact, RiftLogic.SPIKE_EXPAND_Y),
            self.riftTime, shouldCancel=self.owner.ShouldCancelAttack))
        return [(x, y - 1, z) for x, y, z in cells]


def HitEntities(cells, dim, excludeId, onImpact, expandY=0):
    """对与裂隙判定盒相交的生物逐个调用 onImpact: 判定盒为方块格竖直外扩 expandY 格, 表面相接不算 (同 Box.intersects).

    :param list cells: 非空方块坐标列表 (重复的格只算一次)
    :param int dim: 维度
    :param str excludeId: 不受影响的实体 (主人)
    :param onImpact: onImpact(实体 id), 实体每与一个判定盒相交调用一次
    :param int expandY: 竖直外扩格数
    """
    start, end = RiftLogic.LayerBounds(cells)
    start = (start[0], start[1] - expandY, start[2])
    end = (end[0], end[1] + expandY, end[2])
    cellSet = set(cells)
    for entityId in GameComp.GetEntitiesInSquareArea(None, start, end, dim):
        if entityId == excludeId:
            continue
        if not WorldServer.IsMob(entityId):
            continue
        box = WorldServer.GetEntityBox(entityId)
        if box is None:
            continue
        # 格子外扩后与实体盒相交, 等价于实体盒反向外扩后与格子相交
        box = (box[0], box[1] - expandY, box[2], box[3], box[4] + expandY, box[5])
        for cell in RiftLogic.CellsInBox(box):
            if cell in cellSet:
                onImpact(entityId)


def _ColumnParticlePos(cell):
    offset = MathLogic.VecMul(MathLogic.RandVec(), _COLUMN_SPREAD)
    return (cell[0] + 0.5 + offset[0], cell[1] + 0.5 + offset[1], cell[2] + 0.5 + offset[2])
