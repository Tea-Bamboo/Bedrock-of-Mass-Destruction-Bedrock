# -*- coding: utf-8 -*-
"""硫磺花蜜客户端 (BrimstoneNectarItemEffects.clientHandler): 使用者脚下 3 圈水平光杆, 红白两组绕身旋转的符文圆."""
from ..QuModLibs.Client import *
from ..Config import Fx as FxConfig
from ..Config import Items as Config
from ..Script_Common import FxClient
from . import BrimstoneNectarLogic


def _OnUse(pos):
    pos = tuple(pos)
    for rodPos, rotation in BrimstoneNectarLogic.RodParticles(pos):
        FxClient.SpawnParticle(Config.BRIMSTONE_ROD, rodPos, rot0=rotation)
    for emitter, startRot, radius, rotSpeed, vars in BrimstoneNectarLogic.OrbitParticles(pos):
        FxClient.SpawnParticle(Config.BRIMSTONE_ORBIT, emitter, start_rot=startRot, radius=radius, rot_speed=rotSpeed,
                               **vars)


# 原作 Vec3dPacket 只有硫磺花蜜使用 (VecId.BrimstoneParticleEffect)
FxClient.RegisterHandler(FxConfig.CLIENT_VEC3D, _OnUse)
