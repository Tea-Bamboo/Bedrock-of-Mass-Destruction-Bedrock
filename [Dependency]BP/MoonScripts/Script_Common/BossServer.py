# -*- coding: utf-8 -*-
"""Boss 共用服务端框架 (原作 BaseEntity 与其 goal, 伤害管线, 防消失, TargetSwitcher, CappedHeal).

每个 Boss 实体对应一个 BossBase 子类实例, 随实体加载创建, 随实体移除 / 卸载丢弃;
冷却, 招式历史, 调度器, 伤害记忆都不存档 (与原作一致). 世界里没有 Boss 时只监听 AddEntityServerEvent;
有 Boss 实例时每游戏刻先记录玩家位置历史 (WorldServer.TickPlayerHistory), 最后一个实例消失时清空.
状态字节经 FxServer.SendEntityStatus 发给附近客户端, 客户端用 FxClient.RegisterStatusHandler 按 IDENTIFIER 接收.

难度缩放: 引擎对 "生物攻击玩家" 的 Hurt 伤害已自动按难度缩放, 且与 Java 公式一致 (已实测), 框架不再缩放.

自管死亡 (CUSTOM_DEATH, 原作 deathServerTick): 引擎的死亡约 20 tick 就移除实体且不能延长, 框架在
HealthChangeBeforeServerEvent 里拦下生命归零 (伤害与 /kill 都经过这里, 已实测), 实体在引擎里仍活着, 生命停在致死前;
框架视其为已死亡 (IsAlive 为 False, 伤害全部清零), 每 tick deathTime 加 1 并调用 DeathTick, 由子类决定何时移除.
deathTime 存实体 ExtraData, 重进存档后接着计 (同原作 NBT DeathTime). 引擎的战利品, 死亡音, 死亡粒子都不会出现, 由子类补.

给后续 Boss 块的约定:
    实体 JSON:
        - 原生索敌 minecraft:behavior.nearest_attackable_target (must_see true, must_see_forget_duration 10 秒,
          范围 = FOLLOW_RANGE, 不开 reselect_targets 以免覆盖脚本换的目标); 框架只读引擎目标,
          TrySwitchTarget 换目标时用脚本设置.
        - 击退抗性 1.0 (巫妖原作会被击退, 由脚本作用在它自己维护的速度上); 不自然消失 (和平难度由框架直接移除).
        - 引擎侧不给护甲: 护甲由框架在 DamageEvent 里按 Java 公式套用 (见 GetArmor).
    子类用法:
        class ObsidilithBoss(BossServer.BossBase):
            IDENTIFIER = "moon:obsidilith"
            HEALTH_KEY = "obsidilith.health"
            ARMOR_KEY = "obsidilith.armor"
            ATTACK_KEY = "obsidilith.attack"
            IDLE_HEAL_KEY = "obsidilith.idleHealingPerTick"
            FOLLOW_RANGE = 32.0
            IDLE_ARMOR = 24
            IMMUNE_EFFECTS = ("wither", "poison")
            HP_MILESTONES = [0.0, 0.25, 0.5, 0.75, 1.0]

            def OnInit(self, isFirstSpawn):
                self.damageHandlers = [moveLogic, shieldHandler, self.damageMemory]  # 按原作顺序

            def PerformMove(self):
                return 80

        BossServer.RegisterBoss(ObsidilithBoss)  # 模块末尾
"""
import math
import random

from ..QuModLibs.Server import *
from ..Config import Boss as Config
from ..Script_Settings import SettingsServer
from .. import serverUtil
from . import BossLogic, FxServer, MathLogic, WorldServer
from .EventLogic import EventScheduler

_PEACEFUL = 0  # GetGameDiffculty: 0 和平 / 1 简单 / 2 普通 / 3 困难
_PLAYER = "minecraft:player"
_MELEE_CAUSE = "entity_attack"
_HEALTH = enum.AttrType.HEALTH
_UNTARGETABLE_GAME_TYPES = (enum.GameType.Creative, enum.GameType.Spectator)
_projectileComp = compFactory.CreateProjectile(levelId)

_bossClasses = {}
_instances = {}


