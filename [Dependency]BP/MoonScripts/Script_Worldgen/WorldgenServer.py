# -*- coding: utf-8 -*-
"""结构生成, 登记与定位 (P09).

区块完成生成 (ChunkGeneratedServerEvent, 含装饰) 时, 按原作 random_spread 找出它属于哪个结构的占地;
占地区块全部完成生成且同时加载时放置结构. 装模组前就存在的区块不会再触发该事件, 占地含这种区块的结构因此整座不生成.
群系用 GetBiomeName 判定 (对未生成的区块也有效), 定位不必生成区块, 同步返回.

结构记录 (dict, 只读): type, dim, chunk [起点区块 x, z], box [minX, minY, minZ, maxX, maxY, maxZ] (含端点, 原作结构包围盒;
虚空之花洞窟与实际写入的范围不同), pieces [[结构名, 原点 [x, y, z], Java 旋转序号, 包围盒]];
结构内坐标用 WorldgenLogic.LocalToWorld(原点, 旋转, 坐标) 换算.
"""
import math

from ..QuModLibs.Server import *
from ..Config import Worldgen as Config
from ..Config import Blocks as BlocksConfig
from .. import serverUtil
from . import WorldgenLogic

_PLACED_KEY = "moon_structures"
_PENDING_KEY = "moon_structure_chunks"
# 判定群系的高度: 高于地形, 取到的是地表群系而不是洞穴群系
_BIOME_SAMPLE_Y = 256

_gameComp = compFactory.CreateGame(levelId)
_extraDataComp = compFactory.CreateExtraData(levelId)
_chunkSource = compFactory.CreateChunkSource(levelId)
_blockInfo = compFactory.CreateBlockInfo(levelId)
_biomeComp = compFactory.CreateBiome(levelId)

_seed = _gameComp.GetSeed()


def _GroupTypesByDim():
    result = {}
    for structureType in sorted(Config.STRUCTURES):
        definition = Config.STRUCTURES[structureType]
        if "start" in definition or "caverns" in definition:
            result.setdefault(definition["dim"], []).append(structureType)
    return result


# 维度 -> 有生成逻辑的结构类型
_typesByDim = _GroupTypesByDim()

# 区域键 (类型, 区域 x, 区域 z) -> WorldgenLogic.StructurePlan; 只由种子决定
_plans = {}
# 区域键 -> 是否满足外岛 / 群系条件; 只由种子决定, 不存档
_viable = {}
# (维度, 区块 x, 区块 z) -> [包围盒与该区块相交的结构记录]
_chunkIndex = {}
# 占地已全部完成生成, 等占地区块同时加载后放置的区域键
_ready = set()
# 下一游戏刻检查能否放置的区域键
_toCheck = set()


def _KeyText(key):
    return "%s:%d:%d" % key


def _ParseKey(text):
    structureType, regionX, regionZ = text.split(":")
    return str(structureType), int(regionX), int(regionZ)


def _LoadSaved(dataKey):
    saved = _extraDataComp.GetExtraData(dataKey)
    return dict((_ParseKey(text), value) for text, value in saved.iteritems()) if isinstance(saved, dict) else {}


def _Index(record):
    box = record["box"]
    for chunkX in xrange(box[0] >> 4, (box[3] >> 4) + 1):
        for chunkZ in xrange(box[2] >> 4, (box[5] >> 4) + 1):
            _chunkIndex.setdefault((record["dim"], chunkX, chunkZ), []).append(record)


def _GetPlan(key):
    plan = _plans.get(key)
    if plan is None:
        definition = Config.STRUCTURES[key[0]]
        startChunk = WorldgenLogic.PotentialStartChunk(_seed, key[1], key[2], definition)
        planClass = WorldgenLogic.CavernPlan if "caverns" in definition else WorldgenLogic.StructurePlan
        plan = _plans[key] = planClass(definition, _seed, startChunk)
    return plan


def _IsViable(key):
    """区域的结构是否满足外岛 / 群系条件 (原作在拼图起始点判定群系, 这里取其上空的地表群系, 与定位一致)."""
    viable = _viable.get(key)
    if viable is None:
        plan = _GetPlan(key)
        definition = plan.definition
        biomes = definition["biomes"]
        viable = ((not definition["outerEndOnly"] or WorldgenLogic.IsOuterEnd(plan.centerX, plan.centerZ))
                  and (biomes is None or _biomeComp.GetBiomeName((plan.centerX, _BIOME_SAMPLE_Y, plan.centerZ),
                                                                 definition["dim"]) in biomes))
        _viable[key] = viable
    return viable


# 区域键 -> 结构记录
_placed = _LoadSaved(_PLACED_KEY)
# 区域键 -> 装模组后已完成生成的占地区块 {(区块 x, 区块 z)}
_pending = dict((key, set(tuple(chunk) for chunk in chunks)) for key, chunks in _LoadSaved(_PENDING_KEY).iteritems())


