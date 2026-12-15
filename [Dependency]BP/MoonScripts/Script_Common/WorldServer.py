# -*- coding: utf-8 -*-
"""服务端世界工具: 世界级调度器, 方块判定与破坏, 功能方块位置缓存, 生成谓词, 玩家位置历史, 速度, 击退与伤害, 爆炸, 经验球."""
import math
import random

from ..QuModLibs.Server import *
from ..Config import Blocks as Config
from .. import serverUtil
from . import MathLogic, WorldLogic
from .EventLogic import EventScheduler

_AIR_BLOCK = {"name": Config.AIR, "aux": 0}
# SetBlockNew 的 oldBlockHandling: 1 为销毁 (带原版破坏粒子, 声音, 掉落; 掉落物同步生成)
_DESTROY = 1
# SetMobKnockback 的水平速度增量 = normalize(xd, zd) * power * 0.4 (实测)
_KNOCKBACK_POWER_SCALE = 0.4
# Java takeKnockback: 着地时竖直速度不超过 0.4
_KNOCKBACK_MAX_Y = 0.4
# 碰撞盒坐标是 float, 比较整格边界时留余量
_EPS = 1e-4
_ENTITY_ATTACK = "entity_attack"
_PLAYER = "minecraft:player"
_ITEM = "minecraft:item"
_XP_ORB = "minecraft:xp_orb"
_MOB = enum.EntityType.Mob
_ARMOR = enum.ItemPosType.ARMOR
_ARMOR_SLOTS = 4
_INVISIBILITY = "invisibility"

_blockInfo = compFactory.CreateBlockInfo(levelId)
_blockState = compFactory.CreateBlockState(levelId)
_chunkSource = compFactory.CreateChunkSource(levelId)
_itemComp = compFactory.CreateItem(levelId)
_explosionComp = compFactory.CreateExplosion(levelId)

_worldEvents = EventScheduler()
_playerHistory = {}
_blockCache = WorldLogic.BlockCache()
# CreateExplosion 进行中的爆炸中心
_scriptExplosion = [None]


# ---------- 世界级调度器 ----------

def AddWorldEvent(event):
    """加入服务端世界级事件 (原作 WorldEventScheduler, 不持久化); 队列非空时才挂游戏刻.

    :param event: TimedEvent / Event / EventSeries 等
    """
    _worldEvents.AddEvent(event)
    serverUtil.AddGameTick(_WorldGameTick)


def _WorldGameTick():
    _worldEvents.UpdateEvents()
    if _worldEvents.IsEmpty():
        serverUtil.RemoveGameTick(_WorldGameTick)


# ---------- 方块 ----------

def _BlockName(pos, dim):
    return _blockInfo.GetBlockNew(pos, dim)["name"]


def _BlockStates(pos, dim):
    return _blockState.GetBlockStates(pos, dim) or {}


def _Floor(pos):
    return tuple(int(math.floor(c)) for c in pos)


def _MobGriefing():
    return GameComp.GetGameRulesInfoServer()["cheat_info"]["mob_griefing"]


def MobLoot():
    """游戏规则 mobLoot (生物掉落) 是否开启."""
    return GameComp.GetGameRulesInfoServer()["option_info"]["mob_loot"]


def BlockNameReader(dim):
    """逐格读方块名的函数 name(方块坐标), 给 WorldLogic.FindGroundBelow 等按名字判定的循环用; 未加载区块按空气.

    :param int dim: 维度
    :return: function
    """
    getBlock = _blockInfo.GetBlockNew
    return lambda pos: getBlock(pos, dim)["name"]


def IsTopSolid(pos, dim, name=None):
    """方块顶面是否完整实心 (Java isSideSolid(UP, FULL)).

    按碰撞外接盒判断 (x, z 覆盖整格且顶到 y + 1), 再按 Config.Blocks 的例外表和楼梯朝向修正.

    :param tuple pos: 方块坐标 (int)
    :param int dim: 维度
    :param str|None name: 已读到的方块名, None 时现读
    :return: bool
    """
    return _TopCovers(pos, dim, 0.0, 1.0, name)


