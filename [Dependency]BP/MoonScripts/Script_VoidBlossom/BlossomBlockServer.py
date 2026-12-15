# -*- coding: utf-8 -*-
"""回复花 (原作 VoidBlossomBlock) 与灌木禁壁 (VineWallBlock).

回复花: 方块实体每 tick 计龄, 放置后第 1 tick 起每 64 tick 给附近的虚空之花封顶回血; 下方方块不再盖住顶面中心时消失;
被玩家破坏或失去支撑时, 周围的禁壁自上而下逐层不掉落地碎掉. 只在方块实体被引擎 tick 时 (模拟距离或常加载区域内) 回血.
禁壁: 放置时与相邻方块变化时按 PaneBlock 规则算四向连接, 写进方块状态切换模型."""
from ..QuModLibs.Server import *
from ..Config import Blocks as BlocksConfig
from ..Config import Fx as FxConfig
from ..Config import VoidBlossom as Config
from ..Script_Common import BossServer, FxServer, MathLogic, WorldServer
from ..Script_Common.EventLogic import TimedEvent
from . import VoidBlossomLogic

_AIR_BLOCK = {"name": BlocksConfig.AIR, "aux": 0}
_VINE_WALL = {"name": Config.VINE_WALL, "aux": 0}
_DOWN = (0, -1, 0)
_BLOCK_CENTER = (0.5, 0.5, 0.5)

_blockInfo = compFactory.CreateBlockInfo(levelId)
_blockState = compFactory.CreateBlockState(levelId)

# (维度, x, y, z) -> 回复花方块实体 age, 只在内存里; 放置时归零 (原作 onBlockAdded 重新预约 1 tick 后的方块刻).
# shortcut: 被爆炸或指令移除的花不清理条目, 同位置再放花时归零; 条目多到有影响时改用 BlockRemoveServerEvent 清理
_ages = {}
# PlaceVineCage 进行中: 禁壁的放置 / 邻居事件不重算连接 (放完统一算)
_busy = [False]


def _Key(dim, pos):
    return (dim,) + pos


# ---------- 回复花 ----------

def _HealNearby(pos, dim):
    """healNearbyEntities: Box(pos).expand(40, 20, 40) 内的虚空之花 (含死亡动画中的) 各下发治疗粒子, 16 tick 后封顶回血."""
    rx, ry, rz = Config.HEAL_RANGE
    box = (pos[0] - rx, pos[1] - ry, pos[2] - rz, pos[0] + 1 + rx, pos[1] + 1 + ry, pos[2] + 1 + rz)
    source = MathLogic.VecAdd(pos, _BLOCK_CENTER)
    half = Config.JAVA_SIZE[0] / 2.0
    for boss in BossServer.GetBosses():
        if boss.IDENTIFIER != Config.IDENTIFIER or boss.GetDimension() != dim:
            continue
        bossPos = boss.GetPos()
        if bossPos is None:
            continue
        x, y, z = bossPos
        if not MathLogic.BoxIntersects(box, (x - half, y, z - half, x + half, y + Config.JAVA_SIZE[1], z + half)):
            continue
        WorldServer.AddWorldEvent(TimedEvent(lambda entityId=boss.entityId: _Heal(entityId),
                                             Config.HEAL_ANIMATION_DELAY))
        FxServer.Send(FxConfig.VOID_BLOSSOM_HEAL, bossPos, dim,
                      (source, MathLogic.VecAdd(bossPos, Config.HEAL_TARGET_OFFSET)))


def _Heal(entityId):
    boss = BossServer.GetBoss(entityId)
    if boss is not None:
        boss.CappedHeal(Config.HEAL_STRENGTH)


def _OnBroken(pos, dim):
    """onBroken: 周围 24 格里的禁壁按所在层预约剥落 (原作 scheduleBlockTick, 不存档)."""
    for offset in VoidBlossomLogic.VINE_DECAY_OFFSETS:
        wallPos = MathLogic.VecAdd(pos, offset)
        if _blockInfo.GetBlockNew(wallPos, dim)["name"] == Config.VINE_WALL:
            # 引擎事件里加入的世界事件下一个游戏刻才开始计时, 实测比原作 scheduleBlockTick 晚 1 tick, 这里减掉
            WorldServer.AddWorldEvent(TimedEvent(lambda wallPos=wallPos: _VineWallDecay(wallPos, dim),
                                                 VoidBlossomLogic.VineDecayDelay(offset[1]) - 1))


def _OnBlossomRemoved(pos, dim):
    _ages.pop(_Key(dim, pos), None)
    _OnBroken(pos, dim)


