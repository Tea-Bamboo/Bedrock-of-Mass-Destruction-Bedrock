# -*- coding: utf-8 -*-
"""结构生成纯逻辑 (不依赖引擎): Java 随机数, random_spread, 拼图旋转与包围盒, 定位枚举顺序, 近似地表高度."""
from ..Config import Worldgen as Config

_MULTIPLIER = 0x5DEECE66D
_MASK48 = (1 << 48) - 1
_AIR = "minecraft:air"

# Java Rotation.values() 顺序: NONE, CLOCKWISE_90, CLOCKWISE_180, COUNTERCLOCKWISE_90;
# 对应基岩 PlaceStructure 的顺时针角度 (基岩同样绕传入的 pos 旋转, 实测)
BEDROCK_ROTATION = (0, 90, 180, 270)


def _Int32(value):
    value &= 0xFFFFFFFF
    return value - (1 << 32) if value >= (1 << 31) else value


def _Int64(value):
    value &= 0xFFFFFFFFFFFFFFFF
    return value - (1 << 64) if value >= (1 << 63) else value


def _JavaHalf(value):
    """Java 整数 value / 2 (向零取整)."""
    return -((-value) // 2) if value < 0 else value // 2


class JavaRandom(object):
    """java.util.Random (原作 WorldgenRandom 包装的 LegacyRandomSource)."""

    def __init__(self, seed=0):
        self._seed = 0
        self.SetSeed(seed)

    def SetSeed(self, seed):
        self._seed = (seed ^ _MULTIPLIER) & _MASK48

    def Next(self, bits):
        self._seed = (self._seed * _MULTIPLIER + 0xB) & _MASK48
        return _Int32(self._seed >> (48 - bits))

    def NextInt(self, bound):
        if bound & (bound - 1) == 0:
            return _Int32((bound * self.Next(31)) >> 31)
        while True:
            bits = self.Next(31)
            value = bits % bound
            if _Int32(bits - value + bound - 1) >= 0:
                return value

    def NextLong(self):
        return _Int64((self.Next(32) << 32) + self.Next(32))

    def SetLargeFeatureSeed(self, seed, chunkX, chunkZ):
        """WorldgenRandom.setLargeFeatureSeed: 结构生成时的随机源."""
        self.SetSeed(seed)
        a = self.NextLong()
        b = self.NextLong()
        # SetSeed 只取低 48 位, 乘积不必先截成 64 位
        self.SetSeed(chunkX * a ^ chunkZ * b ^ seed)

    def SetLargeFeatureWithSalt(self, seed, regionX, regionZ, salt):
        """WorldgenRandom.setLargeFeatureWithSalt: random_spread 的区域随机源."""
        self.SetSeed(regionX * 341873128712 + regionZ * 132897987541 + seed + salt)


# ---------- random_spread ----------

def RegionOf(chunkX, chunkZ, spacing):
    """区块所在区域 (Java floorDiv)."""
    return chunkX // spacing, chunkZ // spacing


def PotentialStartChunk(seed, regionX, regionZ, definition):
    """区域内的候选起点区块 (RandomSpreadStructurePlacement.getPotentialStructureChunk, LINEAR).

    :param long seed: 世界种子
    :param dict definition: Config.Worldgen.STRUCTURES 的一项
    :return: (区块 x, 区块 z)
    """
    spacing = definition["spacing"]
    rand = JavaRandom()
    rand.SetLargeFeatureWithSalt(seed, regionX, regionZ, definition["salt"])
    bound = spacing - definition["separation"]
    offsetX = rand.NextInt(bound)
    offsetZ = rand.NextInt(bound)
    return regionX * spacing + offsetX, regionZ * spacing + offsetZ


def IterLocateRegions(regionX, regionZ, radius):
    """定位的区域枚举顺序 (ChunkGenerator.getNearestGeneratedStructure, random_spread 分支).

    按环 0..radius 向外; 每环只取边上的区域, x 偏移外层 -k..k, z 偏移内层 -k..k.
    原作每环返回第一个找到的, 不比较同一环内的距离.

    :return: 生成器, 产出 (环序号, 区域 x, 区域 z)
    """
    for ring in xrange(radius + 1):
        for dx in xrange(-ring, ring + 1):
            edgeX = dx == -ring or dx == ring
            for dz in xrange(-ring, ring + 1):
                if edgeX or dz == -ring or dz == ring:
                    yield ring, regionX + dx, regionZ + dz


def LocatePos(chunkX, chunkZ):
    """定位结果坐标 (StructurePlacement.getLocatePos, 无 locate_offset): 起点区块的最小角, y = 0."""
    return chunkX * 16, 0, chunkZ * 16


# ---------- 旋转与包围盒 ----------

def RotateXZ(rotation, x, z):
    """绕原点旋转 (StructureTemplate.transform, 枢轴为原点)."""
    if rotation == 1:
        return -z, x
    if rotation == 2:
        return -x, -z
    if rotation == 3:
        return z, -x
    return x, z


def LocalToWorld(origin, rotation, local):
    """结构内坐标 -> 世界坐标.

    :param origin: 结构件原点 (未旋转时的最小角)
    :param int rotation: Java 旋转序号 0..3
    :param local: 结构内坐标
    """
    dx, dz = RotateXZ(rotation, local[0], local[2])
    return origin[0] + dx, origin[1] + local[1], origin[2] + dz


def PieceBox(origin, rotation, size):
    """结构件包围盒 (minX, minY, minZ, maxX, maxY, maxZ), 含端点."""
    a = LocalToWorld(origin, rotation, (0, 0, 0))
    b = LocalToWorld(origin, rotation, (size[0] - 1, size[1] - 1, size[2] - 1))
    return (min(a[0], b[0]), min(a[1], b[1]), min(a[2], b[2]),
            max(a[0], b[0]), max(a[1], b[1]), max(a[2], b[2]))


def BoxUnion(boxes):
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), min(b[2] for b in boxes),
            max(b[3] for b in boxes), max(b[4] for b in boxes), max(b[5] for b in boxes))