def CoversTopCenter(pos, dim):
    """方块顶面是否盖住中心 2x2 像素 (Java sideCoversSmallSquare(UP)), 判定方式同 IsTopSolid.

    :param tuple pos: 方块坐标 (int)
    :param int dim: 维度
    :return: bool
    """
    return _TopCovers(pos, dim, 7 / 16.0, 9 / 16.0)


def _TopCovers(pos, dim, low, high, name=None):
    if name is None:
        name = _BlockName(pos, dim)
    if name in Config.TOP_SOLID:
        return True
    if name == Config.AIR or name in Config.TOP_NOT_SOLID:
        return False
    if name.endswith("_stairs"):
        return bool(_BlockStates(pos, dim).get("upside_down_bit"))
    return _CollisionCoversFace(pos, dim, MathLogic.Y_AXIS, low, high)


def IsSideSolid(pos, dim, face):
    """方块某个侧面是否完整实心 (Java isSideSolidFullSquare).

    按碰撞外接盒判断, 例外表沿用 IsTopSolid 的 (树叶等算不完整, 灵魂沙, 泥巴算完整).

    :param tuple pos: 方块坐标 (int)
    :param int dim: 维度
    :param tuple face: 该面的外法向 (单位轴向量)
    :return: bool
    """
    # shortcut: 楼梯, 堆肥桶等侧面形状随朝向或不规则的方块按外接盒算, 需要精确时按方块状态补表
    name = _BlockName(pos, dim)
    if name in Config.TOP_SOLID:
        return True
    if name == Config.AIR or name in Config.TOP_NOT_SOLID:
        return False
    return _CollisionCoversFace(pos, dim, face, 0.0, 1.0)


def _CollisionCoversFace(pos, dim, face, low, high):
    """碰撞外接盒是否顶到 face 方向的方块边界, 且在另两轴上覆盖方块内的 [low, high] 区间."""
    box = _blockInfo.GetBlockCollision(pos, dim)
    boxLow, boxHigh = box["min"], box["max"]
    for axis in xrange(3):
        start = pos[axis]
        if face[axis] > 0:
            covered = boxHigh[axis] >= start + 1 - _EPS
        elif face[axis] < 0:
            covered = boxLow[axis] <= start + _EPS
        else:
            covered = boxLow[axis] <= start + low + _EPS and boxHigh[axis] >= start + high - _EPS
        if not covered:
            return False
    return True


def IsOpenBlock(pos, dim, name=None):
    """方块是否可被直接替换 (原作 isOpenBlock, 即 Java canReplace 且手持为空).

    原作虚空之花地刺与孢子球另把苔藓地毯算作可替换, 由调用方自行加上.

    :param tuple pos: 方块坐标 (int)
    :param int dim: 维度
    :param str|None name: 已读到的方块名, None 时现读
    :return: bool
    """
    if name is None:
        name = _BlockName(pos, dim)
    if name == Config.SNOW_LAYER:
        return _BlockStates(pos, dim).get("height") == 0
    return name in Config.REPLACEABLE


def IsAir(pos, dim):
    """方块是否为空气 (Java isAir); 未加载区块按空气 (引擎返回空气)."""
    return _BlockName(pos, dim) == Config.AIR


def IsSolidBlock(pos, dim):
    """完整不透明方块 (Java isSolidBlock): 碰撞外接盒为整格, 且不在 Config.Blocks.NOT_SOLID_BLOCK 例外表里.

    :param tuple pos: 方块坐标 (int)
    :param int dim: 维度
    :return: bool
    """
    name = _BlockName(pos, dim)
    if name == Config.AIR or name in Config.NOT_SOLID_BLOCK or name.endswith(Config.NOT_SOLID_BLOCK_SUFFIXES):
        return False
    box = _blockInfo.GetBlockCollision(pos, dim)
    low, high = box["min"], box["max"]
    return all(abs(low[i] - pos[i]) < _EPS and abs(high[i] - pos[i] - 1) < _EPS for i in xrange(3))


