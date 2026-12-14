# -*- coding: utf-8 -*-
"""Boss 共用框架的纯逻辑 (不依赖引擎, 可单测): 出招调度, 阶段, 封顶回血, 伤害记忆, 换目标选择, 护甲公式, 飞行移动计算."""
import math
import random

from ..Config import Boss as Config
from . import MathLogic


class HistoricalData(object):
    """定长历史记录, 初始只有一个默认值 (maelstrom HistoricalData.kt)."""

    def __init__(self, default, maxHistory=2):
        """
        :param default: 初始值, 占一个槽位直到被挤出
        :param int maxHistory: 最多保留条数, 小于 2 时抛 ValueError
        """
        if maxHistory < 2:
            raise ValueError("Max History cannot be less than 2")
        self.maxHistory = maxHistory
        self._history = [default]

    def Set(self, value):
        """追加一条, 超出上限时丢弃最旧的."""
        self._history.append(value)
        if len(self._history) > self.maxHistory:
            del self._history[0]

    def Get(self, past=0):
        """取倒数第 past 条 (0 为最新); 越界取最旧; past 为负抛 ValueError."""
        if past < 0:
            raise ValueError("Past cannot be negative")
        return self._history[max(len(self._history) - 1 - past, 0)]

    def GetAll(self):
        """全部记录的副本, 旧到新."""
        return list(self._history)

    def Clear(self):
        del self._history[:]


class WeightedRandom(object):
    """按权重比例抽取 (maelstrom WeightedRandom.kt)."""

    def __init__(self, rand=random.random):
        """
        :param rand: 返回 [0, 1) 均匀随机数的无参函数, 测试时可注入
        """
        self._rand = rand
        self._entries = []
        self._total = 0.0

    def Add(self, weight, value):
        """加入一项; weight <= 0 忽略, NaN 或无穷抛 ValueError.

        :return: self
        """
        if weight <= 0:
            return self
        if math.isnan(weight) or math.isinf(weight):
            raise ValueError("The weight for random collection is invalid: %s" % weight)
        self._total += weight
        self._entries.append((self._total, value))
        return self

    def Next(self):
        """抽取一项: 取累计和严格大于 rand() * 总权重的第一项; 没有任何项时抛 ValueError."""
        point = self._rand() * self._total
        for total, value in self._entries:
            if total > point:
                return value
        raise ValueError("No entry to choose from")


class CooldownAction(object):
    """每 tick 倒数, 到 0 时出招并以返回值重置冷却 (CooldownAction.kt)."""

    def __init__(self, action, initialCooldown):
        """
        :param action: 无参函数, 出招并返回下次出招前的 tick 数
        :param int initialCooldown: 初始冷却, 也是 Stop 后的最短冷却
        """
        self._action = action
        self._initialCooldown = initialCooldown
        self.currentTime = initialCooldown

    def Perform(self):
        self.currentTime -= 1
        if self.currentTime <= 0:
            self.currentTime = self._action()

    def Stop(self):
        self.currentTime = max(self.currentTime, self._initialCooldown)


class DamageInfo(object):
    """一次伤害的信息 (原作 DamageSource + amount + IEntityStats)."""

    def __init__(self, amount, cause, attackerId=None, projectileId=None, customTag=None,
                 healthBefore=0.0, maxHealth=1.0, age=0):
        """
        :param float amount: 护甲前的原始伤害
        :param str cause: 基岩 ActorDamageCause
        :param str|None attackerId: 攻击者 (投射物伤害为发射者), 无则 None
        :param str|None projectileId: 投射物, 无则 None
        :param str|None customTag: Hurt 接口传入的自定义伤害类型
        :param float healthBefore: 受伤前血量
        :param float maxHealth: 最大血量
        :param int age: Boss 受伤时的 age
        """
        self.amount = amount
        self.cause = cause
        self.attackerId = attackerId
        self.projectileId = projectileId
        self.customTag = customTag
        self.healthBefore = healthBefore
        # 伤害被挡时血量不变; 真正受伤后由框架改为受伤后的血量
        self.healthAfter = healthBefore
        self.maxHealth = maxHealth
        self.age = age
        # 命中部位 (原作 multipart 库设置的 nextDamagedPart), 由 BossServer.BossBase.ResolveHit 填写; 没有部位为 None
        self.part = None
        # 爆炸中心 (原作 DamageSource.position), 爆炸伤害由 BossServer 填写; 拿不到为 None
        self.explosionPos = None

    def IsProjectile(self):
        return self.cause in Config.PROJECTILE_CAUSES

    def IsExplosion(self):
        return self.cause in Config.EXPLOSION_CAUSES

    def IsFire(self):
        return self.cause in Config.FIRE_CAUSES

    def BypassesArmor(self):
        return self.cause in Config.BYPASSES_ARMOR_CAUSES

    def BypassesInvulnerability(self):
        return self.cause in Config.BYPASSES_INVULNERABILITY_CAUSES


