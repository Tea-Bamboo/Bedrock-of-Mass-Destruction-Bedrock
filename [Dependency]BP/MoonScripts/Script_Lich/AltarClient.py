# -*- coding: utf-8 -*-
"""雕纹石头祭坛客户端: 点亮时使用者的蓝火圈 (SoulStarItem.clientSoulStartPlace), 环境粒子 (randomDisplayTick), 巫妖生成烟雾."""
from ..QuModLibs.Client import *
from ..Config import Lich as Config
from ..Script_Common import FxClient, MathLogic

_LIGHT_CIRCLE = MathLogic.CirclePoints(Config.LIGHT_RADIUS, Config.LIGHT_POINTS, MathLogic.Y_AXIS)


@AllowCall
def LightEffects(blockPos):
    """服务端点亮成功后只发给使用者."""
    center = MathLogic.VecAdd(blockPos, Config.LIGHT_CENTER)
    for point in _LIGHT_CIRCLE:
        speed = Config.LIGHT_SPEED + MathLogic.RandDouble(Config.LIGHT_SPEED_RAND)
        FxClient.SpawnParticle(Config.SOUL_FLAME, MathLogic.VecAdd(center, point), (0.0, speed, 0.0),
                               **Config.BLUE_FIRE_VARS)


def _OnDisplay(blockPos, lit):
    if lit:
        spread = MathLogic.PlaneProject(MathLogic.RandVec(), MathLogic.Y_AXIS)
        pos = MathLogic.VecAdd(MathLogic.VecAdd(blockPos, Config.ALTAR_FIRE_OFFSET),
                               MathLogic.VecMul(spread, Config.ALTAR_FIRE_SPREAD))
        FxClient.SpawnParticle(Config.SOUL_FLAME, pos, Config.ALTAR_FIRE_VELOCITY, **Config.BLUE_FIRE_VARS)
    else:
        pos = MathLogic.VecAdd(MathLogic.VecAdd(blockPos, Config.ALTAR_SPARKLE_OFFSET),
                               MathLogic.VecMul(MathLogic.RandVec(), Config.ALTAR_SPARKLE_SPREAD))
        FxClient.SpawnParticle(Config.ALTAR_SPARKLE, pos, Config.ALTAR_SPARKLE_VELOCITY, **Config.ALTAR_SPARKLE_VARS)


def _OnSummonSmoke(pos, size):
    """生成烟雾 (巫妖与幻翼共用); size 为生成的实体 (宽, 高)."""
    FxClient.SpawnParticle(Config.SUMMON_SMOKE, pos, aabb_x=size[0], aabb_y=size[1], aabb_z=size[0])


FxClient.RegisterHandler(Config.ALTAR_DISPLAY_EVENT, _OnDisplay)
FxClient.RegisterHandler(Config.SUMMON_SMOKE_EVENT, _OnSummonSmoke)
