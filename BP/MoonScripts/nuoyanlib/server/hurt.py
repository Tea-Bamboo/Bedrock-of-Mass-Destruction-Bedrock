# -*- coding: utf-8 -*-
# =================================================
#  ⠀
#   Copyright (c) 2026 Nuoyan
#  ⠀
#   Author: Nuoyan <https://github.com/charminglee>
#   Email : 1279735247@qq.com
#   Date  : 2026-3-27
#  ⠀
# =================================================


from contextlib import contextmanager
import mod.server.extraServerApi as s_api
from mod.common.minecraftEnum import AttrType, ActorDamageCause, EntityType
from ..core._sys import get_lib_system
from ..core.server.comp import CF, LvComp
from ..core._utils import kwargs_defaults
from ..common.mc_math.mc_math import is_in_sector, distance_square, is_in_box, is_in_cylinder, distance2line
from ..common.mc_math.vector import vec_dot
from .entity import get_all_entities, entity_filter
from copy import copy as _copy


__all__ = [
    "ignore_dmg_cd",
    # "EntityFilter",
    "hurt",
    "hurt_mobs",
    "explode_damage",
    "cylinder_damage",
    "sphere_damage",
    "sector_damage",
    "rectangle_damage",
    "line_damage",
    "percent_damage",
]


@contextmanager
def ignore_dmg_cd(restore_cd=10):
    """
    [上下文管理器]

    用于忽略生物受击后的 `伤害免疫时间 <https://zh.minecraft.wiki/w/%E5%8F%97%E5%87%BB%E5%90%8E%E4%BC%A4%E5%AE%B3%E5%85%8D%E7%96%AB>`_ 。

    示例
    ----

    >>> from mod.common.minecraftEnum import ActorDamageCause
    >>> with nyl.ignore_dmg_cd():
        pass
    ...     # 在 with 范围内伤害免疫时间会被设为0
    ...     comp = nyl.CF(entity_id).Hurt
    ...     # 在同一帧内造成两次伤害, 总伤害为20
    ...     comp.Hurt(10, ActorDamageCause.EntityAttack)
    ...     comp.Hurt(10, ActorDamageCause.EntityAttack)
    ... # 上下文管理器退出
    ...

    -----

    :param int restore_cd: 上下文管理器退出后恢复的伤害免疫时间(单位为游戏刻);默认为 10

    :return: 无
    :rtype: None
    """
    LvComp.Game.SetHurtCD(0)
    yield
    LvComp.Game.SetHurtCD(restore_cd)


# class EntityFilter:
#     """
#     实体过滤器, 预设了一些常用的过滤条件。
#
#     说明
#     ----
#
#     过滤器接受一个实体ID作为参数, 且返回一个 ``bool`` 值, 返回 ``True`` 时表示该实体符合条件。
#     """
#
#     @staticmethod
#     def mob(eid):
#         """
#         [静态方法]
#
#         过滤生物实体。
#
#         说明
#         ----
#
#         判定标准为是否具有 ``minecraft:health`` 组件。
#
#         -----
#
#         :param str eid: 实体ID
#
#         :return: 返回 True 时表示该实体为生物实体
#         :rtype: bool
#         """
#         return CF(eid).EntityComponent.HasComponent(EntityComponentType.health)
#
#     @staticmethod
#     def non_mob(eid):
#         """
#         [静态方法]
#
#         过滤非生物实体。
#
#         说明
#         ----
#
#         判定标准为是否具有 ``minecraft:health`` 组件。
#
#         -----
#
#         :param str eid: 实体ID
#
#         :return: 返回 True 时表示该实体为非生物实体
#         :rtype: bool
#         """
#         return not EntityFilter.mob(eid)
#
#     @staticmethod
#     def has_health(eid):
#         """
#         [静态方法]
#
#         过滤当前生命值大于 0 的实体。
#
#         -----
#
#         :param str eid: 实体ID
#
#         :return: 返回 True 时表示该实体当前生命值大于 0
#         :rtype: bool
#         """
#         return CF(eid).Attr.GetAttrValue(AttrType.HEALTH) > 0


