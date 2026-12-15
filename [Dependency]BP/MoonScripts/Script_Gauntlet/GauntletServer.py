# -*- coding: utf-8 -*-
"""下界铁掌服务端 (原作 GauntletEntity, GauntletGoalHandler, GauntletMovement, GauntletHitboxes, GauntletMoveLogic,
PunchAction, SwirlPunchAction, LaserAction, BlindnessAction): 接入 Boss 共用框架, 休眠与激活, 无目标时不封顶回血,
激活后的飞行移动与看向, 张手 / 握拳两套部件命中盒与弱点判定, 选招, 普通拳与转体拳 (能量护盾的状态同步给客户端), 激光, 致盲.

休眠 (isAggroed == false, 存框架 ExtraData): 实体在组件组 moon:dormant, 无移动组件, 无重力, 击退抗性 1, 不可推动,
不与方块碰撞 (否则引擎会把封印柱里的铁掌挪到柱外, 已实测), 不带原生索敌, 所以既不位移也不会有目标; 框架的攻击 goal
与移动都不跑 (原作 canMove = isAggroed). 第一次真正受伤 (通过弱点判定且生效) 后激活: 存档并触发 moon:activate
换成组件组 moon:active (恢复方块碰撞, 带原生索敌).

飞行 (FlightServer.FlyingBoss, 同巫妖做法): 有目标时转向加速 (最大速度 4, 质量 120), 前方 4 格处与目标保持 5..25 格,
看向目标眼睛; 没有目标时只按摩擦 0.85 衰减, 俯仰归 0. 出招期间照常转向加速 (原作 VelocityGoal 与攻击 goal 同在一个
CompositeGoal), 出拳的跳起与冲刺加在同一个速度上.

出拳 (招式事件在 postTickEvents, 同原作): 撞方块与撞生物每 tick 判定. 引擎在脚本之后才执行本 tick 的移动, 撞方块判定读的是
上一 tick 的移动是否被挡 (FlightServer.lastMoveBlocked) 与那次移动前的速度, 比原作晚 1 tick.

弱点判定 (原作客户端射线选部件, 这里在服务端 DamageEvent 里做, 见 BossServer.BossBase.ResolveHit): 部件盒按
GetRot() 的偏航 / 俯仰 (客户端看到的朝向) 计算; 只有打中眼睛, 无视无敌的伤害, 爆炸点在眼睛平面背后的爆炸放行.
姿态不存档, 加载后回到张手 (组件组会存档, 这里同步重置).

死亡由框架自管 (CUSTOM_DEATH, 原作 deathServerTick 绕过原版 20 tick 流程): 实体留 50 tick 播 death 动画与白闪,
第 50 tick 爆炸, 铺下界岩线与远古残骸并放箱子, 发经验, 移除实体; 没有原版经验与实体战利品. 封印重置见 RepairServer."""
import math

from ..QuModLibs.Server import *
from ..Config import Fx as FxConfig
from ..Config import Gauntlet as Config
from ..Script_Common import BossLogic, BossServer, FlightServer, FxServer, MathLogic, WorldServer
from ..Script_Common.EventLogic import EventSeries, TimedEvent
from ..Script_Settings import SettingsServer
from . import GauntletLogic

_PLAYER = "minecraft:player"
_HEALTH = enum.AttrType.HEALTH

_blockInfo = compFactory.CreateBlockInfo(levelId)