def IsUnbreakable(pos, dim):
    """不可破坏方块 (Java 硬度 < 0), 按 Config.Blocks.UNBREAKABLE 判定表."""
    return _BlockName(pos, dim) in Config.UNBREAKABLE


def CacheBlock(pos, dim, name):
    """登记已加载的功能方块 (ChunkCacheBlockEntity.tick), 由方块实体 tick 调用, 重复登记无影响; 不存档.

    :param tuple pos: 方块坐标 (int)
    :param int dim: 维度
    :param str name: 方块名
    """
    _blockCache.Add(dim, name, pos)


def CachedBlockNear(pos, dim, name):
    """floor(pos) 三轴距离都 < 64 内是否有登记过且仍在原位的 name 方块 (MobWardBlock.canSpawn, MonolithBlock.getExplosionPower).

    :param tuple pos: 位置, 可为小数
    :param int dim: 维度
    :param str name: 方块名
    :return: bool
    """
    return _blockCache.AnyNear(dim, name, pos, Config.BLOCK_CACHE_RANGE, lambda p: _BlockName(p, dim) == name)


def CachedBlocks(dim, name):
    """登记过且仍在原位的 name 方块坐标列表 (已不在原位的移除).

    :param int dim: 维度
    :param str name: 方块名
    :return: list
    """
    return _blockCache.Existing(dim, name, lambda p: _BlockName(p, dim) == name)


def HasCachedBlocks(name):
    """任一维度是否还有登记的 name 方块 (未确认是否仍在原位)."""
    return _blockCache.HasAny(name)


def FindGroundBelow(pos, dim):
    """自 pos 向下找第一个顶面完整实心的方块 (ModUtils.kt findGroundBelow).

    :param tuple pos: 起始方块坐标 (int)
    :param int dim: 维度
    :return: 方块坐标; 找不到时为 (x, 维度最低建筑高度, z)
    """
    bottomY = Config.MIN_BUILD_HEIGHT.get(dim, 0)
    return WorldLogic.FindGroundBelow(pos, bottomY, BlockNameReader(dim), lambda p, name: IsTopSolid(p, dim, name))


def TopMotionBlocking(x, z, dim):
    """高度图 MOTION_BLOCKING_NO_LEAVES (world.getTopPosition): 该列最高的 "有碰撞箱或含液体, 且不是树叶" 的方块之上一格.

    :param int x: 方块 x
    :param int z: 方块 z
    :param int dim: 维度
    :return: 方块坐标 (x, y, z); 整列都不满足时 y 为维度最低建筑高度
    """
    bottomY = Config.MIN_BUILD_HEIGHT.get(dim, 0)
    top = _blockInfo.GetTopBlockHeight((x, z), dim)
    shapes = BlockShapes(dim)
    for y in xrange(top if top is not None else bottomY - 1, bottomY - 1, -1):
        collision, liquid = shapes.Get((x, y, z))
        if (collision is not None or liquid) and not _BlockName((x, y, z), dim).endswith(Config.LEAVES_SUFFIXES):
            return (x, y + 1, z)
    return (x, bottomY, z)


def BreakBlock(pos, dim, drop=False):
    """破坏方块, 带原版破坏粒子与声音 (World.breakBlock).

    纯液体不变 (Java 把它放回自身流体); 含水方块破坏后留下水.
    不掉落时只去掉方块本身的掉落, 箱子等容器的内容物照常散落 (见 Config.Blocks.SCATTER_CONTAINERS).

    :param tuple pos: 方块坐标 (int)
    :param int dim: 维度
    :param bool drop: 是否掉落方块本身
    :return: 是否破坏了方块; 空气与纯液体为 False
    """
    name = _BlockName(pos, dim)
    if name == Config.AIR or name in Config.LIQUIDS:
        return False
    if drop:
        return bool(_blockInfo.SetBlockNew(pos, _AIR_BLOCK, _DESTROY, dim))
    return _BreakWithoutDrops([(pos, name)], dim, pos, pos) > 0