_SDK_DAMAGE_CAUSE = [
    v
    for k, v in ActorDamageCause.__dict__.items()
    if not k.startswith("_")
]


def hurt(
        entity_id,
        damage,
        cause=ActorDamageCause.EntityAttack,
        attacker=None,
        child_id=None,
        knocked=True,
        force=False,
):
    """
    对指定生物造成伤害。

    -----

    :param str entity_id: 生物ID
    :param float damage: 伤害
    :param str cause: 伤害来源,  `ActorDamageCause <https://mc.163.com/dev/mcmanual/mc-dev/mcdocs/1-ModAPI/%E6%9E%9A%E4%B8%BE%E5%80%BC/ActorDamageCause.html?key=ActorDamageCause&docindex=1&type=0>`_ 枚举, 支持自定义;默认为 ActorDamageCause.EntityAttack
    :param str|None attacker: 攻击者实体ID, 默认为 None
    :param str|None child_id: 伤害来源的子实体ID, 默认为 None
    :param bool knocked: 是否造成击退;默认为 True
    :param bool force: 是否无视 `伤害免疫时间 <https://zh.minecraft.wiki/w/%E5%8F%97%E5%87%BB%E5%90%8E%E4%BC%A4%E5%AE%B3%E5%85%8D%E7%96%AB>`_ 强制造成伤害;默认为 False

    :return: 是否成功
    :rtype: bool
    """
    if cause in _SDK_DAMAGE_CAUSE:
        custom_tag = None
    else:
        custom_tag = cause
        cause = ActorDamageCause.Custom
    _hurt = CF(entity_id).Hurt.Hurt
    if force:
        with ignore_dmg_cd():
            res = _hurt(damage, cause, attacker, child_id, knocked, custom_tag)
    else:
        res = _hurt(damage, cause, attacker, child_id, knocked, custom_tag)
    return res


def hurt_mobs(
        entities,
        damage,
        cause=ActorDamageCause.EntityAttack,
        attacker_id=None,
        child_id=None,
        knocked=True,
        force=False,
        hurt_attacker=False,
        hurt_child=False,
        ent_filter=None,
        on_hurt_before=None,
        on_hurt_after=None,
):
    """
    对多个实体造成伤害。

    -----

    :param list[str] entities: 实体ID列表
    :param float damage: 伤害
    :param str cause: 伤害来源,  `ActorDamageCause <https://mc.163.com/dev/mcmanual/mc-dev/mcdocs/1-ModAPI/%E6%9E%9A%E4%B8%BE%E5%80%BC/ActorDamageCause.html?key=ActorDamageCause&docindex=1&type=0>`_ 枚举, 支持自定义;默认为 ActorDamageCause.EntityAttack
    :param str|None attacker_id: 攻击者实体ID, 默认为 None
    :param str|None child_id: 攻击者的子实体ID, 默认为 None
    :param bool knocked: 是否产生击退;默认为 True
    :param bool force: 是否无视 `伤害免疫时间 <https://zh.minecraft.wiki/w/%E5%8F%97%E5%87%BB%E5%90%8E%E4%BC%A4%E5%AE%B3%E5%85%8D%E7%96%AB>`_ 强制造成伤害;默认为 False
    :param bool hurt_attacker: 是否对攻击者造成伤害;默认为 False
    :param bool hurt_child: 是否对子实体造成伤害;默认为 False
    :param function|None ent_filter: 实体过滤器, 接受一个实体ID作为参数, 需要返回一个 bool 值, 表示是否对该实体造成伤害, 返回 False 时不会对该实体造成伤害;默认为 None
    :param function|None on_hurt_before: 对实体造成伤害之前调用的函数, 该函数需接受一个参数, 值为即将受伤的实体ID;若该函数返回一个新的实体ID, 对原实体造成的伤害将会转移给该实体;若无返回值, 则不转移伤害;若返回字符串 "-1", 则本次伤害跳过该实体;默认为 None
    :param function|None on_hurt_after: 对实体造成伤害之后调用的函数, 该函数需接受两个参数, 第一个参数为受伤实体ID, 第二个参数为是否成功造成伤害;默认为 None

    :return: 最终成功受到伤害的实体ID列表
    :rtype: list[str]
    """
    final_ents = []

    def _hurt():
        for eid in entities:
            if not hurt_attacker and eid == attacker_id:
                continue
            if not hurt_child and eid == child_id:
                continue
            if ent_filter and not ent_filter(eid):
                continue
            if on_hurt_before:
                new_eid = on_hurt_before(eid)
                if new_eid == "-1":
                    continue
                if new_eid:
                    eid = new_eid
            res = hurt(eid, damage, cause, attacker_id, child_id, knocked)
            if on_hurt_after:
                on_hurt_after(eid)
            if res:
                final_ents.append(eid)

    if force:
        with ignore_dmg_cd():
            _hurt()
    else:
        _hurt()

    return final_ents