def _RestoreState():
    for record in _placed.itervalues():
        _Index(record)
    for key, fresh in _pending.iteritems():
        if fresh.issuperset(_GetPlan(key).IterFootprintChunks()):
            _ready.add(key)
    _QueueCheck(_ready)


def _SavePending():
    _extraDataComp.SetExtraData(_PENDING_KEY, dict(
        (_KeyText(key), [list(chunk) for chunk in fresh]) for key, fresh in _pending.iteritems()))


def _SurfaceY(x, z, dim):
    """近似 WORLD_SURFACE_WG 的最高方块 y (区块需已加载)."""
    bottomY = BlocksConfig.MIN_BUILD_HEIGHT[dim]
    top = _blockInfo.GetTopBlockHeight((x, z), dim)
    if top is None:
        return bottomY - 1
    biome = _biomeComp.GetBiomeName((x, top, z), dim)

    def BlockAt(y):
        pos = (x, y, z)
        box = _blockInfo.GetBlockCollision(pos, dim)
        noShape = box["min"] == box["max"] and _blockInfo.GetLiquidBlock(pos, dim) is None
        return _blockInfo.GetBlockNew(pos, dim)["name"], noShape

    return WorldgenLogic.ApproximateWgSurface(top, bottomY, BlockAt, biome)


def _Place(key, plan):
    """放置结构并登记; 之后该区域不再判定. 设常加载失败时留在待放置, 等下次区块加载再试."""
    dim = plan.definition["dim"]
    surfaceY = _SurfaceY(plan.centerX, plan.centerZ, dim) if plan.definition["projectToSurface"] else 0
    resolved = plan.ResolvePieces(plan.StartY(surfaceY + 1), BlocksConfig.MAX_BUILD_HEIGHT[dim])
    whole = WorldgenLogic.BoxUnion([piece[3] for piece in resolved])
    # 指定维度的 PlaceStructure 只在常加载区块生效 (实测已加载的普通区块返回 True 但不放置); 区块已加载, 设上即生效
    areaKey = "moon_%s" % _KeyText(key)
    _chunkSource.DeleteArea(areaKey)  # 清掉上次中断残留的同名区域, 否则添加失败
    if not _chunkSource.SetAddArea(areaKey, dim, (whole[0], 0, whole[2]), (whole[3], 0, whole[5])):
        _ready.add(key)
        return
    pieces = []
    for piece in resolved:
        name, origin, rotation, _ = piece
        # 基岩以 pos 为枢轴旋转 (实测同 Java 绕原点变换), 所以传结构件原点而不是包围盒最小角
        if _gameComp.PlaceStructure(None, tuple(origin), name, dim, WorldgenLogic.BEDROCK_ROTATION[rotation]):
            pieces.append(piece)
    _chunkSource.DeleteArea(areaKey)
    del _pending[key]
    _SavePending()
    if pieces:
        record = {"type": key[0], "dim": dim, "chunk": list(plan.startChunk),
                  "box": list(plan.StructureBox([piece[3] for piece in pieces])), "pieces": pieces}
        _placed[key] = record
        _Index(record)
        _extraDataComp.SetExtraData(_PLACED_KEY, dict((_KeyText(k), r) for k, r in _placed.iteritems()))


def _CheckTick():
    """占地区块都已加载的待放置区域: 放置. 逐个出队, 某个出错时剩下的下一刻继续."""
    while _toCheck:
        key = _toCheck.pop()
        plan = _GetPlan(key)
        dim = plan.definition["dim"]
        if key in _ready and all(_chunkSource.CheckChunkState(dim, (chunkX * 16, 0, chunkZ * 16))
                                 for chunkX, chunkZ in plan.IterFootprintChunks()):
            _ready.discard(key)
            _Place(key, plan)
    serverUtil.RemoveGameTick(_CheckTick)


def _QueueCheck(keys):
    """下一游戏刻再检查 (区块加载 / 生成事件当刻还不宜放置结构)."""
    if keys:
        _toCheck.update(keys)
        serverUtil.AddGameTick(_CheckTick)


def _KeysCovering(dim, chunk):
    """占地包含该区块, 尚未放置且满足条件的区域键."""
    reach = Config.FOOTPRINT_REACH_CHUNKS
    for structureType in _typesByDim.get(dim, ()):
        spacing = Config.STRUCTURES[structureType]["spacing"]
        # spacing > 2 * reach: 两端所在区域已含中间所在区域
        regions = set(WorldgenLogic.RegionOf(chunk[0] + dx, chunk[1] + dz, spacing)
                      for dx in (-reach, reach) for dz in (-reach, reach))
        for regionX, regionZ in regions:
            key = (structureType, regionX, regionZ)
            if key not in _placed and _GetPlan(key).ContainsChunk(*chunk) and _IsViable(key):
                yield key


