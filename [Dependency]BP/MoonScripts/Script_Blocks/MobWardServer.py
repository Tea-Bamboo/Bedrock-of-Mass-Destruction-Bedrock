# -*- coding: utf-8 -*-
"""镇压之杖服务端 (原作 MobWardBlock): 周围 64 格立方内取消所有生物的自然生成 (SpawnHelperMixin), 杖顶环境粒子的触发."""
import random

from ..QuModLibs.Server import *
from ..Config import Blocks as Config
from ..Config import Fx as FxConfig
from ..Script_Common import FxServer, WorldServer

# 通过 MOD API 生成的生物 identifier 命名空间为 custom (文档), 不拦
_API_SPAWN_PREFIX = "custom:"
_DISPLAY_CHANCE = Config.RANDOM_DISPLAY_CHANCE / Config.MOB_WARD_PARTICLE_ODDS

_blockState = compFactory.CreateBlockState(levelId)


@Listen(Events.ServerSpawnMobEvent)
def ServerSpawnMobEvent(args):
    """只有自然生成触发 (实测刷怪笼, /summon 不触发), 不分敌友."""
    if args["identifier"].startswith(_API_SPAWN_PREFIX) or args["identifier"] in Config.MOB_WARD_IGNORED_SPAWNS:
        return
    if WorldServer.CachedBlockNear((args["x"], args["y"], args["z"]), args["dimensionId"], Config.MOB_WARD):
        args["cancel"] = True


@Listen(Events.ServerBlockEntityTickEvent)
def ServerBlockEntityTickEvent(args):
    """randomDisplayTick 只对顶段: 先按概率筛, 命中时才读段位."""
    if args["blockName"] != Config.MOB_WARD or random.random() >= _DISPLAY_CHANCE:
        return
    pos = (args["posX"], args["posY"], args["posZ"])
    dim = args["dimension"]
    if (_blockState.GetBlockStates(pos, dim) or {}).get(Config.PART_STATE) == Config.MOB_WARD_TOP:
        FxServer.Send(Config.MOB_WARD_DISPLAY_EVENT, pos, dim, (pos,), FxConfig.PARTICLE_RADIUS)
