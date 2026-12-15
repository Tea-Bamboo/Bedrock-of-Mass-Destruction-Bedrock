# -*- coding: utf-8 -*-
"""巫妖塔重置 (原作 LichStructureRepair), 供硫磺花蜜 (P40) 调用.

record 为 Script_Worldgen 的结构记录 (WorldgenServer.GetStructureAt 的返回值).
"""
from ..QuModLibs.Server import *
from ..Config import Lich as Config
from ..Script_Common import BossServer, FxServer, MathLogic
from . import LichLogic

_ALTAR = {"name": Config.ALTAR, "aux": 0}
_SIDES = ((-1, 0, 0), (1, 0, 0), (0, 0, -1), (0, 0, 1))

_blockInfo = compFactory.CreateBlockInfo(levelId)


def _AltarCenter(record):
    minY, maxY = record["box"][1], record["box"][4]
    dim = record["dim"]

    def ChestsInColumn(x, z):
        return sum(1 for y in xrange(minY, maxY + 1)
                   if _blockInfo.GetBlockNew((x, y, z), dim)["name"] == Config.REPAIR_CHEST)

    return LichLogic.AltarCenter(record["box"], ChestsInColumn)


def _AltarPositions(center):
    """西, 东, 北, 南各 6 格 (同原作顺序)."""
    return [MathLogic.VecAdd(center, MathLogic.VecMul(side, Config.REPAIR_ALTAR_DISTANCE)) for side in _SIDES]


def ShouldRepair(record):
    """祭坛中心西侧 6 格不是祭坛, 且中心 (方块角) 100 格内没有巫妖.

    :param dict record: 巫妖塔的结构记录
    :return: bool
    """
    center = _AltarCenter(record)
    dim = record["dim"]
    for boss in BossServer.GetBosses():
        if boss.IDENTIFIER != Config.LICH or boss.GetDimension() != dim:
            continue
        pos = boss.GetPos()
        if pos is not None and MathLogic.VecDistanceSq(pos, center) < Config.REPAIR_LICH_RANGE_SQ:
            return False
    return _blockInfo.GetBlockNew(_AltarPositions(center)[0], dim)["name"] != Config.ALTAR


def Repair(record):
    """在祭坛中心东西南北 6 格放回未点亮的祭坛, 每处 10 个 soul_flame.

    :param dict record: 巫妖塔的结构记录
    """
    dim = record["dim"]
    for pos in _AltarPositions(_AltarCenter(record)):
        _blockInfo.SetBlockNew(pos, _ALTAR, 0, dim)
        FxServer.SpawnParticle(Config.SOUL_FLAME, MathLogic.VecAdd(pos, Config.REPAIR_PARTICLE_OFFSET), dim,
                               Config.SOUL_FLAME_OFFSET, Config.REPAIR_PARTICLE_COUNT)
