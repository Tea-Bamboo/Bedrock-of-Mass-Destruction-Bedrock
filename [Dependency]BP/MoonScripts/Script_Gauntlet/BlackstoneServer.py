# -*- coding: utf-8 -*-
"""远古雕纹黑石服务端 (原作 GauntletBlackstoneBlock): 玩家破坏时唤醒下界铁掌并逐层拆除封印柱, 环境粒子 (randomDisplayTick) 的触发."""
import random

from ..QuModLibs.Server import *
from ..Config import Blocks as BlocksConfig
from ..Config import Fx as FxConfig
from ..Config import Gauntlet as Config
from ..Script_Common import FxServer, WorldServer
from ..Script_Common.EventLogic import TimedEvent
from . import GauntletLogic

_blockInfo = compFactory.CreateBlockInfo(levelId)


@Listen(Events.DestroyBlockEvent)
def DestroyBlockEvent(args):
    """onBreak: 只有玩家破坏 (生存与创造) 触发, 爆炸, 活塞, 脚本拆除都不会唤醒 (同原作)."""
    if args["fullName"] != Config.BLACKSTONE:
        return
    dim = args["dimensionId"]
    center = GauntletLogic.FindSealCenter((args["x"], args["y"], args["z"]),
                                          lambda pos: _blockInfo.GetBlockNew(pos, dim)["name"] == Config.BLACKSTONE)
    if center is not None:
        _SpawnGauntlet(center, dim)


def _SpawnGauntlet(center, dim):
    """spawnGauntlet: 原作 onBreak 在两个服务端刻之间执行, 世界调度器下一刻才入队, 第 y 层在破坏后第 delay + 1 刻拆除;
    这里在引擎事件里加入世界事件, 同样第 delay + 1 个游戏刻执行 (已实测), 延迟直接用原作值."""
    System.CreateEngineEntityByTypeStr(Config.IDENTIFIER, GauntletLogic.SpawnPos(center), (0, 0), dim)
    for delay, positions in GauntletLogic.SealLayers(center):
        WorldServer.AddWorldEvent(TimedEvent(lambda positions=positions: _BreakLayer(positions, dim), delay))


def _BreakLayer(positions, dim):
    """world.breakBlock(pos, false): 不掉落, 带破坏粒子与声音, 不看硬度 (尘封黑石砖也拆)."""
    for pos in positions:
        WorldServer.BreakBlock(pos, dim)


@Listen(Events.ServerBlockEntityTickEvent)
def ServerBlockEntityTickEvent(args):
    if args["blockName"] != Config.BLACKSTONE or random.random() >= BlocksConfig.RANDOM_DISPLAY_CHANCE:
        return
    pos = (args["posX"], args["posY"], args["posZ"])
    FxServer.Send(Config.BLACKSTONE_DISPLAY_EVENT, pos, args["dimension"], (pos,), FxConfig.PARTICLE_RADIUS)