@Listen(Events.ChunkGeneratedServerEvent)
def ChunkGeneratedServerEvent(args):
    """区块完成生成: 记入所属结构的占地; 占地全部完成时等加载后放置."""
    chunk = (args["chunkPosX"], args["chunkPosZ"])
    completed = []
    changed = False
    for key in _KeysCovering(args["dimension"], chunk):
        fresh = _pending.setdefault(key, set())
        fresh.add(chunk)
        changed = True
        if fresh.issuperset(_GetPlan(key).IterFootprintChunks()):
            _ready.add(key)
            completed.append(key)
    if changed:
        _SavePending()
    _QueueCheck(completed)


@Listen(Events.ChunkLoadedServerEvent)
def ChunkLoadedServerEvent(args):
    """待放置区域的占地区块重新加载时再检查一次."""
    dim = args["dimension"]
    chunkX = args["chunkPosX"]
    chunkZ = args["chunkPosZ"]
    _QueueCheck([key for key in _ready
                 if Config.STRUCTURES[key[0]]["dim"] == dim and _GetPlan(key).ContainsChunk(chunkX, chunkZ)])


@Listen(Events.ServerSpawnMobEvent)
def ServerSpawnMobEvent(args):
    """结构包围盒内取消怪物的自然生成 (原作 spawn_overrides.monster = []); 脚本生成的 identifier 带 custom 前缀, 不受影响."""
    if args["identifier"] not in Config.NO_SPAWN_MONSTERS:
        return
    pos = (int(math.floor(args["x"])), int(math.floor(args["y"])), int(math.floor(args["z"])))
    for record in _chunkIndex.get((args["dimensionId"], pos[0] >> 4, pos[2] >> 4), ()):
        if WorldgenLogic.BoxContains(record["box"], pos):
            args["cancel"] = True
            return


_RestoreState()


# ---------- 对外接口 ----------

LOCATE_PENDING = "pending"


def LocateRegions(structureType, pos, radius):
    """Locate 的区域枚举 (生成器); 跨刻续查时由调用方持有并传回 Locate, 已枚举过的区域不再重走."""
    spacing = Config.STRUCTURES[structureType]["spacing"]
    regionX, regionZ = WorldgenLogic.RegionOf(int(math.floor(pos[0])) >> 4, int(math.floor(pos[2])) >> 4, spacing)
    return WorldgenLogic.IterLocateRegions(regionX, regionZ, radius)


def Locate(structureType, dim, pos, radius, budget=None, regions=None):
    """定位结构 (world.locateStructure(..., skipReferenced = false)).

    按原作环形顺序枚举区域, 返回第一个会生成该结构的区域 (同一环不比较距离, 同原作); 尚未生成的结构也能找到.

    :param str structureType: Config.Worldgen 的结构类型
    :param int dim: 搜索所在维度; 与结构维度不同时找不到
    :param tuple pos: 搜索中心
    :param int radius: 搜索半径 (区域环数)
    :param int budget: 本次最多评估的新区域数 (已缓存的不计); 不传时为 Config.LOCATE_MAX_EVALUATIONS, 用完视为找不到
    :param regions: 上次返回 LOCATE_PENDING 时用的 LocateRegions 生成器, 传回来接着查; 不传时从头枚举
    :return: 起点区块最小角 (x, 0, z); 找不到为 None; 传了 budget 且用完时为 LOCATE_PENDING
    """
    if structureType not in _typesByDim.get(dim, ()):
        return None
    exhausted = None if budget is None else LOCATE_PENDING
    if budget is None:
        budget = Config.LOCATE_MAX_EVALUATIONS
    for _, x, z in regions or LocateRegions(structureType, pos, radius):
        key = (structureType, x, z)
        if key in _placed:
            return WorldgenLogic.LocatePos(*_placed[key]["chunk"])
        isNew = key not in _viable
        if _IsViable(key):
            return WorldgenLogic.LocatePos(*_GetPlan(key).startChunk)
        # 评估完再计数: 用完时这个区域已处理, 生成器可以直接接着用
        if isNew:
            budget -= 1
            if budget <= 0:
                return exhausted
    return None


def GetStructureAt(structureType, dim, pos):
    """原作 structureAccessor.getStructureAt: 坐标所在的该类型结构 (按整体包围盒).

    :param tuple pos: 坐标 (可为小数, 按所在方块判定)
    :return: 结构记录; 不在该类型结构内为 None
    """
    blockPos = tuple(int(math.floor(c)) for c in pos)
    for record in _chunkIndex.get((dim, blockPos[0] >> 4, blockPos[2] >> 4), ()):
        if record["type"] == structureType and WorldgenLogic.BoxContains(record["box"], blockPos):
            return record
    return None


def IterStructures(structureType):
    """已生成的该类型结构记录 (list, 调用方可跨刻持有)."""
    return [record for record in _placed.itervalues() if record["type"] == structureType]
