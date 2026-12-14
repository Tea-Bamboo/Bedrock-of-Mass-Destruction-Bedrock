# -*- coding: utf-8 -*-
"""爆裂激化器的纯逻辑 (不依赖引擎, 可单测): 原版爆炸的来源实体推断."""
from ..Script_Common import MathLogic


def NearestSource(candidates, center, radius):
    """离爆炸点最近且距离 < radius 的候选来源; 距离相同取先出现的.

    :param list candidates: [(位置, 来源数据)]
    :param tuple center: 爆炸点
    :param float radius: 距离上限 (不含)
    :return: 来源数据; 没有为 None
    """
    best, bestDistSq = None, radius * radius
    for pos, source in candidates:
        distSq = MathLogic.VecDistanceSq(pos, center)
        if distSq < bestDistSq:
            best, bestDistSq = source, distSq
    return best