def DestroyBlocks(box, dim):
    """破坏盒内方块, 不掉落 (VanillaCopies.kt destroyBlocks, 即末影龙破坏方块).

    跳过空气, 火与纯液体; mobGriefing 关闭或方块属于 WITHER_IMMUNE 时不破坏.

    :param tuple box: 盒体 (minX, minY, minZ, maxX, maxY, maxZ), 覆盖 floor(min)..floor(max) 的方块
    :param int dim: 维度
    :return: 是否有方块因 mobGriefing 或 WITHER_IMMUNE 没被破坏 (原作返回值)
    """
    low = _Floor(box[:3])
    high = _Floor(box[3:])
    griefing = _MobGriefing()
    blocked = False
    targets = []
    for x in xrange(low[0], high[0] + 1):
        for y in xrange(low[1], high[1] + 1):
            for z in xrange(low[2], high[2] + 1):
                pos = (x, y, z)
                name = _BlockName(pos, dim)
                if name == Config.AIR or name == Config.FIRE:
                    continue
                if not griefing or name in Config.WITHER_IMMUNE:
                    blocked = True
                elif name not in Config.LIQUIDS:
                    targets.append((pos, name))
    if targets:
        _BreakWithoutDrops(targets, dim, low, high)
    return blocked


def _BreakWithoutDrops(targets, dim, low, high):
    """销毁方块后删掉这次新出现的掉落物, 再放回 SCATTER_CONTAINERS 的内容物.

    :param list targets: [(方块坐标, 方块名)]
    :param tuple low: 包住全部方块的最小方块坐标
    :param tuple high: 包住全部方块的最大方块坐标
    :return: 破坏成功的方块数
    """
    # 掉落物生成在方块格内, 外扩 1 格足够
    start = (low[0] - 1, low[1] - 1, low[2] - 1)
    end = (high[0] + 2, high[1] + 2, high[2] + 2)
    before = set(GameComp.GetEntitiesInSquareArea(None, start, end, dim))
    contents = []
    broken = 0
    for pos, name in targets:
        items = _ContainerItems(pos, name, dim)
        if _blockInfo.SetBlockNew(pos, _AIR_BLOCK, _DESTROY, dim):
            broken += 1
            contents.extend((pos, item) for item in items)
    for entityId in GameComp.GetEntitiesInSquareArea(None, start, end, dim):
        if entityId not in before and compFactory.CreateEngineType(entityId).GetEngineTypeStr() == _ITEM:
            DestroyEntity(entityId)
    for pos, item in contents:
        System.CreateEngineItemEntity(item, dim, (pos[0] + 0.5, pos[1] + 0.5, pos[2] + 0.5))
    return broken


def _ContainerItems(pos, name, dim):
    if name not in Config.SCATTER_CONTAINERS:
        return []
    items = (_itemComp.GetContainerItem(pos, slot, dim, True) for slot in xrange(_itemComp.GetContainerSize(pos, dim)))
    return [item for item in items if item]


# ---------- 碰撞与射线 ----------

class BlockShapes(object):
    """按格缓存方块的碰撞外接盒与是否含液体; 同一 tick 内多次碰撞 / 射线查询时共用一个实例."""

    def __init__(self, dim):
        self.dim = dim
        self._cache = {}

    def Get(self, pos):
        """
        :param tuple pos: 方块坐标 (int)
        :return: (碰撞外接盒或 None, 是否含液体); 未加载区块按空气
        """
        info = self._cache.get(pos)
        if info is None:
            if _BlockName(pos, self.dim) == Config.AIR:
                info = (None, False)
            else:
                collision = _blockInfo.GetBlockCollision(pos, self.dim)
                low, high = collision["min"], collision["max"]
                info = (tuple(low) + tuple(high) if low != high else None,
                        _blockInfo.GetLiquidBlock(pos, self.dim) is not None)
            self._cache[pos] = info
        return info