def RegisterBoss(cls):
    """登记 Boss 类, 并为已加载的同类实体补建实例 (脚本热重载时实体已存在).

    :param type cls: BossBase 子类, 以 cls.IDENTIFIER 登记
    :return: cls
    """
    _bossClasses[cls.IDENTIFIER] = cls
    for entityId, info in serverApi.GetEngineActor().items():
        if info.get("identifier") == cls.IDENTIFIER:
            _CreateInstance(entityId, cls)
    return cls


def GetBoss(entityId):
    """
    :param str entityId: 实体 id
    :return: BossBase 实例; 不是已加载的 Boss 时为 None
    """
    return _instances.get(entityId)


def GetBosses():
    """
    :return: 全部已加载的 Boss 实例列表
    """
    return _instances.values()


class BossBase(object):
    """Boss 服务端基类 (原作 BaseEntity). 子类通过类属性声明差异, 覆盖 On* / ServerTick / MovementTick / PerformMove."""

    IDENTIFIER = None
    # 配置键 (见 Config/Settings.py); 生命, 护甲, 攻击只在首次生成时读取, 之后存于实体
    HEALTH_KEY = None
    ARMOR_KEY = None
    ATTACK_KEY = None
    IDLE_HEAL_KEY = None
    FOLLOW_RANGE = 16.0
    # 无目标时的护甲覆盖, None 为不覆盖
    IDLE_ARMOR = None
    # 免疫的状态效果名
    IMMUNE_EFFECTS = ()
    # 封顶回血的里程碑比例, None 为不做默认的空闲回血
    HP_MILESTONES = None
    HITS_TO_REMEMBER = 10
    # 攻击被取消时下发的状态字节, None 不发
    STOP_ATTACK_STATUS = None
    # 自管死亡 (见模块说明); False 时由引擎处理死亡
    CUSTOM_DEATH = False

    def __init__(self, entityId):
        self.entityId = entityId
        self.age = 0
        self.preTickEvents = EventScheduler()
        self.postTickEvents = EventScheduler()
        self.idlePosition = None
        self.target = None
        self.damageMemory = BossLogic.DamageMemory(self.HITS_TO_REMEMBER)
        # 有序; 子类在 OnInit 里按原作顺序重新组装
        self.damageHandlers = [self.damageMemory]
        self.cooldown = BossLogic.CooldownAction(self.PerformMove, Config.INITIAL_COOLDOWN)
        self._attacking = False
        self._pendingDamage = None
        self._attrComp = compFactory.CreateAttr(entityId)
        self._posComp = compFactory.CreatePos(entityId)
        self._dimensionComp = compFactory.CreateDimension(entityId)
        self._actionComp = compFactory.CreateAction(entityId)
        self._extraDataComp = compFactory.CreateExtraData(entityId)
        isFirstSpawn = self._LoadData()
        self.armor = self._data[Config.DATA_ARMOR]
        self.attackDamage = self._data[Config.DATA_ATTACK]
        # 自管死亡的状态 (原作 isDead, deathTime)
        self.dead = Config.DATA_DEATH_TIME in self._data
        self.deathTime = self._data.get(Config.DATA_DEATH_TIME, 0)
        self.OnInit(isFirstSpawn)

    def _LoadData(self):
        """读实体 ExtraData; 不存在视为首次生成: 按当前配置设生命并记下护甲和攻击."""
        data = self._extraDataComp.GetExtraData(Config.EXTRA_DATA_KEY)
        isFirstSpawn = not isinstance(data, dict)
        if isFirstSpawn:
            health = SettingsServer.Get(self.HEALTH_KEY)
            self._attrComp.SetAttrMaxValue(_HEALTH, health)
            self._attrComp.SetAttrValue(_HEALTH, health)
            data = {
                Config.DATA_ARMOR: SettingsServer.Get(self.ARMOR_KEY) if self.ARMOR_KEY else 0.0,
                Config.DATA_ATTACK: SettingsServer.Get(self.ATTACK_KEY),
            }
            self._extraDataComp.SetExtraData(Config.EXTRA_DATA_KEY, data)
        self._data = data
        return isFirstSpawn

    # ---------- 子类钩子 ----------

    def OnInit(self, isFirstSpawn):
        """实例创建完成 (实体生成或从存档 / 区块加载). 在这里组装 damageHandlers.

        :param bool isFirstSpawn: 实体是否刚生成 (此前没有框架数据)
        """

    def ServerTick(self):
        """每 tick 的 Boss 自身逻辑 (原作 serverTick); 死亡动画期间也会调用."""

    def MovementTick(self):
        """存活时每 tick 的移动逻辑, 在攻击 goal 之后."""

    def PerformMove(self):
        """出招 (原作 IActionWithCooldown.perform).

        :return: 下次出招前的 tick 数
        """
        raise NotImplementedError

    def GetPartObbs(self):
        """多部件命中盒 (原作 multipart 库的 EntityBounds), 子类有部件时覆盖.

        :return: list of (部件名, 世界有向盒), 实体不存在时为空; None 为没有部件, 不做部位判定
        """
        return None

    def ResolveHit(self, info):
        """伤害进入管线前判定命中部位 (原作 multipart 库在射线命中部件时设置 nextDamagedPart), 结果写入 info.part.

        有部件 (GetPartObbs 不为 None) 时, 玩家近战 (眼位 + 视线, 不限长度) 与弹射物 (上一 tick 位置 + 速度) 用射线取
        最近命中的部件, 没穿过任何部件视为没打中; 其他伤害 (生物近战, 爆炸, 环境等) 原作没有部位, 照常进入管线.

        :param BossLogic.DamageInfo info: 本次伤害 (DamageEvent)
        :return: False 时视为没有打中 Boss (原作射线从部件之间穿过): 伤害清零, 不进伤害管线, 弹射物不反弹
        """
        obbs = self.GetPartObbs()
        if obbs is None:
            return True
        ray = _HitRay(info)
        if ray is None:
            return True
        info.part = MathLogic.RayFirstObb(ray[0], ray[1], obbs)
        return info.part is not None

    def OnAttackCancel(self):
        """攻击 goal 被取消 (死亡或丢目标), 冷却已 Stop."""

    def OnTargetChanged(self, oldTarget, newTarget):
        """目标变化; 实体 id 或 None."""

    def OnDeath(self, attackerId, cause):
        """死亡 (MobDieEvent; 自管死亡时为生命归零被拦下的当刻); 之后死亡动画期间实例仍存在.

        :param str|None attackerId: 致死伤害的攻击者; /kill 等没有 DamageEvent 的为 None
        :param str|None cause: 致死伤害的 cause; 自管死亡且没有 DamageEvent 时为 None
        """

    def DeathTick(self):
        """自管死亡时每 tick 调用 (原作 deathServerTick), 在 ServerTick 之后, self.deathTime 已加 1 (从 1 起).
        子类负责在结束时移除实体 (DestroyEntity)."""

    def OnRemove(self):
        """实例丢弃 (实体移除或随区块卸载). 卸载时实体已不可访问, 只做回收."""

    def IdleHeal(self):
        """空闲回血 (原作 CappedHeal): 存活, 无目标, 有 HP_MILESTONES 时封顶治疗."""
        if self.HP_MILESTONES is None or self.target is not None:
            return
        self.CappedHeal(SettingsServer.Get(self.IDLE_HEAL_KEY))

    def CappedHeal(self, healingStrength):
        """封顶治疗 (LichUtils.cappedHeal): 存活时最多回 healingStrength, 且不越过 "下一个里程碑 x 最大血量 - 1".

        :param float healingStrength: 单次最大回血量
        """
        if not self.IsAlive():
            return
        amount = BossLogic.CappedHealAmount(self.GetHealth(), self.GetMaxHealth(), self.HP_MILESTONES,
                                            healingStrength)
        if amount > 0:
            self.Heal(amount)

    # ---------- 工具方法 ----------

    def GetPos(self):
        """脚底位置; 实体不存在时为 None."""
        return self._posComp.GetFootPos()

    def GetDimension(self):
        return self._dimensionComp.GetEntityDimensionId()

    def GetHealth(self):
        return self._attrComp.GetAttrValue(_HEALTH)

    def GetMaxHealth(self):
        return self._attrComp.GetAttrMaxValue(_HEALTH)

    def IsAlive(self):
        if self.dead:
            return False
        health = self.GetHealth()
        return health is not None and health > 0

    def Heal(self, amount):
        """治疗, 不超过最大生命; 已死亡时无效 (同原版 heal)."""
        if not self.IsAlive():
            return
        health = self.GetHealth()
        # SetAttrValue 不按上限截断
        self._attrComp.SetAttrValue(_HEALTH, min(self.GetMaxHealth(), health + amount), 0)

    def GetArmor(self):
        """参与 Java 护甲公式的护甲值: 无目标且有 IDLE_ARMOR 时取它, 否则取存档的护甲 (向下取整, 同 Java getArmor)."""
        if self.target is None and self.IDLE_ARMOR is not None:
            return float(self.IDLE_ARMOR)
        return math.floor(self.armor)

    def SetTarget(self, entityId):
        """设置攻击目标 (None 为清除), 立即生效并触发 OnTargetChanged."""
        if entityId is None:
            self._actionComp.ResetAttackTarget()
        else:
            self._actionComp.SetAttackTarget(entityId)
        self._ChangeTarget(entityId)

    def CanTarget(self, entityId):
        """原版 canTarget: 已死亡不可选; 玩家在和平难度, 创造或旁观模式下不可选."""
        if not GameComp.IsEntityAlive(entityId):
            return False
        if compFactory.CreateEngineType(entityId).GetEngineTypeStr() != "minecraft:player":
            return True
        if GameComp.GetGameDiffculty() == _PEACEFUL:
            return False
        return GameComp.GetPlayerGameType(entityId) not in _UNTARGETABLE_GAME_TYPES

    def TrySwitchTarget(self):
        """把目标换成近期伤害最高的可见攻击者, 50% 概率 (原作 TargetSwitcher.trySwitchTarget)."""
        pos = self.GetPos()
        if pos is None:
            return
        newTarget = BossLogic.ChooseSwitchTarget(
            self.damageMemory.GetHistory(), self.age,
            lambda attackerId: self._IsSwitchCandidate(attackerId, pos), Config.TARGET_MEMORY_TICKS)
        if newTarget is not None and newTarget != self.target and random.randrange(Config.SWITCH_TARGET_CHANCE) == 0:
            self.SetTarget(newTarget)

    def ShouldCancelAttack(self):
        """死亡或无目标; 招式内延迟事件的 shouldCancel 用它."""
        return not self.IsAlive() or self.target is None

    def KnockBackAttacker(self, info, strength):
        """把被拒绝伤害的攻击者推离 Boss (source.takeKnockback(strength, boss.x - source.x, boss.z - source.z)):
        只对非弹射物且直接来源是生物的伤害.

        :param BossLogic.DamageInfo info: 本次伤害
        :param float strength: 击退强度
        """
        attackerId = info.attackerId
        if info.IsProjectile() or attackerId is None or not WorldServer.IsMob(attackerId):
            return
        pos = self.GetPos()
        attackerPos = compFactory.CreatePos(attackerId).GetFootPos()
        if pos is not None and attackerPos is not None:
            WorldServer.TakeKnockback(attackerId, strength, pos[0] - attackerPos[0], pos[2] - attackerPos[2])

    def SendStatus(self, status):
        """下发状态字节给附近客户端 (原作 sendEntityStatus), 见 FxServer.SendEntityStatus."""
        FxServer.SendEntityStatus(self.entityId, self.IDENTIFIER, status)

    def ThrowProjectile(self, identifier, pos, target, speed, gravityCompensation=0.2):
        """以 Boss 为主人从 pos 向 target 发射投射物 (ProjectileThrower.throwProjectile): 速度 = MathLogic.ThrowDirection * speed,
        散度 0, 不叠加 Boss 速度. 投射物实体用 minecraft:projectile 加 runtime_identifier minecraft:snowball (与原作 ThrownEntity 一致).

        :param str identifier: 投射物实体
        :param tuple pos: 出生点
        :param tuple target: 瞄准点
        :param float speed: 速度, 格/tick
        :param float gravityCompensation: 竖直分量加 水平距离 * 此值
        :return: 投射物 id, 失败为 "-1"
        """
        return _projectileComp.CreateProjectileEntity(self.entityId, identifier, {
            "position": pos,
            "direction": MathLogic.ThrowDirection(pos, target, gravityCompensation),
            "power": speed,
        })

    def HurtByProjectile(self, entityId, projectileId):
        """投射物命中伤害 (damageSources.thrown(投射物, Boss)), 数值为攻击力; 击退方向由引擎按 Boss 位置计算."""
        compFactory.CreateHurt(entityId).Hurt(self.attackDamage, Config.THROWN_CAUSE, self.entityId, projectileId, True)

    def SaveData(self, key, value):
        """存一项随实体存档的数据 (框架 ExtraData 的子键; armor / attack 为框架保留)."""
        self._data[key] = value
        self._extraDataComp.SetExtraData(Config.EXTRA_DATA_KEY, self._data)

    def LoadData(self, key, default=None):
        return self._data.get(key, default)

    # ---------- 框架内部 ----------

    def _IsSwitchCandidate(self, attackerId, pos):
        attackerPos = compFactory.CreatePos(attackerId).GetFootPos()
        if attackerPos is None:
            return False
        if not WorldServer.IsMob(attackerId):
            return False
        if MathLogic.VecDistanceSq(pos, attackerPos) >= self.FOLLOW_RANGE * self.FOLLOW_RANGE:
            return False
        # 原版 canSee 不限视角: 文档没说 angleY 是全角还是半角, 取 360 两种理解下都覆盖一周
        if not GameComp.CanSee(self.entityId, attackerId, Config.CAN_SEE_RANGE, True, 180.0, 360.0):
            return False
        return self.CanTarget(attackerId)

    def _ChangeTarget(self, newTarget):
        if newTarget == self.target:
            return
        oldTarget = self.target
        self.target = newTarget
        if newTarget is None:
            self.idlePosition = self.GetPos()
        self.OnTargetChanged(oldTarget, newTarget)

    def _ReadEngineTarget(self):
        targetId = self._actionComp.GetAttackTarget()
        if targetId is None or targetId == "-1" or not GameComp.IsEntityAlive(targetId):
            return None
        return targetId

    def _Tick(self):
        """每游戏刻 (20 次/秒), 顺序对照原作 BaseEntity.tick()."""
        self.preTickEvents.UpdateEvents()
        pos = self.GetPos()
        if pos is None:
            # 实体已不在却没收到移除事件
            _RemoveInstance(self.entityId)
            return
        alive = self.IsAlive()
        if alive:
            if self.idlePosition is None:
                self.idlePosition = pos
            self._SettlePendingDamage()
            if GameComp.GetGameDiffculty() == _PEACEFUL:
                DestroyEntity(self.entityId)
                _RemoveInstance(self.entityId)
                return
            self._ChangeTarget(self._ReadEngineTarget())
        self.ServerTick()
        if alive:
            self.IdleHeal()
            self._TickAttackGoal()
            self.MovementTick()
        elif self.dead:
            self.deathTime += 1
            self.SaveData(Config.DATA_DEATH_TIME, self.deathTime)
            self.DeathTick()
        self.postTickEvents.UpdateEvents()
        self.age += 1

    def _TickAttackGoal(self):
        """攻击 ActionGoal + CooldownAction; 启动当 tick 即开始倒数."""
        if self._attacking and self.ShouldCancelAttack():
            self._attacking = False
            if self.STOP_ATTACK_STATUS is not None:
                self.SendStatus(self.STOP_ATTACK_STATUS)
            self.cooldown.Stop()
            self.OnAttackCancel()
        elif not self._attacking and not self.ShouldCancelAttack():
            self._attacking = True
        if self._attacking:
            self.cooldown.Perform()

    def _NewDamageInfo(self, amount, cause, attackerId=None, projectileId=None, customTag=None, healthBefore=None):
        if healthBefore is None:
            healthBefore = self.GetHealth()
        return BossLogic.DamageInfo(amount, cause, attackerId, projectileId, customTag,
                                    healthBefore, self.GetMaxHealth(), self.age)

    def _BeforeAndShouldDamage(self, info):
        for handler in self.damageHandlers:
            handler.BeforeDamage(info)
        return all(handler.ShouldDamage(info) for handler in self.damageHandlers)

    def _AfterDamage(self, info, result):
        for handler in self.damageHandlers:
            handler.AfterDamage(info, result)

    def _SettlePendingDamage(self):
        """上一次放行的伤害没有等到 ActorHurtServerEvent, 说明被无敌帧挡掉了."""
        info = self._pendingDamage
        if info is not None:
            self._pendingDamage = None
            self._AfterDamage(info, False)

    def _OnDamageEvent(self, args):
        if self.dead:
            # 原版已死亡的实体不再受伤
            args["damage"] = 0
            args["knock"] = False
            return
        if args.get("srcId") == self.entityId and args["cause"] in Config.EXPLOSION_CAUSES:
            # Java 的爆炸不波及爆炸源, 基岩会 (已实测); 整个挡掉, 不进伤害管线
            args["damage"] = 0
            args["knock"] = False
            return
        self._SettlePendingDamage()
        info = self._NewDamageInfo(args["damage"], args["cause"], _OptionalId(args.get("srcId")),
                                   _OptionalId(args.get("projectileId")), args.get("customTag"))
        if info.IsExplosion():
            info.explosionPos = WorldServer.CurrentExplosionPos(info.attackerId)
        if not self.ResolveHit(info):
            args["damage"] = 0
            args["knock"] = False
            return
        if not self._BeforeAndShouldDamage(info):
            args["damage"] = 0
            args["knock"] = False
            if info.projectileId is not None:
                # 原版箭 / 三叉戟伤害被拒绝时速度乘 -0.1 反弹; 不处理的话基岩的箭会穿过 Boss, 下一 tick 再命中一次 (已实测)
                motionComp = compFactory.CreateActorMotion(info.projectileId)
                motion = motionComp.GetMotion()
                if motion is not None:
                    motionComp.SetMotion(MathLogic.VecMul(motion, Config.REJECTED_PROJECTILE_BOUNCE))
            self._AfterDamage(info, False)
            return
        if not info.BypassesArmor():
            # 必须在这里改: 在 ActuallyHurtServerEvent 改会让引擎记错 "上次伤害", 无敌帧内同样的攻击会再次扣血 (已实测)
            args["damage"] = BossLogic.ArmorDamage(info.amount, self.GetArmor())
        self._pendingDamage = info

    def _OnActorHurt(self, args):
        # SetAttrValue 治疗也会触发本事件, damage 为负 (已实测)
        if args["damage"] <= 0:
            return
        health = self.GetHealth()
        info = self._pendingDamage
        self._pendingDamage = None
        if info is None:
            # 药水 / 状态效果的持续伤害: 没有 DamageEvent, 已无法阻止
            damage = args["damage"]
            info = self._NewDamageInfo(damage, args["cause"], customTag=args.get("customTag"),
                                       healthBefore=health + damage)
            for handler in self.damageHandlers:
                handler.BeforeDamage(info)
        info.healthAfter = health
        self._AfterDamage(info, True)

    def _OnHealthChangeBefore(self, args):
        """自管死亡: 拦下生命归零并进入死亡状态; 死亡后的生命变化全部拦下 (血条停在致死前, 同原作)."""
        if not self.CUSTOM_DEATH:
            return
        if self.dead:
            args["cancel"] = True
            return
        if args["to"] > 0:
            return
        args["cancel"] = True
        self.dead = True
        self.deathTime = 0
        self.SaveData(Config.DATA_DEATH_TIME, 0)
        # 致死伤害的 DamageEvent 先于本事件; 拦下后不再有 ActorHurtServerEvent (已实测), 在这里按受伤生效结算.
        # 同原作: onDeath 在 damage() 内, afterDamage 在其后
        info = self._pendingDamage
        self._pendingDamage = None
        if info is None:
            self.OnDeath(None, None)
            return
        self.OnDeath(info.attackerId, info.cause)
        info.healthAfter = 0.0
        self._AfterDamage(info, True)

    def _OnWillAddEffect(self, args):
        if args["effectName"] in self.IMMUNE_EFFECTS:
            args["cancel"] = True
            return
        damage = args.get("damage") or 0
        # 持续效果 (中毒等) 的 damage 是每跳伤害, 也大于 0. 不能按持续时间判断: 药水为 0, /effect 施加的为 1 (已实测)
        if damage <= 0 or args["effectName"] != Config.INSTANT_DAMAGE_EFFECT:
            return
        # 瞬间伤害类效果: 这里只做 shouldDamage 拦截. 放行后引擎在之后的 tick 才扣血 (已实测),
        # 那次 ActorHurtServerEvent 没有未结算项, 由 _OnActorHurt 按效果伤害结算
        info = self._NewDamageInfo(damage, Config.INSTANT_EFFECT_CAUSE)
        if not self._BeforeAndShouldDamage(info):
            args["cancel"] = True
            self._AfterDamage(info, False)