def explode_damage(
        r,
        pos,
        source_id,
        dim,
        fire=False,
        breaks=True,
        tile_drops=True,
        mob_loot=True,
        hurt_source=False,
):
    """
    造成爆炸伤害。

    -----

    :param int r: 爆炸强度
    :param tuple[float,float,float] pos: 爆炸中心坐标
    :param str source_id: 爆炸伤害源的实体ID
    :param int dim: 爆炸维度
    :param bool fire: 是否造成火焰;默认为 False
    :param bool breaks: 是否破坏方块;默认为 True
    :param bool tile_drops: 破坏方块后是否生成掉落物;默认为 True
    :param bool mob_loot: 生物被炸死后是否生成掉落物;默认为 True
    :param bool hurt_source: 是否对爆炸伤害源实体造成伤害;默认为 False

    :return: 无
    :rtype: None
    """
    for plr in s_api.GetPlayerList():
        if CF(plr).Dimension.GetEntityDimensionId() == dim:
            player_id = plr
            break
    else:
        return

    org_rule = LvComp.Game.GetGameRulesInfoServer()
    LvComp.Game.SetGameRulesInfoServer(
        {'option_info': {'tile_drops': tile_drops, 'mob_loot': mob_loot}})
    hurt_comp = CF(source_id).Hurt
    try:
        if not hurt_source:
            hurt_comp.ImmuneDamage(True)
        LvComp.Explosion.CreateExplosion(
            pos, r, fire, breaks, source_id, player_id)
    finally:
        LvComp.Game.SetGameRulesInfoServer(org_rule)
        if not hurt_source:
            hurt_comp.ImmuneDamage(False)


def _visualize_area(area_type, *args):
    try:
        get_lib_system().BroadcastToAllClient(
            "_NuoyanLibVisualizeArea",
            {'area_type': area_type, 'args': args}
        )
    finally:
        pass


def _get_basic_pos(entity_id, base):
    cf = CF(entity_id)
    pos = cf.Pos.GetFootPos()
    if pos and base == "center":
        size = cf.CollisionBox.GetSize()
        pos = (pos[0], pos[1] + size[1] / 2, pos[2])
    return pos


__damage_kwargs_defaults = kwargs_defaults(
    cause=ActorDamageCause.EntityAttack,
    attacker_id=None,
    child_id=None,
    knocked=True,
    force=False,
    hurt_attacker=False,
    hurt_child=False,
    ent_filter=None,
    on_hurt_before=None,
    on_hurt_after=None,
    visualize=False,
    basic_pos="foot_pos",
)


