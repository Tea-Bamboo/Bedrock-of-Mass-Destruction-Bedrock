# -*- coding: utf-8 -*-
"""下界铁掌竞技场封印重置 (原作 GauntletStructureRepair), 供硫磺花蜜 (P40) 调用.

record 为 Script_Worldgen 的结构记录 (WorldgenServer.GetStructureAt 的返回值).
"""
from ..QuModLibs.Server import *
from ..Config import Gauntlet as Config
from ..Script_Common import BossServer, FxServer, MathLogic
from . import GauntletLogic, GauntletServer

_blockInfo = compFactory.CreateBlockInfo(levelId)


def ShouldRepair(record):
    """封印中心 (基点上一格) 不是雕纹黑石, 且基点 100 格内没有铁掌 (含休眠与死亡中的).

    :param dict record: 下界铁掌竞技场的结构记录
    :return: bool
    """
    base = GauntletLogic.RepairBase(record["box"])
    dim = record["dim"]
    if _blockInfo.GetBlockNew((base[0], base[1] + 1, base[2]), dim)["name"] == Config.BLACKSTONE:
        return False
    for boss in BossServer.GetBosses():
        if not isinstance(boss, GauntletServer.GauntletBoss) or boss.GetDimension() != dim:
            continue
        pos = boss.GetPos()
        if pos is not None and MathLogic.VecDistanceSq(pos, base) < Config.REPAIR_BOSS_RANGE_SQ:
            return False
    return True


def Repair(record):
    """基点上 5 格放 100 个火花, 重建 3x3x5 封印柱与雕纹黑石十字 (直接替换原有方块).

    :param dict record: 下界铁掌竞技场的结构记录
    """
    base = GauntletLogic.RepairBase(record["box"])
    dim = record["dim"]
    FxServer.SpawnParticle(Config.REPAIR_PARTICLE, (base[0], base[1] + Config.REPAIR_PARTICLE_HEIGHT, base[2]), dim,
                           Config.REPAIR_PARTICLE_OFFSET, Config.REPAIR_PARTICLE_COUNT)
    for pos, name in GauntletLogic.RepairBlocks(base):
        _blockInfo.SetBlockNew(pos, {"name": name, "aux": 0}, 0, dim)