class GauntletBoss(FlightServer.FlyingBoss):
    IDENTIFIER = Config.IDENTIFIER
    HEALTH_KEY = "gauntlet.health"
    ARMOR_KEY = "gauntlet.armor"
    ATTACK_KEY = "gauntlet.attack"
    IDLE_HEAL_KEY = "gauntlet.idleHealingPerTick"
    FOLLOW_RANGE = Config.FOLLOW_RANGE
    IDLE_ARMOR = Config.IDLE_ARMOR
    IMMUNE_EFFECTS = Config.IMMUNE_EFFECTS
    SIZE = Config.HITBOX_SIZES[Config.HITBOX_OPEN_HAND]
    EYE_HEIGHT = Config.EYE_HEIGHT
    FLYING_SPEED = Config.FLYING_SPEED
    MASS = Config.MASS
    AIR_FRICTION = Config.AIR_FRICTION
    REACTION_DISTANCE = Config.REACTION_DISTANCE
    TOO_CLOSE_DISTANCE = Config.TOO_CLOSE_DISTANCE
    TOO_FAR_DISTANCE = Config.TOO_FAR_DISTANCE
    MAX_LOOK_YAW_CHANGE = Config.MAX_LOOK_YAW_CHANGE
    MAX_LOOK_PITCH_CHANGE = Config.MAX_LOOK_PITCH_CHANGE
    COMPENSATE_PITCH_RESET = True
    STOP_ATTACK_STATUS = FxConfig.GAUNTLET_STOP_ATTACK
    CUSTOM_DEATH = True

    def OnInit(self, isFirstSpawn):
        self.aggroed = bool(self.LoadData(Config.DATA_AGGROED, False))
        self.SetHitbox(Config.HITBOX_OPEN_HAND)
        # 原作 CompositeDamageHandler(hitboxHelper, gauntletGoalHandler, damageMemory)
        self.damageHandlers = [_HitboxHandler(self), _AggroHandler(self), self.damageMemory]
        self.moveHistory = BossLogic.HistoricalData(0, Config.MOVE_HISTORY_SIZE)
        # 原作同步数据 isEnergized, 不存档
        self.energized = False
        self._moves = {
            FxConfig.GAUNTLET_PUNCH: self._Punch,
            FxConfig.GAUNTLET_LASER: self._Laser,
            FxConfig.GAUNTLET_SWIRL_PUNCH: self._SwirlPunch,
            FxConfig.GAUNTLET_BLINDNESS_ATTACK: self._Blindness,
        }

    def ServerTick(self):
        pos = self.GetPos()
        if pos is not None and not self.IsAlive():
            # 死亡期间 goal 不再加速, travel 照常衰减
            self._CheckBlocked()
            self._Travel(self.velocity, self._InLiquid(pos))

    def MovementTick(self):
        """激活后每 tick: 有目标时转向加速并看向目标眼睛 (GauntletMovement), 没有目标时俯仰归 0 (LookControl), 然后 travel."""
        pos = self.GetPos()
        if not self.aggroed or pos is None:
            return
        self._CheckBlocked()
        accel = MathLogic.ZERO
        targetPos = None if self.target is None else compFactory.CreatePos(self.target).GetFootPos()
        targetEye = None if targetPos is None else WorldServer.GetEyePos(self.target)
        if targetEye is not None:
            self._targetPos = targetPos
            accel = self._SteerBySelector(self._attackSelector, pos)
            self._LookAt(pos, targetEye)
        else:
            rot = self._rotComp.GetRot()
            if rot is not None and rot[0] != 0.0:
                self._SetRot(0.0, rot[1])
        self._Travel(MathLogic.VecAdd(self.velocity, accel), self._InLiquid(pos))

    def IdleHeal(self):
        """原作 serverTick: 无目标时每 tick 直接回血, 不封顶到阶段线 (与其他 Boss 的 CappedHeal 不同)."""
        if self.target is None and self.GetHealth() < self.GetMaxHealth():
            self.Heal(SettingsServer.Get(self.IDLE_HEAL_KEY))

    def ShouldCancelAttack(self):
        # 休眠时原作没有任何 goal
        return not self.aggroed or super(GauntletBoss, self).ShouldCancelAttack()

    # ---------- 选招 (GauntletMoveLogic.kt) ----------

    def PerformMove(self):
        self.TrySwitchTarget()
        move = self._ChooseMove()
        self.SendStatus(move)
        return self._moves[move]()

    def _ChooseMove(self):
        """目标不是生物时出普通拳且不记历史; 否则按血量与历史加权抽取 (GauntletLogic.MoveWeights) 并记入历史."""
        target = self.target
        if target is None or not WorldServer.IsMob(target):
            return FxConfig.GAUNTLET_PUNCH
        choice = BossLogic.WeightedRandom()
        for weight, move in GauntletLogic.MoveWeights(self.GetHealth() / self.GetMaxHealth(), self.moveHistory.GetAll()):
            choice.Add(weight, move)
        move = choice.Next()
        self.moveHistory.Set(move)
        return move

    # ---------- 普通拳 (PunchAction.kt) 与转体拳 (SwirlPunchAction.kt) ----------

    def _Punch(self):
        """普通拳: 冲向出招时目标脚底的延长点, 出招时破坏面前 4x5x4 的方块并跳起; T+7 握拳, T+12 叮当声,
        T+16 起加速与撞击判定, T+56 下发 stopPunch, T+64 张手."""
        targetPos = None if self.target is None else compFactory.CreatePos(self.target).GetFootPos()
        pos = self.GetPos()
        rot = self.GetRot()
        if targetPos is None or pos is None or rot is None:
            return Config.NO_TARGET_COOLDOWN
        dashTarget = GauntletLogic.DashTarget(self.GetEyePos(), targetPos)
        WorldServer.DestroyBlocks(GauntletLogic.PunchBreakBox(pos, GauntletLogic.LookDirection(rot[1], rot[0])),
                                  self.GetDimension())
        self.velocity = MathLogic.VecAdd(self.velocity, Config.PUNCH_JUMP)
        cancel = self.ShouldCancelAttack
        events = self.postTickEvents
        events.AddEvent(TimedEvent(self._PunchClink, Config.PUNCH_CLINK_DELAY, shouldCancel=cancel))
        self._AddDash(dashTarget, Config.PUNCH_ACCELERATE_DELAY, Config.PUNCH_ACCELERATION, Config.PUNCH_UNCLENCH_DELAY,
                      False)
        events.AddEvent(TimedEvent(lambda: self.SetHitbox(Config.HITBOX_FIST), Config.CLOSE_FIST_DELAY,
                                   shouldCancel=cancel))
        events.AddEvent(TimedEvent(lambda: self.SendStatus(FxConfig.GAUNTLET_STOP_PUNCH), Config.PUNCH_UNCLENCH_DELAY,
                                   shouldCancel=cancel))
        events.AddEvent(TimedEvent(lambda: self.SetHitbox(Config.HITBOX_OPEN_HAND), Config.PUNCH_OPEN_HAND_DELAY))
        return Config.PUNCH_COOLDOWN

    def _PunchClink(self):
        FxServer.PlaySoundInRange(self.GetPos(), self.GetDimension(), Config.CLINK_SOUND, Config.PUNCH_CLINK_VOLUME,
                                  MathLogic.RandomPitch() * Config.PUNCH_CLINK_PITCH_SCALE, Config.PUNCH_CLINK_RANGE)

    def _SwirlPunch(self):
        """转体拳: 冲向出招时目标碰撞盒中心的延长点, 出招时跳起, 播旋转音并充能 (能量护盾); T+7 握拳,
        T+30 起加速与撞击判定 (充能时撞方块为带火大爆炸, 只一次), T+60 张手并结束充能."""
        aimPos = None if self.target is None else WorldServer.GetBoxCenter(self.target)
        eyePos = self.GetEyePos()
        if aimPos is None or eyePos is None:
            return Config.NO_TARGET_COOLDOWN
        dashTarget = GauntletLogic.DashTarget(eyePos, aimPos)
        self.velocity = MathLogic.VecAdd(self.velocity, Config.PUNCH_JUMP)
        FxServer.PlaySoundInRange(self.GetPos(), self.GetDimension(), Config.SPIN_PUNCH_SOUND, Config.SPIN_PUNCH_VOLUME,
                                  1.0, Config.SPIN_PUNCH_RANGE)
        self._SetEnergized(True)
        self.postTickEvents.AddEvent(TimedEvent(lambda: self.SetHitbox(Config.HITBOX_FIST), Config.CLOSE_FIST_DELAY,
                                                shouldCancel=self.ShouldCancelAttack))
        self._AddDash(dashTarget, Config.SWIRL_ACCELERATE_DELAY, Config.SWIRL_ACCELERATION,
                      Config.SWIRL_OPEN_HAND_DELAY, True)
        self.postTickEvents.AddEvent(TimedEvent(self._EndSwirl, Config.SWIRL_OPEN_HAND_DELAY))
        return Config.PUNCH_COOLDOWN

    def _EndSwirl(self):
        self.SetHitbox(Config.HITBOX_OPEN_HAND)
        self._SetEnergized(False)

    def _AddDash(self, dashTarget, start, acceleration, end, swirl):
        """冲刺: start 起 15 次朝 dashTarget 加速 (第一次 0.6), 脚底进入目标点 3 格内或攻击取消时永久停止;
        start .. end - 1 每 tick 撞击判定 (攻击取消时停止). 加速先于撞击判定 (同一 tick)."""
        amount = [Config.FIRST_ACCELERATION]

        def Accelerate():
            self.velocity = MathLogic.VecAdd(self.velocity, GauntletLogic.AccelerateTowardsTarget(
                self.GetEyePos(), self.velocity, dashTarget, amount[0]))
            amount[0] = acceleration

        def StopAccelerating():
            pos = self.GetPos()
            return (self.ShouldCancelAttack() or pos is None
                    or MathLogic.VecDistanceSq(pos, dashTarget) < Config.ACCELERATE_STOP_DISTANCE ** 2)

        self.postTickEvents.AddEvent(TimedEvent(Accelerate, start, Config.ACCELERATE_TICKS, StopAccelerating))
        self.postTickEvents.AddEvent(TimedEvent(lambda: self._WhilePunchActive(swirl), start, end - start,
                                                self.ShouldCancelAttack))

    def _WhilePunchActive(self, swirl):
        """撞方块: 上一 tick 的移动被挡且移动前速度 > 0.55 时在脚底爆炸; 撞生物: 实体包围盒内的生物逐个攻击并带飞."""
        pos = self.GetPos()
        if self.lastMoveBlocked and self.lastMoveSpeed > Config.IMPACT_MIN_SPEED:
            dim = self.GetDimension()
            if swirl and self.energized:
                WorldServer.CreateExplosion(pos, dim, SettingsServer.Get(Config.ENERGIZED_EXPLOSION_KEY), True,
                                            self.entityId)
                self._SetEnergized(False)
            else:
                WorldServer.CreateExplosion(pos, dim,
                                            self.lastMoveSpeed * SettingsServer.Get(Config.NORMAL_EXPLOSION_KEY),
                                            False, self.entityId)
        box = GauntletLogic.ImpactBox(pos)
        push = MathLogic.VecMul(self.velocity, Config.IMPACT_VELOCITY_SCALE)
        start = tuple(int(math.floor(c)) for c in box[:3])
        end = tuple(int(math.ceil(c)) for c in box[3:])
        for entityId in GameComp.GetEntitiesInSquareArea(None, start, end, self.GetDimension()):
            if entityId == self.entityId or not WorldServer.IsMob(entityId):
                continue
            other = WorldServer.GetEntityBox(entityId)
            if other is not None and MathLogic.BoxIntersects(box, other):
                self._Ram(entityId, push)

    def _Ram(self, entityId, push):
        """tryAttack (攻击力伤害, 吃无敌帧) 后 addVelocity(push). 原作改玩家的服务端速度只有伤害生效 (击退同步) 的那一 tick
        会发给客户端, 所以玩家只在这次攻击扣了血时叠加."""
        isPlayer = compFactory.CreateEngineType(entityId).GetEngineTypeStr() == _PLAYER
        attr = compFactory.CreateAttr(entityId)
        health = attr.GetAttrValue(_HEALTH)
        WorldServer.DamageByMob(entityId, self.attackDamage, self.entityId)
        if isPlayer and not attr.GetAttrValue(_HEALTH) < health:
            return
        motion = compFactory.CreateActorMotion(entityId).GetMotion() or MathLogic.ZERO
        WorldServer.SendVelocity(entityId, MathLogic.VecAdd(motion, push))

    def _SetEnergized(self, energized):
        """能量护盾 (同步数据 isEnergized): 变化时通知附近客户端 (原作只在值变化时触发 onTrackedDataSet)."""
        if energized == self.energized:
            return
        self.energized = energized
        pos = self.GetPos()
        if pos is not None:
            FxServer.Send(Config.ENERGY_EVENT, pos, self.GetDimension(), (self.entityId, energized))

    # ---------- 激光 (LaserAction.kt) ----------

    def _Laser(self):
        """激光: 出招时播蓄力音并记下当时的目标; T+25 通知客户端开始画光束, T+26..T+85 每 tick 记录该目标的碰撞盒中心,
        记满 8 条起射向最旧的一条 (滞后 7 tick; 第 7 次射向世界原点, 原作缺陷); 之后一 tick (中途取消时为取消的下一 tick)
        下发状态 9. 不握拳, 移动照常."""
        target = self.target
        pos = self.GetPos()
        if target is None or pos is None:
            return Config.NO_TARGET_COOLDOWN
        history = BossLogic.HistoricalData(MathLogic.ZERO, Config.LASER_HISTORY_SIZE)
        FxServer.PlaySoundInRange(pos, self.GetDimension(), Config.LASER_CHARGE_SOUND, Config.LASER_CHARGE_VOLUME, 1.0,
                                  Config.LASER_CHARGE_RANGE)
        cancel = self.ShouldCancelAttack
        self.postTickEvents.AddEvent(EventSeries(
            TimedEvent(lambda: self._StartLaser(target), Config.LASER_START_DELAY, shouldCancel=cancel),
            TimedEvent(lambda: self._LaserTick(target, history), 0, Config.LASER_TICKS, cancel),
            TimedEvent(lambda: self._StopLaser(history), 0)))
        return Config.LASER_COOLDOWN

    def _StartLaser(self, target):
        """同步数据 laserTarget = 目标: 客户端开始记录目标位置并画光束."""
        pos = self.GetPos()
        if pos is not None:
            FxServer.Send(Config.LASER_EVENT, pos, self.GetDimension(), (self.entityId, target))

    def _LaserTick(self, target, history):
        # 原作持有目标对象, 实体移除后仍用它最后的位置
        center = WorldServer.GetBoxCenter(target)
        history.Set(center if center is not None else history.Get())
        aim = GauntletLogic.LaserAim(history)
        if aim is not None:
            self._ApplyLaser(aim)

    def _ApplyLaser(self, aim):
        """从眼睛射向 aim 延长到 30 格: 碰到方块时 (age 为偶数) 破坏命中点周围的方块, 只伤害命中点之前的生物."""
        eyePos = self.GetEyePos()
        if eyePos is None:
            return
        dim = self.GetDimension()
        end = GauntletLogic.ExtendLaser(eyePos, aim)
        hit = WorldServer.Raycast(eyePos, end, WorldServer.BlockShapes(dim))
        if hit is not None:
            if self.age % 2 == 0:
                WorldServer.DestroyBlocks(GauntletLogic.LaserBreakBox(hit), dim)
            end = hit
        damage = self.attackDamage * Config.LASER_DAMAGE_SCALE
        low = tuple(int(math.floor(min(a, b))) for a, b in zip(eyePos, end))
        high = tuple(int(math.ceil(max(a, b))) for a, b in zip(eyePos, end))
        # findEntitiesInLine: 碰撞盒被线段从外部射入的生物 (起点在盒内不算), 逐个 tryAttack
        for entityId in GameComp.GetEntitiesInSquareArea(None, low, high, dim):
            if entityId == self.entityId or not WorldServer.IsMob(entityId):
                continue
            box = WorldServer.GetEntityBox(entityId)
            if box is not None and MathLogic.SegmentIntersectsBox(eyePos, end, box):
                WorldServer.DamageByMob(entityId, damage, self.entityId)

    def _StopLaser(self, history):
        """laserTarget 归零 (客户端停止画光束) 并下发状态 9 (laser_eye_stop)."""
        history.Clear()
        self.SendStatus(FxConfig.GAUNTLET_LASER_STOP)

    # ---------- 致盲 (BlindnessAction.kt) ----------

    def _Blindness(self):
        """致盲: 出招时播施法音; T+10 握拳, T+43 张手; T+30 选出 64 格内看得见的玩家, 通知客户端在他们身边转眼睛,
        50 tick 后 (T+81) 给他们失明 7 秒. 不判断有没有目标."""
        pos = self.GetPos()
        if pos is not None:
            FxServer.PlaySoundInRange(pos, self.GetDimension(), Config.CAST_SOUND, Config.CAST_VOLUME, 1.0,
                                      Config.CAST_RANGE)
        cancel = self.ShouldCancelAttack
        events = self.postTickEvents
        events.AddEvent(TimedEvent(lambda: self.SetHitbox(Config.HITBOX_FIST), Config.BLINDNESS_FIST_DELAY,
                                   shouldCancel=cancel))
        events.AddEvent(TimedEvent(lambda: self.SetHitbox(Config.HITBOX_OPEN_HAND), Config.BLINDNESS_OPEN_HAND_DELAY))
        events.AddEvent(TimedEvent(self._SelectBlindnessTargets, Config.BLINDNESS_SELECT_DELAY, shouldCancel=cancel))
        return Config.BLINDNESS_COOLDOWN

    def _SelectBlindnessTargets(self):
        """getPlayers(TargetPredicate.createAttackable().setBaseMaxDistance(64), 铁掌, 盒 ±64 / ±32 / ±64)."""
        pos = self.GetPos()
        eyePos = self.GetEyePos()
        if pos is None:
            return
        dim = self.GetDimension()
        shapes = WorldServer.BlockShapes(dim)
        players = [playerId for playerId in WorldServer.GetPlayersInDimension(dim)
                   if self._CanBlind(playerId, pos, eyePos, shapes)]
        if not players:
            return
        FxServer.Send(FxConfig.GAUNTLET_BLINDNESS, pos, dim, (self.entityId, players))
        self.postTickEvents.AddEvent(TimedEvent(lambda: self._Blind(players), Config.BLINDNESS_EFFECT_DELAY,
                                                shouldCancel=self.ShouldCancelAttack))

    def _CanBlind(self, playerId, pos, eyePos, shapes):
        """可攻击, 在范围内 (潜行 / 隐身缩小), 铁掌眼睛到玩家眼睛之间没有方块碰撞箱 (canSee)."""
        posComp = compFactory.CreatePos(playerId)
        playerPos = posComp.GetFootPos()
        playerEye = posComp.GetPos()
        if playerPos is None or playerEye is None or not self.CanTarget(playerId):
            return False
        if not GauntletLogic.InBlindnessRange(pos, playerPos, WorldServer.AttackDistanceScale(playerId)):
            return False
        return not WorldServer.SegmentBlocked(eyePos, playerEye, shapes)

    @staticmethod
    def _Blind(players):
        for playerId in players:
            compFactory.CreateEffect(playerId).AddEffectToEntity(Config.BLINDNESS_EFFECT, Config.BLINDNESS_SECONDS, 0,
                                                                 True)

    # ---------- 死亡 (ServerGauntletDeathHandler.kt) ----------

    def OnDeath(self, attackerId, cause):
        """致死当刻: 死亡音 (LivingEntity.damage), 状态 3 (death 动画, 受伤贴图, 清护盾), 标记变种 (客户端白闪计时).
        原作没有实体战利品表."""
        pos = self.GetPos()
        if pos is not None:
            FxServer.PlaySoundInRange(pos, self.GetDimension(), Config.DEATH_SOUND, Config.DEATH_SOUND_VOLUME)
        self.SendStatus(FxConfig.GAUNTLET_DEATH)
        compFactory.CreateEntityDefinitions(self.entityId).SetMarkVariant(Config.DEATH_MARK_VARIANT)

    def DeathTick(self):
        """deathTime == 50: 爆炸 (无来源, 4.0, 不起火), 下界岩线与箱子 (配置开时), 世界调度器 20 tick 每 tick 发经验 (实体移除后
        继续), 移除实体."""
        if self.deathTime != Config.DEATH_TICKS:
            return
        pos = self.GetPos()
        dim = self.GetDimension()
        WorldServer.CreateExplosion(pos, dim, Config.DEATH_EXPLOSION_POWER, False)
        if SettingsServer.Get(Config.SPAWN_DEBRIS_KEY):
            _CreateLoot(pos, dim)
        amount = SettingsServer.Get(Config.EXPERIENCE_DROP_KEY) // Config.EXPERIENCE_TICKS
        WorldServer.AddWorldEvent(TimedEvent(
            lambda: WorldServer.AwardExperienceAround(amount, pos, Config.EXPERIENCE_SPREAD, dim), 0,
            Config.EXPERIENCE_TICKS))
        DestroyEntity(self.entityId)

    def Aggro(self):
        """GauntletGoalHandler.afterDamage: 激活并存档 (原作 addGoals)."""
        self.aggroed = True
        self.SaveData(Config.DATA_AGGROED, True)
        compFactory.CreateEntityEvent(self.entityId).TriggerCustomEvent(self.entityId, Config.ACTIVATE_EVENT)

    # ---------- 部件命中盒 (GauntletHitboxes.kt) ----------

    def SetHitbox(self, hitbox):
        """切换姿态 (setOpenHandHitbox / setClosedFistHitbox): 部位判定与移动方向校验的盒子立即生效;
        引擎的方块碰撞箱与命中盒由实体事件换组件组, 下一帧生效. 客户端不做判定, 不需要同步.

        :param int hitbox: Config.HITBOX_OPEN_HAND / HITBOX_FIST
        """
        self.hitbox = hitbox
        self.SIZE = Config.HITBOX_SIZES[hitbox]
        compFactory.CreateEntityEvent(self.entityId).TriggerCustomEvent(self.entityId, Config.HITBOX_EVENTS[hitbox])

    def ResolveHit(self, info):
        # 窒息当作没打中: 不进伤害管线, 否则唤醒时在封印柱里每 tick 被弱点判定拒绝并叮当 (实测约 19 次)
        if info.cause == Config.IN_WALL_CAUSE:
            return False
        return super(GauntletBoss, self).ResolveHit(info)

    def GetPartObbs(self):
        """当前姿态各部件的世界有向盒 (按客户端看到的朝向); 实体不存在时为空."""
        pos = self.GetPos()
        rot = self.GetRot()
        if pos is None or rot is None:
            return []
        return GauntletLogic.PartObbs(self.hitbox, pos, rot[1], rot[0])

    def ExplosionFromBehind(self, explosionPos):
        """爆炸点在眼睛所在平面的背后 (GauntletHitboxes.shouldDamage 第 4 步)."""
        eyePos = self.GetEyePos()
        rot = self.GetRot()
        if eyePos is None or rot is None:
            return False
        return GauntletLogic.ExplosionFromBehind(eyePos, explosionPos, GauntletLogic.LookDirection(rot[1], rot[0]))