@__damage_kwargs_defaults
def cylinder_damage(damage, r, pos1, pos2, dim, **kwargs):
    """
    对圆柱体区域内所有实体造成伤害。

    -----

    :param float damage: 伤害
    :param float r: 半径
    :param tuple[float,float,float] pos1: 圆柱体底面中心坐标
    :param tuple[float,float,float] pos2: 圆柱体另一底面中心坐标
    :param int dim: 维度
    :param str cause: [仅关键字参数] 伤害来源,  `ActorDamageCause <https://mc.163.com/dev/mcmanual/mc-dev/mcdocs/1-ModAPI/%E6%9E%9A%E4%B8%BE%E5%80%BC/ActorDamageCause.html?key=ActorDamageCause&docindex=1&type=0>`_ 枚举, 支持自定义;默认为 ActorDamageCause.EntityAttack
    :param str|None attacker_id: [仅关键字参数] 攻击者实体ID, 默认为 None
    :param str|None child_id: [仅关键字参数] 攻击者的子实体ID, 默认为 None
    :param bool knocked: [仅关键字参数] 是否产生击退;默认为 True
    :param bool force: [仅关键字参数] 是否无视 `伤害免疫时间 <https://zh.minecraft.wiki/w/%E5%8F%97%E5%87%BB%E5%90%8E%E4%BC%A4%E5%AE%B3%E5%85%8D%E7%96%AB>`_ 强制造成伤害;默认为 False
    :param bool hurt_attacker: [仅关键字参数] 是否对攻击者造成伤害;默认为 False
    :param bool hurt_child: [仅关键字参数] 是否对子实体造成伤害;默认为 False
    :param function|None ent_filter: [仅关键字参数] 实体过滤器, 接受一个实体ID作为参数, 需要返回一个 bool 值, 表示是否对该实体造成伤害, 返回 False 时不会对该实体造成伤害;默认为 None
    :param function|None on_hurt_before: [仅关键字参数] 对实体造成伤害之前调用的函数, 该函数需接受一个参数, 值为受伤实体ID;若该函数返回一个新的实体ID, 对原实体造成的伤害将会转移给该实体;默认为 None
    :param function|None on_hurt_after: [仅关键字参数] 对实体造成伤害之后调用的函数, 该函数需接受两个参数, 第一个参数为受伤实体ID, 第二个参数为是否成功造成伤害;默认为 None
    :param bool visualize: [仅关键字参数] 是否可视化伤害区域;默认为 False
    :param int basic_pos: [仅关键字参数] 实体位置判定基准, "foot_pos" 表示使用实体脚底坐标, "center" 表示使用实体中心坐标(脚底坐标向上偏移半个碰撞箱高度);对于大型实体, 使用 "center" 效果更佳, 但也更消耗性能;默认为 "foot_pos"

    :return: 最终成功受到伤害的实体ID列表
    :rtype: list[str]
    """
    if not pos1 or not pos2 or r <= 0 or damage <= 0:
        return []

    ent_filter = kwargs['ent_filter']
    visualize = kwargs.pop('visualize')
    basic_pos = kwargs.pop('basic_pos')

    def _filter(eid):
        if ent_filter and not ent_filter(eid):
            return False
        if CF(eid).Dimension.GetEntityDimensionId() != dim:
            return False
        ep = _get_basic_pos(eid, basic_pos)
        if not ep:
            return False
        return is_in_cylinder(ep, r, pos1, pos2)
    kwargs['ent_filter'] = _filter

    if visualize:
        _visualize_area("cylinder", dim, r, pos1, pos2)

    return hurt_mobs(get_all_entities(), damage, **kwargs)


