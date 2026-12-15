# -*- coding: utf-8 -*-
"""遁地尖矛客户端 (UseAction.SPEAR): 主手尖矛正在使用时, 第三人称右臂举起, 矛反握.
用 Molang 判定使用状态, 不需要同步; 动画挂进原版玩家 root 控制器, 不改 player.entity.json."""
from ..QuModLibs.Client import *
from ..Config import Items as Config


@Listen("AddPlayerCreatedClientEvent")
def AddPlayerCreatedClientEvent(args):
    """每个玩家 (含本地玩家) 皮肤加载完成后挂一次; 引擎在该玩家重新进入视野时自动重挂."""
    comp = compFactory.CreateActorRender(args["playerId"])
    comp.AddPlayerAnimation(Config.SPEAR_BRANDISH_KEY, Config.SPEAR_BRANDISH_ANIMATION)
    comp.AddPlayerAnimationIntoState("root", "third_person", Config.SPEAR_BRANDISH_KEY,
                                     Config.SPEAR_BRANDISH_CONDITION)
    comp.RebuildPlayerRender()
