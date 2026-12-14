# -*- coding: utf-8 -*-
"""黑曜巨石柱竞技场重置 (原作 ObsidilithStructureRepair), 供硫磺花蜜 (P40) 调用.

record 为 Script_Worldgen 的结构记录 (WorldgenServer.GetStructureAt 的返回值).
"""
from ..QuModLibs.Server import *
from ..Config import Fx as FxConfig
from ..Config import Obsidilith as Config
from ..Script_Common import BossServer, FxServer, MathLogic, WorldServer
from ..Script_Common.EventLogic import TimedEvent
from ..Script_Worldgen import WorldgenLogic
from . import ObsidilithServer

_AIR = {"name": "minecraft:air", "aux": 0}
# 无眼祭坛 (默认状态)
_ALTAR = {"name": Config.ALTAR, "aux": 0}
_BLOCK_CENTER = (0.5, 0.5, 0.5)

_blockInfo = compFactory.CreateBlockInfo(levelId)


def _TopCenter(record):
    """包围盒顶部中心: BlockBox.center 的 x, z 与 maxY."""
    x, _, z = WorldgenLogic.BoxCenter(record["box"])
    return x, record["box"][4], z


def ShouldRepair(record):
    """顶部中心 100 格内没有黑曜巨石柱 (含死亡动画中的), 且顶部中心不是祭坛.

    :param dict record: 黑曜巨石柱竞技场的结构记录
    :return: bool
    """
    topCenter = _TopCenter(record)
    dim = record["dim"]
    for boss in BossServer.GetBosses():
        if not isinstance(boss, ObsidilithServer.ObsidilithBoss) or boss.GetDimension() != dim:
            continue
        pos = boss.GetPos()
        if pos is not None and MathLogic.VecDistanceSq(pos, topCenter) < Config.REPAIR_BOSS_RANGE_SQ:
            return False
    return _blockInfo.GetBlockNew(topCenter, dim)["name"] != Config.ALTAR


def Repair(record):
    """自顶部中心起逐层 (每 5 tick) 移除 21 格圆内方块共 16 层, 第 0 层同 tick 放回无眼祭坛; 客户端播死亡圆环粒子.

    :param dict record: 黑曜巨石柱竞技场的结构记录
    """
    topCenter = _TopCenter(record)
    dim = record["dim"]
    center = MathLogic.VecAdd(topCenter, _BLOCK_CENTER)
    FxServer.Send(FxConfig.OBSIDILITH_REVIVE, center, dim, (center,))
    # 原作 world.playSound(BlockPos) 在方块中心播放
    ObsidilithServer.PlacePillarLayers(topCenter, dim, _AIR, center)
    # 晚于 PlacePillarLayers 加入, 同 tick 在第 0 层之后执行
    WorldServer.AddWorldEvent(TimedEvent(lambda: _blockInfo.SetBlockNew(topCenter, _ALTAR, 0, dim), 0))