@__damage_kwargs_defaults
def sphere_damage(damage, r, pos, dim, **kwargs):
    """
    对球体区域内所有实体造成伤害。

    -----

    :param float damage: 伤害
    :param float r: 半径
    :param tuple[float,float,float] pos: 球体中心坐标
    :param int dim: 维度
    :param str cause: [仅关键字参数] 伤害来源, `ActorDamageCause <https://mc.163.com/dev/mcmanual/mc-dev/mcdocs/1-ModAPI/%E6%9E%9A%E4%B8%BE%E5%80%BC/ActorDamageCause.html?key=ActorDamageCause&docindex=1&type=0>`_ 枚举, 支持自定义;默认为 ActorDamageCause.EntityAttack
    :param str|None attacker_id: [仅关键字参数] 攻击者实体ID, 默认为 None
    :param str|None child_id: [仅关键字参数] 攻击者的子实体ID, 默认为 None
    :param bool knocked: [仅关键字参数] 是否产生击退;默认为 True
    :param bool force: [仅关键字参数] 是否无视 `伤害免疫时间 <https://zh.minecraft.wiki/w/%E5%8F%97%E5%87%BB%E5%90%8E%E4%BC%A4%E5%AE%B3%E5%85%8D%E7%96%AB>`_ 强制造成伤害;默认为 False
    :param bool hurt_attacker: [仅关键字参数] 是否对攻击者造成伤害;默认为 False
    :param bool hurt_child: [仅关键字参数] 是否对子实体造成伤害;默认为 False
    :param function|None ent_filter: [仅关键字参数] 实体过滤器, 接受一个实体ID作为参数, 需要返回一个 bool 值, 表示是否对该实体造成伤害, 返回 False 时不会对该实体造成伤害;默认为 None
    :param function|None on_hurt_before: [仅关键字参数] 对实体造成伤害之前调用的函数, 该函数需接受一个参数, 值为受伤实体ID;若该函数返回一个新的实体ID, 对原实体造成的伤害将会转移给该实体;默认为 None
    :param function|None on_hurt_after: [仅关键字参数] 对实体造成伤害之后调用的函数, 该函数需接受两个参数, 第一个参数为受伤实体ID, 第二个参数为是否成功造成伤害;默认为 None
    :param bool visualize: [仅关键字参数] 是否可视化伤害区域;默认为 False
    :param int basic_pos: [仅关键字参数] 实体位置判定基准, "foot_pos" 表示使用实体脚底坐标, "center" 表示使用实体中心坐标(脚底坐标向上偏移半个碰撞箱高度);对于大型实体, 使用 "center" 效果更佳, 但也更消耗性能;默认为 "foot_pos"

    :return: 最终成功受到伤害的实体ID列表
    :rtype: list[str]
    """
    if not pos or r <= 0 or damage <= 0:
        return []

    ent_filter = kwargs['ent_filter']
    visualize = kwargs.pop('visualize')
    basic_pos = kwargs.pop('basic_pos')

    r2 = r**2

    def _filter(eid):
        if ent_filter and not ent_filter(eid):
            return False
        if CF(eid).Dimension.GetEntityDimensionId() != dim:
            return False
        ep = _get_basic_pos(eid, basic_pos)
        if not ep:
            return False
        return distance_square(ep, pos) <= r2
    kwargs['ent_filter'] = _filter

    if visualize:
        _visualize_area("sphere", dim, r, pos)

    return hurt_mobs(get_all_entities(), damage, **kwargs)