def BoxHitsBlocks(box, shapes):
    """盒体是否与方块碰撞箱重叠 (World.isSpaceEmpty 的方块部分). 每格按一个外接盒; 下方一层也检查, 以覆盖高 1.5 格的栅栏和墙.

    :param tuple box: 盒体
    :param BlockShapes shapes: 方块缓存
    :return: bool
    """
    for x in xrange(int(math.floor(box[0])), int(math.floor(box[3])) + 1):
        for z in xrange(int(math.floor(box[2])), int(math.floor(box[5])) + 1):
            for y in xrange(int(math.floor(box[1])) - 1, int(math.floor(box[4])) + 1):
                collision = shapes.Get((x, y, z))[0]
                if collision is not None and MathLogic.BoxIntersects(box, collision):
                    return True
    return False


def SegmentBlocked(start, end, shapes, fluids=False):
    """线段是否被方块碰撞箱挡住 (world.raycast 的 COLLIDER, 结果不是 MISS); 起点在碰撞箱内也算.

    :param tuple start: 起点
    :param tuple end: 终点
    :param BlockShapes shapes: 方块缓存
    :param bool fluids: True 时经过含液体的格也算挡住 (FluidHandling.ANY)
    :return: bool
    """
    # shortcut: 液体按整格算, 不按液面高度; 需要精确时按 liquid_depth 状态算高度
    for pos in MathLogic.SegmentVoxels(start, end):
        collision, liquid = shapes.Get(pos)
        if fluids and liquid:
            return True
        if collision is not None and MathLogic.SegmentHitsBox(start, end, collision):
            return True
    return False


def Raycast(start, end, shapes):
    """world.raycast(COLLIDER, FluidHandling.NONE) 的命中点, 每格按一个碰撞外接盒.

    :param tuple start: 起点
    :param tuple end: 终点
    :param BlockShapes shapes: 方块缓存
    :return: 命中点; 没碰到方块为 None
    """
    return MathLogic.RaycastBoxes(start, end, lambda pos: shapes.Get(pos)[0])


# ---------- 生成谓词 ----------

def CanSpawn(pos, dim, size):
    """生成谓词 (MobEntitySpawnPredicate.kt): 区块已加载; floor(pos) 处不是禁止方块 (按不防火的实体);
    实体盒覆盖的方块格里没有液体, 也没有与实体盒相交的碰撞箱. 不要求脚下有地面.

    碰撞按每格一个外接盒近似; 实体盒下方一层也检查, 以覆盖高 1.5 格的栅栏和墙.

    :param tuple pos: 实体脚底位置
    :param int dim: 维度
    :param tuple size: 实体 (宽, 高), 同原作实体类型尺寸
    :return: bool
    """
    blockPos = _Floor(pos)
    if not _chunkSource.CheckChunkState(dim, blockPos):
        return False
    if _BlockName(blockPos, dim) in Config.SPAWN_FORBIDDEN:
        return False
    half = size[0] / 2.0
    box = (pos[0] - half, pos[1], pos[2] - half, pos[0] + half, pos[1] + size[1], pos[2] + half)
    minY = blockPos[1]
    for x in xrange(int(math.floor(box[0])), int(math.ceil(box[3]))):
        for z in xrange(int(math.floor(box[2])), int(math.ceil(box[5]))):
            for y in xrange(minY - 1, int(math.ceil(box[4]))):
                cell = (x, y, z)
                if _BlockName(cell, dim) == Config.AIR:
                    continue
                if y >= minY and _blockInfo.GetLiquidBlock(cell, dim) is not None:
                    return False
                collision = _blockInfo.GetBlockCollision(cell, dim)
                low, high = collision["min"], collision["max"]
                # 无碰撞的方块返回全 0 的盒
                if low != high and MathLogic.BoxIntersects(box, tuple(low) + tuple(high)):
                    return False
    return True


