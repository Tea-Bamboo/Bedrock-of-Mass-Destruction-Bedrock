# -*- coding: utf-8 -*-
"""多段功能方块 (镇压之杖 MobWardBlock 3 段, 爆裂激化器 MonolithBlock 2 段) 的共用服务端逻辑:
放置检查与补齐上方各段, 相邻段缺失时级联拆除 (只有底段掉落 1 个), 创造模式不掉落, 方块实体 tick 时登记位置缓存."""
from ..QuModLibs.Server import *
from ..Config import Blocks as Config
from ..Script_Common import WorldServer
from . import MultiBlockLogic

_CREATIVE = enum.GameType.Creative
_DEFAULT_BUILD_TOP = 256

_blockInfo = compFactory.CreateBlockInfo(levelId)
_blockState = compFactory.CreateBlockState(levelId)

# 脚本自己摆放 / 拆除各段期间忽略邻居变化事件 (中间状态会被误判为缺段)
_busy = [False]


def _PartIndex(pos, dim, name, parts):
    """pos 处为 name 时返回其段号, 否则 None."""
    if _blockInfo.GetBlockNew(pos, dim)["name"] != name:
        return None
    part = (_blockState.GetBlockStates(pos, dim) or {}).get(Config.PART_STATE)
    return parts.index(part) if part in parts else None


def _CanPlace(name, height, pos, dim):
    """getPlacementState + canPlaceAt: 整根在世界内, 上方各格可替换, 下方顶面完整."""
    x, y, z = pos
    if not MultiBlockLogic.FitsHeight(y, height, Config.MAX_BUILD_HEIGHT.get(dim, _DEFAULT_BUILD_TOP),
                                      Config.MULTI_BLOCK_MAX_BASE_Y.get(name)):
        return False
    if not all(WorldServer.IsOpenBlock((x, y + i, z), dim) for i in xrange(1, height)):
        return False
    return WorldServer.IsTopSolid((x, y - 1, z), dim)


@Listen(Events.ServerEntityTryPlaceBlockEvent)
def ServerEntityTryPlaceBlockEvent(args):
    parts = Config.MULTI_BLOCK_PARTS.get(args["fullName"])
    if parts is not None and not _CanPlace(args["fullName"], len(parts), (args["x"], args["y"], args["z"]),
                                           args["dimensionId"]):
        args["cancel"] = True


@Listen(Events.EntityPlaceBlockAfterServerEvent)
def EntityPlaceBlockAfterServerEvent(args):
    """getPlacementState 的朝向与 onPlaced: 底段写入放置者的水平朝向, 再自下而上放其余各段 (同朝向)."""
    name = args["fullName"]
    parts = Config.MULTI_BLOCK_PARTS.get(name)
    if parts is None:
        return
    x, y, z = args["x"], args["y"], args["z"]
    dim = args["dimensionId"]
    rot = compFactory.CreateRot(args["entityId"]).GetRot()
    facing = MultiBlockLogic.HorizontalFacing(rot[1]) if rot else "north"
    _busy[0] = True
    try:
        _blockState.SetBlockStates((x, y, z), {Config.FACING_STATE: facing, Config.PART_STATE: parts[0]}, dim)
        for i in xrange(1, len(parts)):
            _blockInfo.SetBlockNew((x, y + i, z), {"name": name, "aux": 0}, 0, dim)
            _blockState.SetBlockStates((x, y + i, z), {Config.FACING_STATE: facing, Config.PART_STATE: parts[i]},
                                       dim)
    finally:
        _busy[0] = False


@Listen(Events.BlockNeighborChangedServerEvent)
def BlockNeighborChangedServerEvent(args):
    """getStateForNeighborUpdate: 上下相邻的段不对时变空气 (带掉落, 只有底段的战利品表有物品), 其余方向不管."""
    name = args["blockName"]
    parts = Config.MULTI_BLOCK_PARTS.get(name)
    if parts is None or _busy[0]:
        return
    pos = (args["posX"], args["posY"], args["posZ"])
    dy = args["neighborPosY"] - pos[1]
    if args["neighborPosX"] != pos[0] or args["neighborPosZ"] != pos[2] or abs(dy) != 1:
        return
    dim = args["dimensionId"]
    index = _PartIndex(pos, dim, name, parts)
    if index is None:
        return
    neighbor = (pos[0], pos[1] + dy, pos[2])
    expected = MultiBlockLogic.ExpectedNeighbor(index, len(parts), dy)
    # 底段下方, 顶段上方不要求 (原作 canPlaceAt 只在放置时检查, 拆掉下方方块后悬空保留)
    if expected is not None and _PartIndex(neighbor, dim, name, parts) != expected:
        WorldServer.BreakBlock(pos, dim, True)


@Listen(Events.ServerPlayerTryDestroyBlockEvent)
def ServerPlayerTryDestroyBlockEvent(args):
    """创造模式破坏非底段时 (MobWardBlock.onBreak / VanillaCopies.onBreakInCreative), 先不掉落地拆掉其余各段."""
    name = args["fullName"]
    parts = Config.MULTI_BLOCK_PARTS.get(name)
    if parts is None or GameComp.GetPlayerGameType(args["playerId"]) != _CREATIVE:
        return
    x, y, z = args["x"], args["y"], args["z"]
    dim = args["dimensionId"]
    index = _PartIndex((x, y, z), dim, name, parts)
    if not index:
        return
    _busy[0] = True
    try:
        for i in xrange(len(parts)):
            pos = (x, y - index + i, z)
            if i != index and _PartIndex(pos, dim, name, parts) == i:
                WorldServer.BreakBlock(pos, dim)
    finally:
        _busy[0] = False


@Listen(Events.ServerBlockEntityTickEvent)
def ServerBlockEntityTickEvent(args):
    if args["blockName"] in Config.MULTI_BLOCK_PARTS:
        WorldServer.CacheBlock((args["posX"], args["posY"], args["posZ"]), args["dimension"], args["blockName"])