@__damage_kwargs_defaults
def sector_damage(damage, r, angle, center, direction, dim, **kwargs):
    """
    朝攻击者视线前方造成扇形范围伤害。

    -----



    该函数用于在指定方向上创建一个扇形区域, 并对该区域内的实体造成伤害。
    扇形由圆心、半径和张开角度确定。
    :param float damage: 伤害值
    :param float r: 扇形半径
    :param float angle: 扇形张开的角度
    :param tuple[float,float,float] center: 扇形圆心坐标
    :param tuple[float,float,float] direction: 扇形方向向量
    :param int dim: 维度
    :param str cause: [仅关键字参数] 伤害来源,  `ActorDamageCause <https://mc.163.com/dev/mcmanual/mc-dev/mcdocs/1-ModAPI/%E6%9E%9A%E4%B8%BE%E5%80%BC/ActorDamageCause.html?key=ActorDamageCause&docindex=1&type=0>`_ 枚举, 支持自定义;默认为 ActorDamageCause.EntityAttack
    :param str|None attacker_id: [仅关键字参数] 攻击者实体ID, 默认为 None
    :param str|None child_id: [仅关键字参数] 攻击者的子实体ID, 默认为 None
    :param bool knocked: [仅关键字参数] 是否产生击退;默认为 True
    :param bool force: [仅关键字参数] 是否无视 `伤害免疫时间 <https://zh.minecraft.wiki/w/%E5%8F%97%E5%87%BB%E5%90%8E%E4%BC%A4%E5%AE%B3%E5%85%8D%E7%96%AB>`_ 强制造成伤害;默认为 False
    :param bool hurt_attacker: [仅关键字参数] 是否对攻击者造成伤害;默认为 False
    :param bool hurt_child: [仅关键字参数] 是否对子实体造成伤害;默认为 False
    :param function|None ent_filter: [仅关键字参数] 实体过滤器, 接受一个实体ID作为参数, 需要返回一个 bool 值, 表示是否对该实体造成伤害, 返回 False 时不会对该实体造成伤害;默认为 None
    :param function|None on_hurt_before: [仅关键字参数] 对实体造成伤害之前调用的函数, 该函数需接受一个参数, 值为受伤实体ID;若该函数返回一个新的实体ID, 对原实体造成的伤害将会转移给该实体;默认为 None
    :param function|None on_hurt_after: [仅关键字参数] 对实体造成伤害之后调用的函数, 该函数需接受两个参数, 第一个参数为受伤实体ID, 第二个参数为是否成功造成伤害;默认为 None
    :param bool visualize: [仅关键字参数] 是否可视化伤害区域;默认为 False
    :param int basic_pos: [仅关键字参数] 实体位置判定基准, "foot_pos"表示使用实体脚底坐标, "center" 表示使用实体中心坐标(脚底坐标向上偏移半个碰撞箱高度);对于大型实体, 使用 "center" 效果更佳, 但更消耗性能;默认为 "foot_pos"

    :return: 最终成功受到伤害的实体ID列表
    :rtype: list[str]
    """
    if r <= 0 or damage <= 0 or angle <= 0:
        return []

    ent_filter = kwargs['ent_filter']
    visualize = kwargs.pop('visualize')
    basic_pos = kwargs.pop('basic_pos')

    def _filter(eid):
        if ent_filter and not ent_filter(eid):
            return False
        if CF(eid).Dimension.GetEntityDimensionId() != dim:
            return False
        ep = _get_basic_pos(eid, basic_pos)
        if not ep:
            return False
        return is_in_sector(ep, r, r, angle, center, direction)
    kwargs['ent_filter'] = _filter

    if visualize:
        _visualize_area("sector", dim, r, angle, center, direction)

    return hurt_mobs(get_all_entities(), damage, **kwargs)


@__damage_kwargs_defaults
def rectangle_damage(damage, pos1, pos2, dim, **kwargs):
    """
    对指定矩形区域内所有实体造成伤害。

    -----

    :param float damage: 伤害
    :param tuple[float,float,float] pos1: 矩形最小顶点坐标
    :param tuple[float,float,float] pos2: 矩形最大顶点坐标, 最大顶点坐标必须大于最小顶点坐标, 否则不会对任何实体造成伤害
    :param int dim: 维度
    :param str cause: [仅关键字参数] 伤害来源,  `ActorDamageCause <https://mc.163.com/dev/mcmanual/mc-dev/mcdocs/1-ModAPI/%E6%9E%9A%E4%B8%BE%E5%80%BC/ActorDamageCause.html?key=ActorDamageCause&docindex=1&type=0>`_ 枚举, 支持自定义;默认为 ActorDamageCause.EntityAttack
    :param str|None attacker_id: [仅关键字参数] 攻击者实体ID, 默认为 None
    :param str|None child_id: [仅关键字参数] 攻击者的子实体ID, 默认为 None
    :param bool knocked: [仅关键字参数] 是否产生击退;默认为 True
    :param bool force: [仅关键字参数] 是否无视 `伤害免疫时间 <https://zh.minecraft.wiki/w/%E5%8F%97%E5%87%BB%E5%90%8E%E4%BC%A4%E5%AE%B3%E5%85%8D%E7%96%AB>`_ 强制造成伤害;默认为 False
    :param bool hurt_attacker: [仅关键字参数] 是否对攻击者造成伤害;默认为 False
    :param bool hurt_child: [仅关键字参数] 是否对子实体造成伤害;默认为 False
    :param function|None ent_filter: [仅关键字参数] 实体过滤器, 接受一个实体ID作为参数, 需要返回一个 bool 值, 表示是否对该实体造成伤害, 返回 False 时不会对该实体造成伤害;默认为 None
    :param function|None on_hurt_before: [仅关键字参数] 对实体造成伤害之前调用的函数, 该函数需接受一个参数, 值为受伤实体ID;若该函数返回一个新的实体ID, 对原实体造成的伤害将会转移给该实体;默认为 None
    :param function|None on_hurt_after: [仅关键字参数] 对实体造成伤害之后调用的函数, 该函数需接受两个参数, 第一个参数为受伤实体ID, 第二个参数为是否成功造成伤害;默认为 None
    :param bool visualize: [仅关键字参数] 是否可视化伤害区域;默认为 False
    :param int basic_pos: [仅关键字参数] 实体位置判定基准, "foot_pos" 表示使用实体脚底坐标, "center" 表示使用实体中心坐标(脚底坐标向上偏移半个碰撞箱高度);对于大型实体, 使用 "center" 效果更佳, 但也更消耗性能;默认为 "foot_pos"

    :return: 最终成功受到伤害的实体ID列表
    :rtype: list[str]
    """
    if not pos1 or not pos2 or damage <= 0:
        return []

    ent_filter = kwargs['ent_filter']
    visualize = kwargs.pop('visualize')
    basic_pos = kwargs.pop('basic_pos')

    def _filter(eid):
        if ent_filter and not ent_filter(eid):
            return False
        if CF(eid).Dimension.GetEntityDimensionId() != dim:
            return False
        ep = _get_basic_pos(eid, basic_pos)
        if not ep:
            return False
        return is_in_box(ep, pos1, pos2)
    kwargs['ent_filter'] = _filter

    if visualize:
        _visualize_area("rectangle", dim, pos1, pos2)

    return hurt_mobs(get_all_entities(), damage, **kwargs)