# ---------- 玩家 ----------

def GetPlayersInDimension(dim):
    """
    :param int dim: 维度
    :return: 该维度内的在线玩家 id 列表
    """
    return [playerId for playerId in serverApi.GetPlayerList()
            if compFactory.CreateDimension(playerId).GetEntityDimensionId() == dim]


def TickPlayerHistory():
    """给每个在线玩家追加一次脚底位置 (PlayerMoveHistory.serverTick), 并丢掉已离线玩家的记录.

    只在有 Boss 实例时由 BossServer 每游戏刻调用; 最后一个 Boss 实例消失时 ClearPlayerHistory.
    """
    players = serverApi.GetPlayerList()
    for playerId in _playerHistory.keys():
        if playerId not in players:
            del _playerHistory[playerId]
    for playerId in players:
        pos = compFactory.CreatePos(playerId).GetFootPos()
        if pos is None:
            continue
        history = _playerHistory.get(playerId)
        if history is None:
            history = _playerHistory[playerId] = WorldLogic.NewPositionHistory()
        WorldLogic.RecordPosition(history, pos)


def GetPlayerPositions(playerId):
    """玩家最近 10 个游戏刻的脚底位置, 旧到新 (含当前), 给 WorldLogic.ApproximatePlayerNextPosition 用.

    :param str playerId: 玩家 id
    :return: list; 没有记录时视同刚开始记录, 只有初始的 (0, 0, 0)
    """
    history = _playerHistory.get(playerId)
    return history.GetAll() if history is not None else [MathLogic.ZERO]


def ClearPlayerHistory():
    """清空全部玩家的位置历史."""
    _playerHistory.clear()


def AttackDistanceScale(playerId):
    """玩家被发现的距离系数 (getAttackDistanceScalingFactor): 潜行, 隐身与穿戴的护甲件数, 见 WorldLogic.AttackDistanceScale.

    :param str playerId: 玩家 id
    :return: float
    """
    effects = compFactory.CreateEffect(playerId).GetAllEffects() or []
    invisible = any(effect.get("effectName") == _INVISIBILITY for effect in effects)
    item = compFactory.CreateItem(playerId)
    armorPieces = sum(1 for slot in xrange(_ARMOR_SLOTS) if item.GetPlayerItem(_ARMOR, slot))
    return WorldLogic.AttackDistanceScale(bool(compFactory.CreatePlayer(playerId).isSneaking()), invisible,
                                          armorPieces)


# ---------- 实体 ----------

def IsMob(entityId):
    """是否为生物 (Java LivingEntity), 含玩家.

    :param str entityId: 实体 id
    :return: bool
    """
    return (compFactory.CreateEngineType(entityId).GetEngineType() or 0) & _MOB == _MOB


def GetEntityBox(entityId):
    """
    :param str entityId: 实体 id
    :return: 碰撞盒 (minX, minY, minZ, maxX, maxY, maxZ); 实体不存在时为 None
    """
    pos = compFactory.CreatePos(entityId).GetFootPos()
    size = compFactory.CreateCollisionBox(entityId).GetSize()
    if pos is None or not size:
        return None
    half = size[0] / 2.0
    return (pos[0] - half, pos[1], pos[2] - half, pos[0] + half, pos[1] + size[1], pos[2] + half)


def GetBoxCenter(entityId):
    """碰撞盒中心 (boundingBox.center); 实体不存在时为 None."""
    box = GetEntityBox(entityId)
    return None if box is None else MathLogic.VecMul(MathLogic.VecAdd(box[:3], box[3:]), 0.5)


