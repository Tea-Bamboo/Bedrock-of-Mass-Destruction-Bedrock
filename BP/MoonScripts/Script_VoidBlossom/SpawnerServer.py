# -*- coding: utf-8 -*-
"""虚空之花刷怪笼 (原作 VoidBlossomSummonBlockEntity): 方块实体每 tick 计龄, 每 20 tick 检查一次附近的非旁观玩家,
有则生成虚空之花并移除自身. 只在方块实体被引擎 tick 时 (模拟距离或常加载区域内) 工作."""
from ..QuModLibs.Server import *
from ..Config import Blocks as BlocksConfig
from ..Config import VoidBlossom as Config
from ..Script_Common import MathLogic, WorldServer

_AIR_BLOCK = {"name": BlocksConfig.AIR, "aux": 0}

_blockInfo = compFactory.CreateBlockInfo(levelId)

# (维度, x, y, z) -> 方块实体 age, 只在内存里 (原作同样不存档).
# shortcut: 原作区块重载时 age 归零, 这里接着计 (重载后首次检查最多晚 19 tick); 条目不清理, 刷怪笼极少
_ages = {}


def _HasPlayerNear(pos, dim):
    """Box(pos).expand(40) 与某个非旁观玩家的碰撞盒相交 (getNonSpectatingEntities)."""
    r = Config.SPAWNER_RANGE
    box = (pos[0] - r, pos[1] - r, pos[2] - r, pos[0] + 1 + r, pos[1] + 1 + r, pos[2] + 1 + r)
    for playerId in WorldServer.GetPlayersInDimension(dim):
        if GameComp.GetPlayerGameType(playerId) == enum.GameType.Spectator:
            continue
        playerBox = WorldServer.GetEntityBox(playerId)
        if playerBox is not None and MathLogic.BoxIntersects(box, playerBox):
            return True
    return False


@Listen(Events.ServerBlockEntityTickEvent)
def ServerBlockEntityTickEvent(args):
    if args["blockName"] != Config.SPAWNER:
        return
    dim = args["dimension"]
    pos = (args["posX"], args["posY"], args["posZ"])
    key = (dim,) + pos
    age = _ages.get(key, 0)
    _ages[key] = age + 1
    if age % Config.SPAWNER_CHECK_INTERVAL != 0 or not _HasPlayerNear(pos, dim):
        return
    del _ages[key]
    System.CreateEngineEntityByTypeStr(Config.IDENTIFIER, MathLogic.VecAdd(pos, Config.SPAWNER_BOSS_OFFSET), (0, 0), dim)
    _blockInfo.SetBlockNew(pos, _AIR_BLOCK, 0, dim)