def line_damage(damage, radius, startPos, endPos, dim, attackerId, childAttackerId,
                cause,
                knocked, filterIdList, filterTypeIdList=None, filterTypeStrList=None, funcBeforeHurt=None,
                funcAfterHurt=None, force=None, downHeight=0, upHeight=0):
    """
    对一条线段上的生物造成伤害。(无视攻击冷却)
    -----------------------------------------------------------
    【damage: int】 伤害
    【radius: float】 伤害半径(生物到直线上的最大距离)
    【startPos: Tuple[float, float, float]】 线段起点坐标
    【endPos: Tuple[float, float, float]】 线段终点坐标
    【dim: int】 维度
    【attackerId: str = ""】 攻击者实体ID
    【childAttackerId: str = ""】 攻击者的子实体ID, 比如玩家使用抛射物造成伤害, 该值应为抛射物实体ID
    【cause: str = ActorDamageCause.NONE】 伤害类型, ActorDamageCause枚举
    【knocked: bool = True】 是否产生击退
    【filterIdList: Optional[List[str]] = None】 过滤的实体ID列表, 列表中的实体将不会受到伤害
    【filterTypeIdList: Optional[List[int]] = None】 过滤的实体类型ID(网易版)列表, 这些类型的实体将不会受到伤害
    【filterTypeStrList: Optional[List[str]] = None】 过滤的实体类型ID列表, 这些类型的实体将不会受到伤害
    【funcBeforeHurt: Optional[(str, str, str) -> Optional[str]] = None】 对生物造成伤害之前调用的函数, 该函数第一个参数为受伤生物的实体ID, 第二个为攻击者的实体ID, 第三个参数为攻击者的子实体ID;该函数可返回一个新的实体ID, 新的实体ID将会替换原受伤生物的实体ID进入最终返回的受伤生物实体ID列表中
    【funcAfterHurt: Optional[(str, str, str) -> Optional[str]] = None】 对生物造成伤害之后调用的函数, 功能同上
    【force: bool = False】 是否无视攻击冷却或生物的无敌状态强制设置伤害
    【downHeight: Optional[float] = None】 向下检测高度(单位：方块), 实体脚底低于线段最低 Y 超过该值时不受到伤害;None 表示不限制
    【upHeight: Optional[float] = None】 向上检测高度(单位：方块), 实体脚底高于线段最高 Y 超过该值时不受到伤害;None 表示不限制
    -----------------------------------------------------------
    return: List[str] -> 受伤生物的实体ID列表
    """
    if not startPos or not endPos or radius <= 0 or damage <= 0:
        return []
    if filterIdList is None:
        filterIdList = []
    if attackerId:
        filterIdList = _copy(filterIdList)
        filterIdList.append(attackerId)
    entities = get_all_entities()
    entities = entity_filter(
        entities, {EntityType.Mob}, {
            str(dim)}, filterIdList, filterTypeIdList, filterTypeStrList
    )

    # radius 只控制水平(XZ 平面)距离, Y 方向不受 radius 限制
    # 垂直方向由 downHeight / upHeight 独立控制, 为 None 时该方向不限制
    line_min_y = min(startPos[1], endPos[1])
    line_max_y = max(startPos[1], endPos[1])
    startPos_xz = (startPos[0], 0, startPos[2])
    endPos_xz = (endPos[0], 0, endPos[2])

    hurtEnt = []
    for eid in entities:
        ep = CF(eid).Pos.GetFootPos()
        if not ep:
            continue
        # 1) 水平距离判定(XZ 平面)
        ep_xz = (ep[0], 0, ep[2])
        if distance2line(ep_xz, startPos_xz, endPos_xz) > radius:
            continue
        # 2) Y 范围独立判定(None 表示该方向不限制)
        if downHeight is not None and ep[1] < line_min_y - downHeight:
            continue
        if upHeight is not None and ep[1] > line_max_y + upHeight:
            continue
        # 3) 端点延长线判定(XZ 平面, 否则实体在端点正上/正下方时会被误判)
        v1 = tuple(a - b for a, b in zip(startPos_xz, ep_xz))
        v2 = tuple(a - b for a, b in zip(endPos_xz, ep_xz))
        if vec_dot(v1, v2) > 0:
            continue
        if funcBeforeHurt:
            retEid = funcBeforeHurt(eid, attackerId, childAttackerId)
            if retEid:
                eid = retEid
        hurt(eid, damage, cause, attackerId, childAttackerId, knocked, force)
        if funcAfterHurt:
            retEid = funcAfterHurt(eid, attackerId, childAttackerId)
            if retEid:
                eid = retEid
        hurtEnt.append(eid)
    return hurtEnt


