# -*- coding: utf-8 -*-
"""黑曜石祭坛客户端 (原作 ObsidilithSummonBlock.addSummonEntityEffects 与原版 worldEvent 1503): 使用者的符文粒子, 放眼烟雾."""
import random

from ..QuModLibs.Client import *
from ..Config import Obsidilith as Config
from ..Script_Common import FxClient, MathLogic
from ..Script_Common.EventLogic import TimedEvent


def _SpawnRune(center):
    pos = MathLogic.VecAdd(center, MathLogic.VecMul(MathLogic.RandVec(), Config.SUMMON_RUNE_SPREAD))
    FxClient.SpawnParticle("pillar_rune", pos, Config.SUMMON_RUNE_VELOCITY,
                           life_min=Config.SUMMON_RUNE_LIFE, life_max=Config.SUMMON_RUNE_LIFE,
                           scale_a=0, scale_sin=Config.SUMMON_RUNE_SCALE_SIN)


@AllowCall
def SummonEffects(blockPos):
    """服务端放眼成功后只发给使用者."""
    center = (blockPos[0] + 0.5, blockPos[1] + 1.5, blockPos[2] + 0.5)
    FxClient.AddWorldEvent(TimedEvent(lambda: _SpawnRune(center), 0, Config.SUMMON_RUNE_TICKS))


def _OnEyeFill(x, y, z):
    for _ in xrange(Config.EYE_FILL_SMOKE_COUNT):
        FxClient.SpawnParticle(Config.EYE_FILL_SMOKE, (x + (5.0 + random.random() * 6.0) / 16.0, y + 0.8125,
                                                       z + (5.0 + random.random() * 6.0) / 16.0))


FxClient.RegisterHandler(Config.EYE_FILL_EVENT, _OnEyeFill)
