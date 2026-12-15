# -*- coding: utf-8 -*-
"""虚空之花洞窟重置 (原作 VoidBlossomStructureRepair), 供硫磺花蜜 (P40) 调用.

record 为 Script_Worldgen 的结构记录 (WorldgenServer.GetStructureAt 的返回值).
"""
from ..QuModLibs.Server import *
from ..Config import Blocks as BlocksConfig
from ..Config import Fx as FxConfig
from ..Config import VoidBlossom as Config
from ..Script_Common import BossServer, FxServer, MathLogic, WorldServer
from ..Script_Common.EventLogic import TimedEvent

_SPAWNER = {"name": Config.SPAWNER, "aux": 0}

_blockInfo = compFactory.CreateBlockInfo(levelId)


def _SpawnerPos(record):
    """刷怪笼位置 (BossBlockDecorator.bossBlockOffset): 包围盒中心 (BlockBox.center) 的 x + 3, 维度最低 y + 5, z + 3."""
    minX, _, minZ, maxX, _, maxZ = record["box"]
    dx, dy, dz = Config.REPAIR_SPAWNER_OFFSET
    return (minX + (maxX - minX + 1) // 2 + dx, BlocksConfig.MIN_BUILD_HEIGHT[record["dim"]] + dy,
            minZ + (maxZ - minZ + 1) // 2 + dz)


def ShouldRepair(record):
    """刷怪笼位置 (方块角) 100 格内没有虚空之花 (含死亡动画中的).

    :param dict record: 虚空之花洞窟的结构记录
    :return: bool
    """
    spawnerPos = _SpawnerPos(record)
    dim = record["dim"]
    for boss in BossServer.GetBosses():
        if boss.IDENTIFIER != Config.IDENTIFIER or boss.GetDimension() != dim:
            continue
        pos = boss.GetPos()
        if pos is not None and MathLogic.VecDistanceSq(pos, spawnerPos) < Config.REPAIR_BOSS_RANGE_SQ:
            return False
    return True


def Repair(record):
    """下发复活特效 (以刷怪笼方块角为圆心), 60 tick 后在原位放回刷怪笼.

    :param dict record: 虚空之花洞窟的结构记录
    """
    spawnerPos = _SpawnerPos(record)
    dim = record["dim"]
    FxServer.Send(FxConfig.VOID_BLOSSOM_REVIVE, spawnerPos, dim, (spawnerPos,))
    WorldServer.AddWorldEvent(TimedEvent(lambda: _blockInfo.SetBlockNew(spawnerPos, _SPAWNER, 0, dim),
                                         Config.REPAIR_DELAY))