def GetEyePos(entityId):
    """眼睛位置: 玩家取 GetPos (即眼睛), 其他实体取 脚底 + 碰撞盒高 * 0.85 (Java 默认眼高).

    :param str entityId: 实体 id
    :return: tuple; 实体不存在时为 None
    """
    if compFactory.CreateEngineType(entityId).GetEngineTypeStr() == _PLAYER:
        return compFactory.CreatePos(entityId).GetPos()
    box = GetEntityBox(entityId)
    if box is None:
        return None
    return ((box[0] + box[3]) * 0.5, box[1] + (box[4] - box[1]) * 0.85, (box[2] + box[5]) * 0.5)


# ---------- 实体运动 ----------

def SendVelocity(entityId, velocity):
    """设置实体速度 (NetworkUtils.kt sendVelocity); 玩家用 SetPlayerMotion, 其他用 SetMotion.

    :param str entityId: 实体 id
    :param tuple velocity: 速度, 格/tick
    """
    motion = compFactory.CreateActorMotion(entityId)
    if compFactory.CreateEngineType(entityId).GetEngineTypeStr() == _PLAYER:
        motion.SetPlayerMotion(velocity)
    else:
        motion.SetMotion(velocity)


def TakeKnockback(entityId, strength, dx, dz):
    """击退 (LivingEntity.takeKnockback): 水平速度减半后减去 normalize(dx, dz) * strength, 击退抗性由引擎处理.

    引擎接口不区分是否着地, 空中时竖直速度同样变为 min(0.4, y / 2 + strength) (Java 在空中保持不变).

    :param str entityId: 实体 id
    :param float strength: 击退强度, <= 0 时不做事
    :param float dx: 方向 x (从实体指向击退来源)
    :param float dz: 方向 z
    """
    if strength <= 0:
        return
    # 同 Java: 方向近乎为零时换成随机的微小方向
    while dx * dx + dz * dz < 1e-5:
        dx = (random.random() - random.random()) * 0.01
        dz = (random.random() - random.random()) * 0.01
    compFactory.CreateAction(entityId).SetMobKnockback(-dx, -dz, strength / _KNOCKBACK_POWER_SCALE, strength,
                                                      _KNOCKBACK_MAX_Y)


def DamageByMob(entityId, amount, attackerId):
    """生物造成的伤害 (原作 shield_piercing 伤害类型, 即带攻击者的普通 mob 伤害): 吃护甲, 对玩家按难度缩放 (引擎处理).

    伤害生效时引擎附加原版击退: 水平速度减半后背离攻击者 0.4, 竖直速度 min(0.4, y / 2 + 0.4), 同 TakeKnockback(0.4)
    (实测); 被无敌帧整个挡掉时不击退, 速度保持不变 (实测, 同 Java).

    :param str entityId: 受伤实体
    :param float amount: 伤害
    :param str attackerId: 攻击者
    """
    compFactory.CreateHurt(entityId).Hurt(amount, _ENTITY_ATTACK, attackerId, None, True)


# ---------- 爆炸与经验 ----------

def CreateExplosion(pos, dim, power, fire, sourceId=None, breaks=None):
    """爆炸 (world.createExplosion, ExplosionSourceType.MOB): 是否破坏方块默认由 mobGriefing 决定.

    引擎接口没有维度参数: 不传玩家时总在主世界爆炸, 与 sourceId 所在维度无关 (实测); 因此把该维度内的一个玩家
    作为 playerId 传入, 让爆炸发生在该玩家所在维度 (主世界与末地已实测). playerId 不影响伤害来源
    (实测 DamageEvent 的 srcId 仍为 sourceId). 引擎会让 sourceId 自身也受到爆炸伤害 (实测), Java 不伤害爆炸源.
    爆炸点 64 格立方内有爆裂激化器时威力 x 1.3 (原作 ExplosionMixin 对所有 createExplosion 生效).

    :param tuple pos: 爆炸中心
    :param int dim: 维度
    :param float power: 威力, 可为小数
    :param bool fire: 是否带火
    :param str|None sourceId: 爆炸源实体
    :param bool|None breaks: 是否破坏方块; None 为跟随 mobGriefing
    :return: 是否爆炸; 非主世界且该维度没有玩家时无法爆炸, 返回 False
    """
    players = GetPlayersInDimension(dim)
    if not players and dim != 0:
        return False
    playerId = players[0] if players else None
    if CachedBlockNear(pos, dim, Config.MONOLITH):
        power *= Config.MONOLITH_POWER_SCALE
    # 爆炸伤害的 DamageEvent 与 ExplosionServerEvent 在这次调用里同步触发, 期间由 CurrentExplosionPos 读出爆炸中心;
    # 嵌套爆炸 (彗星连锁) 结束后恢复外层
    outer = _scriptExplosion[0]
    _scriptExplosion[0] = pos
    exploded = bool(_explosionComp.CreateExplosion(pos, power, fire, _MobGriefing() if breaks is None else breaks,
                                                   sourceId, playerId))
    _scriptExplosion[0] = outer
    return exploded