def _OptionalId(entityId):
    return None if not entityId or entityId == "-1" else entityId


def _HitRay(info):
    """部位判定的射线 (原作只有玩家准星和弹射物碰撞会设置命中部位).

    :param BossLogic.DamageInfo info: 本次伤害
    :return: (起点, 方向); 不做部位判定时为 None
    """
    if info.projectileId is not None:
        pos = compFactory.CreatePos(info.projectileId).GetFootPos()
        motion = compFactory.CreateActorMotion(info.projectileId).GetMotion()
        if pos is None or motion is None or MathLogic.VecLengthSq(motion) == 0:
            return None
        # 引擎上报时弹射物可能已移进命中盒, 从上一 tick 的位置起算
        return MathLogic.VecSub(pos, motion), motion
    attackerId = info.attackerId
    if (attackerId is None or info.cause != _MELEE_CAUSE
            or compFactory.CreateEngineType(attackerId).GetEngineTypeStr() != _PLAYER):
        return None
    # 玩家 GetPos 为眼睛位置
    eyePos = compFactory.CreatePos(attackerId).GetPos()
    rot = compFactory.CreateRot(attackerId).GetRot()
    if eyePos is None or rot is None:
        return None
    return eyePos, serverApi.GetDirFromRot(rot)


def _CreateInstance(entityId, cls):
    if entityId in _instances:
        return
    _instances[entityId] = cls(entityId)
    if len(_instances) == 1:
        _SetListening(True)


