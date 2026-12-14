# -*- coding: utf-8 -*-
"""多段功能方块 (镇压之杖 3 段, 爆裂激化器 2 段) 的纯逻辑 (不依赖引擎, 可单测): 放置朝向, 放置高度, 相邻段校验."""
import math

# Direction.fromHorizontal 的顺序
_HORIZONTAL = ("south", "west", "north", "east")


def HorizontalFacing(yaw):
    """玩家的水平朝向 (ItemPlacementContext.horizontalPlayerFacing = Direction.fromRotation(yaw)).

    :param float yaw: 偏航角 (度, 同 Java)
    :return: "north" / "east" / "south" / "west"
    """
    return _HORIZONTAL[int(math.floor(yaw / 90.0 + 0.5)) & 3]


def FitsHeight(baseY, height, buildTop, maxBaseY=None):
    """底段放在 baseY 时整根都在世界内 (MobWardBlock: y < topY - 2; MonolithBlock: y < 255).

    :param int baseY: 底段 y
    :param int height: 段数
    :param int buildTop: 维度建筑高度上限 (不含)
    :param int|None maxBaseY: 原作写死的底段上限 (不含), None 为无
    :return: bool
    """
    return baseY + height - 1 < buildTop and (maxBaseY is None or baseY < maxBaseY)


def ExpectedNeighbor(index, count, dy):
    """getStateForNeighborUpdate: 第 index 段 (自下而上, 共 count 段) 在 dy 方向 (1 上, -1 下) 的邻居必须是哪一段.

    :return: 段号; 该方向不要求同类段 (顶段的上方, 底段的下方) 时为 None
    """
    expected = index + dy
    return expected if 0 <= expected < count else None
