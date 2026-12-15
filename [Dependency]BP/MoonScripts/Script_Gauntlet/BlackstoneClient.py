# -*- coding: utf-8 -*-
"""远古雕纹黑石客户端: 环境粒子 (GauntletBlackstoneBlock.randomDisplayTick)."""
from ..Config import Gauntlet as Config
from ..Script_Common import FxClient, MathLogic

_BLOCK_CENTER = (0.5, 0.5, 0.5)


def _OnDisplay(blockPos):
    """方块中心 + randVec().normalize() (立方体采样再归一化, 不是球面均匀), 静止."""
    pos = MathLogic.VecAdd(MathLogic.VecAdd(blockPos, _BLOCK_CENTER), MathLogic.VecNormalize(MathLogic.RandVec()))
    FxClient.SpawnParticle(Config.BLACKSTONE_PARTICLE, pos, color_var=Config.BLACKSTONE_PARTICLE_COLOR_VAR)


FxClient.RegisterHandler(Config.BLACKSTONE_DISPLAY_EVENT, _OnDisplay)