def _RemoveInstance(entityId):
    boss = _instances.pop(entityId, None)
    if boss is None:
        return
    boss.OnRemove()
    if not _instances:
        _SetListening(False)


@Listen(Events.AddEntityServerEvent)
def AddEntityServerEvent(args):
    cls = _bossClasses.get(args["engineTypeStr"])
    if cls is not None:
        _CreateInstance(args["id"], cls)


def _BossGameTick():
    WorldServer.TickPlayerHistory()
    for boss in _instances.values():
        # 前面的 Boss 可能在本轮移除了它
        if _instances.get(boss.entityId) is boss:
            boss._Tick()


def _BossDamageEvent(args):
    boss = _instances.get(args["entityId"])
    if boss is not None:
        boss._OnDamageEvent(args)


def _BossActorHurtServerEvent(args):
    boss = _instances.get(args["entityId"])
    if boss is not None:
        boss._OnActorHurt(args)


def _BossWillAddEffectServerEvent(args):
    boss = _instances.get(args["entityId"])
    if boss is not None:
        boss._OnWillAddEffect(args)


def _BossHealthChangeBeforeServerEvent(args):
    boss = _instances.get(args["entityId"])
    if boss is not None:
        boss._OnHealthChangeBefore(args)


def _BossMobDieEvent(args):
    boss = _instances.get(args["id"])
    if boss is not None:
        boss.OnDeath(_OptionalId(args.get("attacker")), args.get("cause"))


