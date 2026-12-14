# -*- coding: utf-8 -*-
"""镇压之杖客户端: 杖顶螺旋上升的蓝色魂火 (MobWardBlock.randomDisplayTick)."""
import math

from ..Config import Blocks as Config
from ..Script_Common import FxClient, MathLogic

_BLOCK_CENTER = (0.5, 0.5, 0.5)


def _OnDisplay(blockPos):
    """方块中心起螺旋: 起始角 double(pi), 半径 double(0.1) + 0.3, 高度 double(0.25) + 0.25 (运动见粒子预设)."""
    FxClient.SpawnParticle(Config.MOB_WARD_PARTICLE, MathLogic.VecAdd(blockPos, _BLOCK_CENTER),
                           start_rot=math.degrees(MathLogic.RandDouble(math.pi)),
                           radius=MathLogic.RandDouble(0.1) + 0.3,
                           height=MathLogic.RandDouble(0.25) + 0.25)


FxClient.RegisterHandler(Config.MOB_WARD_DISPLAY_EVENT, _OnDisplay)