class DamageHandler(object):
    """伤害处理器基类, 默认全部空实现 (IDamageHandler.kt)."""

    def BeforeDamage(self, info):
        """无论之后是否被挡都会调用."""

    def ShouldDamage(self, info):
        """返回 False 则这次伤害完全无效; 按列表顺序短路求值."""
        return True

    def AfterDamage(self, info, result):
        """
        :param DamageInfo info: 同 BeforeDamage 的对象, healthAfter 已填好
        :param bool result: 是否真的受伤
        """


class StagedDamageHandler(DamageHandler):
    """血量比例跨过阶段阈值时回调一次 (StagedDamageHandler.kt)."""

    def __init__(self, steps, callback):
        """
        :param list steps: 阈值比例, 如 [0.0, 0.25, 0.5, 0.75, 1.0]
        :param callback: 无参函数
        """
        self._steps = steps
        self._callback = callback
        self._previousRatio = 1.0

    def BeforeDamage(self, info):
        self._previousRatio = float(info.healthBefore) / info.maxHealth

    def AfterDamage(self, info, result):
        first = MathLogic.RoundedStep(self._previousRatio, self._steps)
        second = MathLogic.RoundedStep(float(info.healthAfter) / info.maxHealth, self._steps)
        if first != second:
            self._callback()


class DamageMemory(DamageHandler):
    """记住最近几次有效伤害 (DamageMemory.kt). 记录为 (amount, attackerId, ageWhenDamaged)."""

    def __init__(self, hitsToRemember):
        """
        :param int hitsToRemember: 记录条数 (含初始的空记录)
        """
        self._history = HistoricalData((0.0, None, 0), hitsToRemember)

    def AfterDamage(self, info, result):
        if result and info.attackerId is not None and info.amount > Config.DAMAGE_MEMORY_MIN_AMOUNT:
            self._history.Set((info.amount, info.attackerId, info.age))

    def GetHistory(self):
        """全部记录, 旧到新; 第一条可能是攻击者为 None 的初始记录."""
        return self._history.GetAll()


class DamagedAttackerNotSeen(DamageHandler):
    """没有目标时被攻击就回调攻击者, 不论是否真的受伤 (DamagedAttackerNotSeen.kt, 巫妖用).

    攻击者是否为生物由调用方在 callback 里判断.
    """

    def __init__(self, hasTarget, callback):
        """
        :param hasTarget: 无参函数, Boss 当前是否有目标
        :param callback: callback(attackerId)
        """
        self._hasTarget = hasTarget
        self._callback = callback

    def AfterDamage(self, info, result):
        if not self._hasTarget() and info.attackerId is not None:
            self._callback(info.attackerId)


def ChooseSwitchTarget(history, age, isValid, memoryTicks):
    """TargetSwitcher.kt 的选择部分: 近期总伤害最大的有效攻击者.

    :param list history: DamageMemory.GetHistory() 的记录
    :param int age: Boss 当前 age
    :param isValid: isValid(attackerId) -> bool, 每个攻击者最多调用一次
    :param int memoryTicks: 只统计 ageWhenDamaged + memoryTicks >= age 的记录
    :return: 攻击者 id; 并列取先出现的; 没有则 None
    """
    totals = {}
    order = []
    validity = {}
    for amount, attackerId, ageWhenDamaged in history:
        if attackerId is None or ageWhenDamaged + memoryTicks < age:
            continue
        if attackerId not in validity:
            validity[attackerId] = isValid(attackerId)
        if not validity[attackerId]:
            continue
        if attackerId not in totals:
            totals[attackerId] = 0.0
            order.append(attackerId)
        totals[attackerId] += amount
    best = None
    for attackerId in order:
        if best is None or totals[attackerId] > totals[best]:
            best = attackerId
    return best


def CappedHealAmount(health, maxHealth, milestones, healingStrength):
    """封顶回血量: 最多回到 "下一个里程碑 x 最大血量 - 1" (LichUtils.kt cappedHeal).

    :param float health: 当前血量
    :param float maxHealth: 最大血量
    :param list milestones: 里程碑比例
    :param float healingStrength: 单次最大回血量
    :return: 本次应回的血量, >= 0
    """
    targetRatio = MathLogic.RoundedStep(float(health) / maxHealth, milestones)
    return min(max(targetRatio * maxHealth - health - 1, 0.0), healingStrength)


def ArmorDamage(damage, armor, toughness=0.0):
    """Java 护甲减伤 (DamageUtil.getDamageLeft, 不含破甲附魔).

    :param float damage: 护甲前伤害
    :param float armor: 护甲值 (Java getArmor() 已向下取整)
    :param float toughness: 盔甲韧性
    :return: 护甲后伤害
    """
    low = armor * 0.2
    value = armor - damage / (2.0 + toughness / 4.0)
    # MathHelper.clamp 写法: value < min 时取 min, 否则取 min(value, max)
    reduction = low if value < low else min(value, 20.0)
    # 护甲 > 125 时公式为负, Java 扣血时按 0 处理
    return max(damage * (1.0 - reduction / 25.0), 0.0)


