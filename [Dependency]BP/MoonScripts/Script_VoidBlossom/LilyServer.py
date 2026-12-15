# -*- coding: utf-8 -*-
"""虚空百合 (原作 VoidLilyBlockEntity): 每 tick 1/30 概率动作. 方向未缓存时定位最近的虚空之花洞窟,
算出方向存进方块实体数据 (永久缓存, 本次不喷粉, 原作缺陷保留); 已缓存时把花粉事件发给附近客户端."""
from ..QuModLibs.Server import *
from ..Config import Blocks as BlocksConfig
from ..Config import Fx as FxConfig
from ..Config import VoidBlossom as Config
from ..Config import Worldgen as WorldgenConfig
from ..Script_Common import FxServer, MathLogic
from ..Script_Worldgen import WorldgenServer

_blockEntityData = compFactory.CreateBlockEntityData(levelId)


def _StructureDirection(pos, dim):
    """指向最近洞窟 (起点区块角, 世界最低 y) 的单位向量; 找不到 (含其他维度) 朝上."""
    located = WorldgenServer.Locate(WorldgenConfig.VOID_BLOSSOM, dim, pos, Config.LILY_LOCATE_RADIUS)
    if located is None:
        return MathLogic.Y_AXIS
    target = (located[0], BlocksConfig.MIN_BUILD_HEIGHT[dim], located[2])
    return MathLogic.VecNormalize(MathLogic.VecSub(target, pos))


@Listen(Events.ServerBlockEntityTickEvent)
def ServerBlockEntityTickEvent(args):
    if args["blockName"] != Config.LILY or MathLogic.RandRange(0, Config.LILY_CHANCE) != 0:
        return
    dim = args["dimension"]
    pos = (args["posX"], args["posY"], args["posZ"])
    data = _blockEntityData.GetBlockEntityData(dim, pos)
    if data is None:
        return
    direction = data[Config.LILY_DIRECTION_KEY]
    if direction is None:
        data[Config.LILY_DIRECTION_KEY] = list(_StructureDirection(pos, dim))
    else:
        FxServer.Send(FxConfig.VOID_LILY_POLLEN, pos, dim, (pos, direction))