def BoxContains(box, pos):
    """方块坐标是否在包围盒内 (含端点)."""
    return (box[0] <= pos[0] <= box[3] and box[1] <= pos[1] <= box[4] and box[2] <= pos[2] <= box[5])


def BoxCenter(box):
    """BlockBox.center: 各轴 min + (max - min + 1) / 2 (整除).

    :param tuple box: (minX, minY, minZ, maxX, maxY, maxZ), 含端点
    :return: 方块坐标
    """
    return tuple(box[i] + (box[i + 3] - box[i] + 1) // 2 for i in xrange(3))


def _ShuffledRotations(rand):
    """Rotation.getShuffled (Util.shuffle: 从末尾起与 [0, j) 内随机一项交换)."""
    rotations = [0, 1, 2, 3]
    for j in xrange(4, 1, -1):
        k = rand.NextInt(j)
        rotations[j - 1], rotations[k] = rotations[k], rotations[j - 1]
    return rotations


class StructurePlan(object):
    """一个区域的结构方案 (JigsawPlacement.addPieces): 起点区块, 各结构件, 群系判定点, 占地区块.

    结构件的 y 以起始结构件底面为 0; ResolvePieces 给出世界坐标.
    """

    def __init__(self, definition, seed, startChunk):
        rand = JavaRandom()
        rand.SetLargeFeatureSeed(seed, startChunk[0], startChunk[1])
        rotation = rand.NextInt(4)
        rand.NextInt(1)  # 起始池抽结构 (池里只有 1 个)
        start = definition["start"]
        origin = (startChunk[0] * 16, 0, startChunk[1] * 16)
        box = PieceBox(origin, rotation, start["size"])
        self.startChunk = tuple(startChunk)
        self.definition = definition
        # 群系判定点与贴地采样点: 起始结构件包围盒中心 (Java 整除)
        self.centerX = _JavaHalf(box[0] + box[3])
        self.centerZ = _JavaHalf(box[2] + box[5])
        self.pieces = [(start["name"], origin, rotation, start["size"])]
        top = definition.get("top")
        if top is not None:
            # 子结构旋转: 打乱后的第一个 (rollable 不限制朝向, 竖直拼接总能放下)
            childRotation = _ShuffledRotations(rand)[0]
            parent = LocalToWorld(origin, rotation, start["jigsaw"])
            childX, childZ = RotateXZ(childRotation, top["jigsaw"][0], top["jigsaw"][2])
            childOrigin = (parent[0] - childX, parent[1] + 1 - top["jigsaw"][1], parent[2] - childZ)
            self.pieces.append((top["name"], childOrigin, childRotation, top["size"]))
        boxes = [PieceBox(o, r, s) for _, o, r, s in self.pieces]
        whole = BoxUnion(boxes)
        self.footprint = (whole[0] >> 4, whole[2] >> 4, whole[3] >> 4, whole[5] >> 4)

    def ContainsChunk(self, chunkX, chunkZ):
        f = self.footprint
        return f[0] <= chunkX <= f[2] and f[1] <= chunkZ <= f[3]

    def IterFootprintChunks(self):
        f = self.footprint
        for chunkX in xrange(f[0], f[2] + 1):
            for chunkZ in xrange(f[1], f[3] + 1):
                yield chunkX, chunkZ

    def StartY(self, firstFreeHeight=0):
        """拼图起始高度 (群系判定点 y): start_height, 投影到地表时再加地表首个空位高度."""
        startY = self.definition["startHeight"]
        return startY + firstFreeHeight if self.definition["projectToSurface"] else startY

    def ResolvePieces(self, startY, maxBuildHeight):
        """给出各结构件的世界坐标. Java 把起始结构件底面放在 startY - 1 (groundLevelDelta = 1).

        子结构顶部到达建筑高度上限时不放 (Java 的可用空间截在建筑高度内).

        :return: [[结构名, [原点 x, y, z], Java 旋转序号, 包围盒]]
        """
        offsetY = startY - 1
        result = []
        for index, (name, origin, rotation, size) in enumerate(self.pieces):
            worldOrigin = (origin[0], origin[1] + offsetY, origin[2])
            box = PieceBox(worldOrigin, rotation, size)
            if index > 0 and box[4] >= maxBuildHeight:
                continue
            result.append([name, list(worldOrigin), rotation, list(box)])
        return result

    def StructureBox(self, pieceBoxes):
        """登记的结构包围盒 (原作 StructureStart.boundingBox): 已放置结构件包围盒的并集."""
        return BoxUnion(pieceBoxes)


class CavernPlan(StructurePlan):
    """虚空之花洞窟 (VoidBlossomArenaStructureFeature): 放一个 P16 离线变体, 不旋转, 高度固定.

    变体取结构随机源 (setLargeFeatureSeed, 只由种子和起点区块决定) 的第一个数: 同种子可复现, 生成与定位一致.
    """

    def __init__(self, definition, seed, startChunk):
        caverns = definition["caverns"]
        rand = JavaRandom()
        rand.SetLargeFeatureSeed(seed, startChunk[0], startChunk[1])
        name = caverns["names"][rand.NextInt(len(caverns["names"]))]
        cornerX = startChunk[0] * 16
        cornerZ = startChunk[1] * 16
        offsetX, originY, offsetZ = caverns["origin"]
        origin = (cornerX + offsetX, originY, cornerZ + offsetZ)
        b = caverns["box"]
        self.startChunk = tuple(startChunk)
        self.definition = definition
        # 群系判定点: 起点区块中心 (Structure.getStructurePosition)
        self.centerX = cornerX + 8
        self.centerZ = cornerZ + 8
        self.pieces = [(name, origin, 0, caverns["size"])]
        self.box = (cornerX + b[0], b[1], cornerZ + b[2], cornerX + b[3], b[4], cornerZ + b[5])
        whole = PieceBox(origin, 0, caverns["size"])
        self.footprint = (whole[0] >> 4, whole[2] >> 4, whole[3] >> 4, whole[5] >> 4)

    def StartY(self, firstFreeHeight=0):
        """高度固定, 没有拼图起始高度 (ResolvePieces 不用它)."""
        return None

    def ResolvePieces(self, startY, maxBuildHeight):
        return [[name, list(origin), rotation, list(PieceBox(origin, rotation, size))]
                for name, origin, rotation, size in self.pieces]

    def StructureBox(self, pieceBoxes):
        """原作的结构包围盒 BlockBox(起点区块角).expand(32), 与洞窟实际写入的范围不同."""
        return self.box


def IsOuterEnd(x, z):
    """末地外岛 (TheEndBiomeSource: 区块坐标平方和 > 4096)."""
    chunkX = x >> 4
    chunkZ = z >> 4
    return chunkX * chunkX + chunkZ * chunkZ > Config.END_MAIN_ISLAND_CHUNK_DIST_SQ


def ApproximateWgSurface(topY, bottomY, blockAt, biome):
    """近似 WORLD_SURFACE_WG 的最高方块 y: 自 topY 向下跳过树木, 花草, 雪层, 冰刺 / 冰山.

    :param int topY: 该列最高非空气方块 y
    :param int bottomY: 维度最低 y
    :param blockAt: blockAt(y) -> (方块名, 是否无碰撞且非液体)
    :param str biome: 该列群系名 (不带命名空间)
    :return: int; 整列都被跳过时为 bottomY - 1 (Java 此时首个空位为维度最低 y)
    """
    iceFeature = Config.ICE_FEATURE_BLOCKS.get(biome, ())
    for y in xrange(topY, bottomY - 1, -1):
        name, noShape = blockAt(y)
        if name in iceFeature:
            if y <= Config.SEA_SURFACE_Y and biome in Config.ICEBERG_BIOMES:
                return Config.SEA_SURFACE_Y
            continue
        if not (noShape or name == _AIR or name in Config.SURFACE_SKIP or name.endswith(Config.SURFACE_SKIP_SUFFIXES)):
            return y
    return bottomY - 1