def _CreateLoot(pos, dim):
    """createLoot: 5 条下界岩线 (末端远古残骸), 再在脚底方块上一格放箱子 (朝北) 并设战利品表; 无条件替换任何方块."""
    directions = [MathLogic.VecNormalize(MathLogic.RandVec()) for _ in xrange(Config.DEBRIS_LINES)]
    for blockPos, name in GauntletLogic.DebrisBlocks(pos, directions):
        _blockInfo.SetBlockNew(blockPos, {"name": name, "aux": 0}, 0, dim)
    chestPos = (int(math.floor(pos[0])), int(math.floor(pos[1])) + 1, int(math.floor(pos[2])))
    WorldServer.PlaceLootContainer(chestPos, dim, Config.LOOT_CHEST, Config.LOOT_TABLE, Config.LOOT_CHEST_STATES)


class _HitboxHandler(BossLogic.DamageHandler):
    """弱点判定 (GauntletHitboxes.shouldDamage): 打中眼睛, 无视无敌的伤害 (虚空; /kill 不经伤害管线), 爆炸点在眼睛平面
    背后的爆炸放行; 其余拒绝: 非弹射物且直接来源是生物时把它推离铁掌 0.5, 非火焰伤害播叮当声 (铁掌防火, 实际收不到火焰伤害).
    被拒绝的弹射物由框架反弹."""

    def __init__(self, boss):
        self._boss = boss

    def ShouldDamage(self, info):
        boss = self._boss
        if info.part == Config.EYE_PART or info.BypassesInvulnerability():
            return True
        if info.IsExplosion() and info.explosionPos is not None and boss.ExplosionFromBehind(info.explosionPos):
            return True
        boss.KnockBackAttacker(info, Config.DEFLECT_KNOCKBACK)
        pos = boss.GetPos()
        if not info.IsFire() and pos is not None:
            FxServer.PlaySoundInRange(pos, boss.GetDimension(), Config.CLINK_SOUND)
        return False


class _AggroHandler(BossLogic.DamageHandler):
    """只有真正生效的伤害激活; 被拒绝, 清零, 被无敌帧挡掉的都不算."""

    def __init__(self, boss):
        self._boss = boss

    def AfterDamage(self, info, result):
        # 致死一击也以生效结算: 死后不再激活, 否则恢复方块碰撞后会被引擎挤出未拆完的封印柱 (原作死后不动)
        if result and not self._boss.aggroed and not self._boss.dead:
            self._boss.Aggro()


BossServer.RegisterBoss(GauntletBoss)