def CurrentExplosionPos(sourceId):
    """伤害事件里正在结算的爆炸中心 (原作 DamageSource.position). DamageEvent 先于 ExplosionServerEvent 触发 (实测),
    拿不到引擎的爆炸点: CreateExplosion 发起的取调用时的位置; 引擎爆炸取伤害来源实体 (TNT, 苦力怕等, 此时仍在) 的脚底
    (TNT 的爆炸中心比脚底高 0.06, 实测).

    :param str|None sourceId: DamageEvent 的 srcId
    :return: tuple; 都拿不到时为 None
    """
    if _scriptExplosion[0] is not None:
        return _scriptExplosion[0]
    return None if sourceId is None else compFactory.CreatePos(sourceId).GetFootPos()


def AwardExperience(amount, pos, dim):
    """生成经验球, 按原版档位拆分 (VanillaCopies.kt awardExperience).

    直接在指定维度创建经验球实体再设经验值, 不依赖玩家; 初速度用基岩经验球自带的随机速度.

    :param int amount: 总经验
    :param tuple pos: 位置
    :param int dim: 维度
    """
    for value in WorldLogic.SplitExperience(amount):
        orbId = System.CreateEngineEntityByTypeStr(_XP_ORB, pos, (0, 0), dim)
        if orbId is not None:
            compFactory.CreateExp(orbId).SetOrbExperience(value)


def AwardExperienceAround(amount, center, spread, dim):
    """在 center + randVec().planeProject(Y) * spread 处发经验 (黑曜巨石柱与下界铁掌的死亡经验, 水平偏移各轴 [-spread/2, spread/2)).

    :param int amount: 总经验
    :param tuple center: 中心
    :param float spread: randVec 的倍率
    :param int dim: 维度
    """
    offset = MathLogic.VecMul(MathLogic.PlaneProject(MathLogic.RandVec(), MathLogic.Y_AXIS), spread)
    AwardExperience(amount, MathLogic.VecAdd(center, offset), dim)


def PlaceLootContainer(pos, dim, name, lootTable, states=None):
    """放下容器并设战利品表 (setBlockState + LootableInventory.setLootTable), 第一次打开时由引擎生成.

    原位已有同名容器时, 同名 SetBlockNew 不重建方块实体, 打开过的也设不上战利品表 (实测), 所以先清成空气; 旧容器里的物品不保留.

    :param tuple pos: 方块坐标 (int)
    :param int dim: 维度
    :param str name: 容器方块名
    :param str lootTable: 战利品表路径 (loot_tables/...json)
    :param dict|None states: 放下后再设的方块状态 (基岩 aux 0 的默认状态与 Java 不同时用, 如箱子朝向)
    """
    _blockInfo.SetBlockNew(pos, _AIR_BLOCK, 0, dim)
    _blockInfo.SetBlockNew(pos, {"name": name, "aux": 0}, 0, dim)
    if states:
        _blockState.SetBlockStates(pos, states, dim)
    _blockInfo.SetChestLootTable(pos, dim, lootTable)