def SteeringAccel(pos, velocity, target, maxVelocity, mass):
    """朝目标的转向加速度 (VelocitySteering.kt).

    :param tuple pos: 当前位置
    :param tuple velocity: 当前速度
    :param tuple target: 目标点
    :param float maxVelocity: 最大速度 (flying_speed)
    :param float mass: 质量, 为 0 抛 ValueError
    :return: 本 tick 要叠加的速度
    """
    if mass == 0:
        raise ValueError("Mass cannot be zero")
    desired = MathLogic.VecMul(MathLogic.VecNormalize(MathLogic.VecSub(target, pos)), maxVelocity)
    return MathLogic.VecMul(MathLogic.VecSub(desired, velocity), 1.0 / mass)


class ValidatedTargetSelector(object):
    """随机扰动上一方向, 找到第一个有效方向作为移动目标 (ValidatedTargetSelector.kt)."""

    def __init__(self, validator, randVec=None, randDouble=None):
        """
        :param validator: validator(归一化方向) -> bool
        :param randVec: 无参函数, 返回随机向量, 默认 MathLogic.RandVec
        :param randDouble: 无参函数, 返回 [0, 1) 随机数, 默认 random.random
        """
        self._validator = validator
        self._randVec = randVec or MathLogic.RandVec
        self._randDouble = randDouble or random.random
        self.previousDirection = self._randVec()

    def GetTarget(self, pos):
        """
        :param tuple pos: 实体当前位置
        :return: 目标点 pos + 方向; 10 档都无效时方向取反且不再验证
        """
        for i in xrange(5, 200, 20):
            newDirection = MathLogic.RotateVector(self.previousDirection, self._randVec(), self._randDouble() * i)
            if self._validator(MathLogic.VecNormalize(newDirection)):
                self.previousDirection = newDirection
                return MathLogic.VecAdd(pos, newDirection)
        self.previousDirection = MathLogic.VecMul(self.previousDirection, -1.0)
        return MathLogic.VecAdd(pos, self.previousDirection)


def InDesiredRange(tooClose, tooFar, movingCloser):
    """方向是否让实体保持在期望距离内 (InDesiredRange.kt).

    组合多个判定时 ValidDirectionAnd / ValidDirectionOr 直接用内置 all / any.
    """
    return (tooClose and not movingCloser) or (tooFar and movingCloser) or (not tooFar and not tooClose)


def KeepsTargetDistance(pos, direction, targetPos, reactionDistance, tooCloseDistance, tooFarDistance):
    """攻击移动的 InDesiredRange (LichMovement / GauntletMovement): 前方 reactionDistance 处与目标的距离
    < tooCloseDistance 时只许远离, >= tooFarDistance 时只许靠近, 之间任意方向.

    :param tuple pos: 实体位置
    :param tuple direction: 归一化的候选方向
    :param tuple targetPos: 目标脚底 (原作 safeGetTargetPos)
    :return: bool
    """
    probe = MathLogic.VecAdd(pos, MathLogic.VecMul(direction, reactionDistance))
    tooClose = MathLogic.WithinDistance(probe, targetPos, tooCloseDistance)
    tooFar = not MathLogic.WithinDistance(probe, targetPos, tooFarDistance)
    return InDesiredRange(tooClose, tooFar, MathLogic.MovingTowards(targetPos, pos, direction))


def TravelFactors(base, inWater=False, inLava=False, onGround=False, slipperiness=0.6):
    """无重力飞行移动的系数 (VanillaCopies.kt travel).

    :param float base: 空中摩擦, 巫妖 0.91, 铁掌 0.85
    :param bool inWater: 在水中
    :param bool inLava: 在岩浆中
    :param bool onGround: 着地
    :param float slipperiness: 脚下方块滑度 (仅着地时用)
    :return: (updateVelocity 的速度系数, 移动后速度乘的衰减系数)
    """
    if inWater:
        return 0.02, 0.800000011920929
    if inLava:
        return 0.02, 0.5
    if not onGround:
        return 0.02, base
    friction = slipperiness * base
    return 0.1 * 0.16277137 / (friction * friction * friction), friction


def ChangeAngle(current, target, maxChange):
    """向目标角度转动, 每次最多 maxChange 度, 走最短方向 (MobEntity.changeAngle)."""
    delta = MathLogic.WrapDegrees(target - current)
    return current + max(-maxChange, min(maxChange, delta))


def LookAtAngles(pos, target, yaw, pitch, maxYawChange, maxPitchChange):
    """转向看着目标点 (VanillaCopies.kt lookAtTarget).

    :param tuple pos: 实体的 (x, 眼睛高度 y, z)
    :param tuple target: 目标点
    :param float yaw: 当前偏航角
    :param float pitch: 当前俯仰角
    :param float maxYawChange: 偏航角每次最大变化
    :param float maxPitchChange: 俯仰角每次最大变化
    :return: (新 yaw, 新 pitch)
    """
    dx = target[0] - pos[0]
    dy = target[1] - pos[1]
    dz = target[2] - pos[2]
    horizontal = math.sqrt(dx * dx + dz * dz)
    targetYaw = math.atan2(dz, dx) * 57.2957763671875 - 90.0
    targetPitch = -(math.atan2(dy, horizontal) * 57.2957763671875)
    return ChangeAngle(yaw, targetYaw, maxYawChange), ChangeAngle(pitch, targetPitch, maxPitchChange)