def percent_damage(
        entity_id,
        percent,
        type_name,
        cause=ActorDamageCause.EntityAttack,
        attacker=None,
        child_id=None,
        knocked=True,
        force=False,
):
    """
    对生物造成百分比伤害。

    -----

    :param str entity_id: 生物ID
    :param float percent: 百分比
    :param str type_name: 伤害基准(可选值为 "max_health"、"health"、"hunger"、"attacker_damage")
    :param str cause: 伤害来源,  `ActorDamageCause <https://mc.163.com/dev/mcmanual/mc-dev/mcdocs/1-ModAPI/%E6%9E%9A%E4%B8%BE%E5%80%BC/ActorDamageCause.html?key=ActorDamageCause&docindex=1&type=0>`_ 枚举, 支持自定义;默认为 ActorDamageCause.EntityAttack
    :param str|None attacker: 攻击者实体ID, 默认为 None
    :param str|None child_id: 伤害来源的子实体ID, 默认为 None
    :param bool knocked: 是否造成击退;默认为 True
    :param bool force: 是否无视攻击冷却或生物的无敌状态强制设置伤害;默认为 False

    :return: 无
    :rtype: None
    """
    attr = CF(entity_id).Attr
    value = 0
    if type_name == "max_health":
        value = attr.GetAttrMaxValue(AttrType.HEALTH)
    elif type_name == "health":
        value = attr.GetAttrValue(AttrType.HEALTH)
    elif type_name == "hunger":
        value = attr.GetAttrValue(AttrType.HUNGER)
    elif type_name == "attacker_damage" and attacker:
        value = CF(attacker).Attr.GetAttrValue(AttrType.DAMAGE)
    if value > 0:
        damage = int(value * percent)
        if damage > 999999999:
            damage = 999999999
        elif damage < 0:
            damage = 0
        hurt(entity_id, damage, cause, attacker, child_id, knocked, force)
