# -*- coding: utf-8 -*-
"""灵魂之星指路实体客户端 (SoulStarEntity.spawnTrailParticles): 每 tick 一个绕速度方向螺旋的 sparkles 拖尾."""
import random

from ..QuModLibs.Client import *
from ..Config import Lich as Config
from ..Script_Common import FxClient, MathLogic
from ..Script_Common.EventLogic import Event


class _Trail(object):
    def __init__(self, entityId):
        self.posComp = compFactory.CreatePos(entityId)
        self.lastPos = self.posComp.GetFootPos()
        self.rotationOffset = random.random() * 360.0
        self.age = 1

    def IsRemoved(self):
        return self.posComp.GetFootPos() is None

    def Spawn(self):
        pos = self.posComp.GetFootPos()
        if pos is None:
            return
        self.age += 1
        # 客户端拿不到服务端速度, 用每 tick 位移代替
        velocity = MathLogic.VecSub(pos, self.lastPos)
        self.lastPos = pos
        cross = MathLogic.VecNormalize(MathLogic.VecCross(velocity, MathLogic.Y_AXIS))
        offset = MathLogic.RotateVector(cross, velocity,
                                        self.rotationOffset + self.age * Config.TRAIL_DEGREES_PER_TICK)
        FxClient.SpawnParticle(Config.TRAIL_PARTICLE, MathLogic.VecAdd(pos, MathLogic.VecMul(offset, Config.TRAIL_RADIUS)),
                               MathLogic.VecMul(velocity, Config.TRAIL_SPEED))


@Listen(Events.AddEntityClientEvent)
def AddEntityClientEvent(args):
    if args["engineTypeStr"] != Config.SOUL_STAR:
        return
    trail = _Trail(args["id"])
    if trail.lastPos is not None:
        FxClient.AddWorldEvent(Event(lambda: True, trail.Spawn, trail.IsRemoved))