@Listen(Events.ServerBlockEntityTickEvent)
def ServerBlockEntityTickEvent(args):
    if args["blockName"] != Config.HEAL_BLOSSOM:
        return
    dim = args["dimension"]
    pos = (args["posX"], args["posY"], args["posZ"])
    key = _Key(dim, pos)
    age = _ages.get(key, 0)
    _ages[key] = age + 1
    if age % Config.HEAL_INTERVAL == 0:
        _HealNearby(pos, dim)


@Listen(Events.DestroyBlockEvent)
def DestroyBlockEvent(args):
    if args["fullName"] == Config.HEAL_BLOSSOM:
        _OnBlossomRemoved((args["x"], args["y"], args["z"]), args["dimensionId"])


# ---------- 禁壁 ----------

def _UpdateConnections(pos, dim, walls=()):
    """按四个相邻方块重算连接状态, 有变化时才写 (写状态会再触发相邻禁壁的更新, 结果不变即停).

    :param walls: 已知是禁壁的格子 (连向禁壁不看对面形状, 不用再读)
    """
    states = _blockState.GetBlockStates(pos, dim)
    if not states:
        return
    connections = {}
    for state, direction in Config.VINE_WALL_STATES:
        neighbor = MathLogic.VecAdd(pos, direction)
        if neighbor in walls:
            connections[state] = True
            continue
        name = _blockInfo.GetBlockNew(neighbor, dim)["name"]
        sideSolid = WorldServer.IsSideSolid(neighbor, dim, MathLogic.VecMul(direction, -1))
        connections[state] = VoidBlossomLogic.VineWallConnects(name, sideSolid)
    if any(states.get(state) != value for state, value in connections.items()):
        _blockState.SetBlockStates(pos, connections, dim)


def PlaceVineCage(cells, dim):
    """成批放禁壁 (开花的 24 格笼子, 无视原方块直接覆盖). 放置与写状态期间不响应禁壁自己的放置 / 邻居事件,
    放完逐格按四邻算一次连接, 再让笼外水平相邻的已有禁壁各重算一次. 连接只取决于邻居的名字与形状,
    所以结果与逐格放置时事件连锁收敛到的状态相同, 只是省去了中间的重复计算.

    :param list cells: 禁壁方块坐标
    :param int dim: 维度
    """
    walls = frozenset(cells)
    _busy[0] = True
    try:
        for pos in cells:
            _blockInfo.SetBlockNew(pos, _VINE_WALL, 0, dim)
        for pos in cells:
            _UpdateConnections(pos, dim, walls)
    finally:
        _busy[0] = False
    outside = set(MathLogic.VecAdd(pos, direction) for pos in cells for _, direction in Config.VINE_WALL_STATES)
    for pos in outside - walls:
        if _blockInfo.GetBlockNew(pos, dim)["name"] == Config.VINE_WALL:
            _UpdateConnections(pos, dim)


def _VineWallDecay(pos, dim):
    """禁壁方块刻 (VineWallBlock.scheduledTick): 不掉落地破坏; 到时已不是禁壁时不触发."""
    if _blockInfo.GetBlockNew(pos, dim)["name"] == Config.VINE_WALL:
        WorldServer.BreakBlock(pos, dim)


# ---------- 两种方块共用的事件 ----------

@Listen(Events.ServerPlaceBlockEntityEvent)
def ServerPlaceBlockEntityEvent(args):
    # 玩家放置, /setblock, SetBlockNew 都会触发 (P14 实测)
    name = args["blockName"]
    pos = (args["posX"], args["posY"], args["posZ"])
    dim = args["dimension"]
    if name == Config.HEAL_BLOSSOM:
        _ages.pop(_Key(dim, pos), None)
    elif name == Config.VINE_WALL and not _busy[0]:
        _UpdateConnections(pos, dim)


@Listen(Events.BlockNeighborChangedServerEvent)
def BlockNeighborChangedServerEvent(args):
    name = args["blockName"]
    pos = (args["posX"], args["posY"], args["posZ"])
    neighbor = (args["neighborPosX"], args["neighborPosY"], args["neighborPosZ"])
    dim = args["dimensionId"]
    if name == Config.VINE_WALL:
        if neighbor[1] == pos[1] and not _busy[0]:
            _UpdateConnections(pos, dim)
    elif name == Config.HEAL_BLOSSOM:
        # getStateForNeighborUpdate: 只看下方方块, 不再盖住顶面中心时变空气并触发 onBroken
        below = MathLogic.VecAdd(pos, _DOWN)
        if neighbor == below and not WorldServer.CoversTopCenter(below, dim):
            _blockInfo.SetBlockNew(pos, _AIR_BLOCK, 0, dim)
            _OnBlossomRemoved(pos, dim)