def _BossEntityRemoveEvent(args):
    _RemoveInstance(args["id"])


def _BossChunkAcquireDiscardedServerEvent(args):
    for entityId in args.get("entities") or ():
        _RemoveInstance(entityId)


_DYNAMIC_LISTENERS = (
    (Events.DamageEvent, _BossDamageEvent),
    (Events.ActorHurtServerEvent, _BossActorHurtServerEvent),
    (Events.WillAddEffectServerEvent, _BossWillAddEffectServerEvent),
    (Events.HealthChangeBeforeServerEvent, _BossHealthChangeBeforeServerEvent),
    (Events.MobDieEvent, _BossMobDieEvent),
    (Events.EntityRemoveEvent, _BossEntityRemoveEvent),
    (Events.ChunkAcquireDiscardedServerEvent, _BossChunkAcquireDiscardedServerEvent),
)


def _SetListening(enable):
    """第一个实例出现时开始监听, 最后一个消失时取消."""
    listen = ListenForEvent if enable else UnListenForEvent
    for eventName, handler in _DYNAMIC_LISTENERS:
        listen(eventName, None, handler)
    if enable:
        serverUtil.AddGameTick(_BossGameTick)
    else:
        serverUtil.RemoveGameTick(_BossGameTick)
        WorldServer.ClearPlayerHistory()
