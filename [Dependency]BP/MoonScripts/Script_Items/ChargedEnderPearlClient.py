# -*- coding: utf-8 -*-
"""充能末影珍珠客户端 (ChargedEnderPearlEntity.handlePearlImpact): 落点 11 个绕落点旋转的紫色雾气, 4 层上升的光柱."""
from ..QuModLibs.Client import *
from ..Config import Fx as FxConfig
from ..Config import Items as Config
from ..Script_Common import FxClient, MathLogic
from . import ChargedEnderPearlLogic


def _OnImpact(pos):
    pos = tuple(pos)
    for height, startRot, radius, rotSpeed in ChargedEnderPearlLogic.FluffOrbits():
        FxClient.SpawnParticle(Config.PEARL_FLUFF, MathLogic.VecAdd(pos, (0.0, height, 0.0)),
                               start_rot=startRot, radius=radius, rot_speed=rotSpeed)
    for rodPos in ChargedEnderPearlLogic.RodPositions(pos):
        FxClient.SpawnParticle(Config.PEARL_ROD, rodPos, Config.PEARL_ROD_VELOCITY)


FxClient.RegisterHandler(FxConfig.CHARGED_ENDER_PEARL_IMPACT, _OnImpact)
