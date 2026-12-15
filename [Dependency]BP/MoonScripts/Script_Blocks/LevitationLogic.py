# -*- coding: utf-8 -*-
"""升腾台座的纯逻辑 (不依赖引擎, 可单测): 生效柱 (LevitationBlockEntity.getAffectingBox), 区块窗口, 柱边粒子位置."""
import math

# 玩家碰撞箱半宽 (getNonSpectatingEntities 按碰撞箱与柱相交)
_PLAYER_HALF_WIDTH = 0.3
_PLAYER_HEIGHT = 1.8


def AffectingBox(blockPos, radius, bottomY, height):
    """Box(x, bottomY, z, x + 1, height, z + 1).expand(R, 0, R).

    :return: (minX, minY, minZ, maxX, maxY, maxZ)
    """
    x, _, z = blockPos
    return (x - radius, bottomY, z - radius, x + 1 + radius, height, z + 1 + radius)


def Contains(box, pos):
    """Box.contains: 各轴 min <= v < max."""
    return all(box[i] <= pos[i] < box[i + 3] for i in xrange(3))


def Intersects(box, footPos):
    """玩家碰撞箱 (0.6 x 1.8) 与 box 相交 (Box.intersects, 开区间)."""
    x, y, z = footPos
    player = (x - _PLAYER_HALF_WIDTH, y, z - _PLAYER_HALF_WIDTH,
              x + _PLAYER_HALF_WIDTH, y + _PLAYER_HEIGHT, z + _PLAYER_HALF_WIDTH)
    return all(player[i] < box[i + 3] and player[i + 3] > box[i] for i in xrange(3))


def InChunkWindow(blockPos, playerPos, chunkRange):
    """tickFlight 只查以玩家所在区块为中心 (2 * chunkRange + 1)^2 个区块里的台座."""
    return all(abs((int(blockPos[i]) >> 4) - (int(math.floor(playerPos[i])) >> 4)) <= chunkRange for i in (0, 2))


def EdgeParticlePositions(box, footPos, rand):
    """柱四条边上各 1 个粒子: x 两侧 z 随机, z 两侧 x 随机, 高度 玩家 y + double(0.5) + 1.

    :param rand: rand(r) -> 均匀 [-r, r) (RandomUtils.double)
    :return: [(x, y, z)] x 4, 顺序同原作
    """
    centerX, centerZ = (box[0] + box[3]) / 2.0, (box[2] + box[5]) / 2.0
    lengthX, lengthZ = box[3] - box[0], box[5] - box[2]
    y = footPos[1]
    out = [(x, y + rand(0.5) + 1, centerZ + lengthZ * rand(0.5)) for x in (box[0], box[3])]
    out += [(centerX + lengthX * rand(0.5), y + rand(0.5) + 1, z) for z in (box[2], box[5])]
    return out
