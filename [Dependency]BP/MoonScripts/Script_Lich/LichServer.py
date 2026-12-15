# -*- coding: utf-8 -*-
"""暗夜巫妖服务端 (原作 LichEntity, LichMovement, LichMoveLogic, LichActions 的调度部分, CappedHeal, DamagedAttackerNotSeen,
CometAction, VolleyAction, CometProjectile, MagicMissileProjectile, TeleportAction, MinionAction,
CometRageAction, VolleyRageAction, MinionRageAction):
接入 Boss 共用框架, 飞行移动 (攻击时与目标保持 15..30 格, 无目标时游荡), 看向, 永夜, 选招调度 (含血量跨档后插队的暴走三招), 击退,
坠星与霜星齐射 (投射物由引擎 minecraft:projectile 飞行, 命中在 ProjectileDoHitEffectEvent 里按原作处理),
传送 (常规与被偷袭), 召唤幻翼 (原版幻翼, 生命 14), 暴走坠星, 暴走霜星, 暴走召唤, 死亡 (经验, 清除幻翼).

飞行的共用部分 (travel, 引擎速度重写, 方向校验, 看向) 在 FlightServer.FlyingBoss."""
import math
import random

from ..QuModLibs.Server import *
from ..Config import Fx as FxConfig
from ..Config import Lich as Config
from ..Script_Common import BossLogic, BossServer, FlightServer, FxServer, MathLogic, WorldLogic, WorldServer
from ..Script_Common.EventLogic import TimedEvent
from ..Script_Settings import SettingsServer
from .. import serverUtil
from . import LichLogic

_PLAYER = "minecraft:player"
_ENTITY_HIT = "ENTITY"
_SPECTATOR = enum.GameType.Spectator
_CREATIVE = enum.GameType.Creative
_HEALTH = enum.AttrType.HEALTH
_timeComp = compFactory.CreateTime(levelId)

# 仍在飞的彗星 -> 投出它的巫妖实例
_comets = {}
# 彗星 -> 上次逐 tick 检查时的脚底位置 (脚本游戏刻与引擎刻错开, 两次检查之间可能移动了 0..2 个引擎刻)
_cometPrevPos = {}


class LichBoss(FlightServer.FlyingBoss):
    IDENTIFIER = Config.LICH
    HEALTH_KEY = "lich.health"
    ATTACK_KEY = "lich.missile.damage"
    IDLE_HEAL_KEY = "lich.idleHealingPerTick"
    FOLLOW_RANGE = Config.FOLLOW_RANGE
    HP_MILESTONES = Config.HP_MILESTONES
    HITS_TO_REMEMBER = Config.HITS_TO_REMEMBER
    # 原作缺陷: 攻击取消时发的是下界铁掌的 stopAttackAnimation (6), 客户端会误播召唤霜星动画
    STOP_ATTACK_STATUS = FxConfig.GAUNTLET_STOP_ATTACK
    SIZE = Config.LICH_SIZE
    EYE_HEIGHT = Config.EYE_HEIGHT
    FLYING_SPEED = Config.FLYING_SPEED
    MASS = Config.MASS
    AIR_FRICTION = Config.AIR_FRICTION
    REACTION_DISTANCE = Config.REACTION_DISTANCE
    TOO_CLOSE_DISTANCE = Config.TOO_CLOSE_DISTANCE
    TOO_FAR_DISTANCE = Config.TOO_FAR_DISTANCE
    MAX_LOOK_YAW_CHANGE = Config.MAX_LOOK_YAW_CHANGE
    MAX_LOOK_PITCH_CHANGE = Config.MAX_LOOK_PITCH_CHANGE

    def OnInit(self, isFirstSpawn):
        self._wanderSelector = BossLogic.ValidatedTargetSelector(self._IsValidWanderDirection)
        self.moveHistory = BossLogic.HistoricalData(0, Config.MOVE_HISTORY_SIZE)
        self.positionalHistory = BossLogic.HistoricalData(MathLogic.ZERO, Config.POSITION_HISTORY_SIZE)
        # 暴走招队列: 血量跨过阶段时追加, 出招时先进先出
        self.priorityMoves = []
        self.damageHandlers = [
            BossLogic.StagedDamageHandler(Config.HP_MILESTONES,
                                          lambda: self.SendStatus(FxConfig.LICH_HP_BELOW_THRESHOLD)),
            BossLogic.DamagedAttackerNotSeen(lambda: self.target is not None, self._OnAttackedUnseen),
            BossLogic.StagedDamageHandler(Config.HP_MILESTONES, self._QueueRageMoves),
            self.damageMemory,
            _KnockbackHandler(self),
        ]
        self._moves = {
            FxConfig.LICH_COMET: self._Comet,
            FxConfig.LICH_VOLLEY: self._Volley,
            FxConfig.LICH_MINION: self._Minion,
            FxConfig.LICH_TELEPORT: self._TeleportMove,
            FxConfig.LICH_COMET_RAGE: self._CometRage,
            FxConfig.LICH_VOLLEY_RAGE: self._VolleyRage,
            FxConfig.LICH_MINION_RAGE: self._MinionRage,
        }

    def CollidesWith(self, entityId):
        # 原作巫妖 collidesWith 恒真
        return True

    # ---------- 每 tick ----------

    def ServerTick(self):
        pos = self.GetPos()
        if pos is None:
            return
        if SettingsServer.Get(Config.ETERNAL_NIGHT_KEY) and self.GetDimension() == Config.OVERWORLD:
            time = _timeComp.GetTime()
            night = LichLogic.TimeToNighttime(time)
            if time != night:
                _timeComp.SetTime(night)
        self.positionalHistory.Set(pos)
        if not self.IsAlive():
            # 死亡期间 goal 不再加速, travel 照常衰减
            self._CheckBlocked()
            self._Travel(self.velocity, self._InLiquid(pos))

    def MovementTick(self):
        """攻击移动 (有目标, 每 tick) 或游荡 (无目标, 隔 1 tick), 然后 travel."""
        pos = self.GetPos()
        if pos is None:
            return
        self._CheckBlocked()
        accel = MathLogic.ZERO
        if self.target is not None:
            targetPos = compFactory.CreatePos(self.target).GetFootPos()
            if targetPos is not None:
                self._targetPos = targetPos
                accel = self._SteerBySelector(self._attackSelector, pos)
                self._LookAt(pos, targetPos)
        elif self.age % Config.WANDER_TICK_INTERVAL == 0:
            accel = self._SteerBySelector(self._wanderSelector, pos)
            self._LookAt(pos, MathLogic.VecAdd((pos[0], pos[1] + Config.EYE_HEIGHT, pos[2]), accel))
        movement = MathLogic.VecAdd(self.velocity, accel)
        liquid = self._InLiquid(pos)
        if liquid is not None and random.random() < Config.SWIM_CHANCE:
            movement = MathLogic.VecAdd(movement, (0.0, Config.SWIM_SPEED, 0.0))
        self._Travel(movement, liquid)

    # ---------- 方向校验 (攻击时见 FlyingBoss._IsValidAttackDirection: 前方 4 格处与目标距离保持 15..30) ----------

    def _IsValidWanderDirection(self, direction):
        """原作缺陷: tooFar 用的是 "前方 4 格处在 idlePosition 50 格内" (未取反), 所以 50 格内只许朝 idlePosition 飞,
        50 格外任意方向 (效果是围着 idlePosition 来回飘)."""
        pos = self._tickPos
        probe = MathLogic.VecAdd(pos, MathLogic.VecMul(direction, Config.REACTION_DISTANCE))
        tooFar = MathLogic.WithinDistance(probe, self.idlePosition, Config.IDLE_WANDER_DISTANCE)
        movingCloser = MathLogic.MovingTowards(self.idlePosition, pos, direction)
        return BossLogic.InDesiredRange(False, tooFar, movingCloser) and self._CanMoveThrough(direction)

    # ---------- 选招 (LichMoveLogic.kt) ----------

    def PerformMove(self):
        move = self.priorityMoves.pop(0) if self.priorityMoves else self._ChooseRegularMove()
        self.SendStatus(move)
        return self._moves[move]()

    def _ChooseRegularMove(self):
        self.TrySwitchTarget()
        teleportWeight = self._TeleportWeight()
        minionWeight = 0.0 if FxConfig.LICH_MINION in self.moveHistory.GetAll() else Config.MINION_WEIGHT
        move = (BossLogic.WeightedRandom()
                .Add(1.0, FxConfig.LICH_COMET)
                .Add(1.0, FxConfig.LICH_VOLLEY)
                .Add(minionWeight, FxConfig.LICH_MINION)
                .Add(teleportWeight, FxConfig.LICH_TELEPORT)
                .Next())
        self.moveHistory.Set(move)
        return move

    def _TeleportWeight(self):
        distanceTraveled = LichLogic.PathLength(self.positionalHistory.GetAll())
        target = self.target
        if target is None:
            return 0.0
        pos = self.GetPos()
        targetPos = compFactory.CreatePos(target).GetFootPos()
        if pos is None or targetPos is None:
            return 0.0
        return LichLogic.TeleportWeight(self.InLineOfSight(target), distanceTraveled,
                                        MathLogic.VecLength(MathLogic.VecSub(targetPos, pos)))

    def InLineOfSight(self, entityId):
        """目标看得见巫妖 (LichEntity.inLineOfSight): 双方眼睛之间没有方块碰撞箱 (不算液体), 且目标朝向巫妖一侧.

        :param str entityId: 目标
        :return: bool
        """
        eyePos = self.GetEyePos()
        targetEye = WorldServer.GetEyePos(entityId)
        rot = compFactory.CreateRot(entityId).GetRot()
        if eyePos is None or targetEye is None or rot is None:
            return False
        if WorldServer.SegmentBlocked(eyePos, targetEye, WorldServer.BlockShapes(self.GetDimension())):
            return False
        return MathLogic.FacingSameDirection(serverApi.GetDirFromRot(rot), MathLogic.VecSub(eyePos, targetEye))

    def _QueueRageMoves(self):
        """血量跨过 25 / 50 / 75% 时追加暴走三招 (LichMoveLogic.stagedDamageHandler)."""
        self.priorityMoves.extend((FxConfig.LICH_COMET_RAGE, FxConfig.LICH_VOLLEY_RAGE, FxConfig.LICH_MINION_RAGE))

    # ---------- 招式 ----------

    def _Comet(self):
        """坠星 (CometAction): 目标是玩家时, 第 11 tick 准备音, 第 61 tick 向当时的目标投出彗星并播发射音."""
        if _IsPlayer(self.target):
            cancel = self.ShouldCancelAttack
            self.preTickEvents.AddEvent(TimedEvent(
                lambda: self._PlayAttackSound(Config.COMET_PREPARE_SOUND, Config.COMET_SOUND_VOLUME),
                Config.COMET_PREPARE_DELAY, shouldCancel=cancel))
            self.preTickEvents.AddEvent(TimedEvent(self._ThrowComet, Config.COMET_THROW_DELAY, shouldCancel=cancel))
        return Config.COMET_COOLDOWN

    def _ThrowComet(self):
        center = WorldServer.GetBoxCenter(self.target)
        if center is not None:
            spawnPos = MathLogic.VecAdd(self.GetEyePos(), Config.COMET_LAUNCH_OFFSET)
            _RegisterComet(self.ThrowProjectile(Config.COMET, spawnPos, center, Config.PROJECTILE_SPEED), self)
        self._PlayAttackSound(Config.COMET_SHOOT_SOUND, Config.COMET_SOUND_VOLUME)

    def _Volley(self):
        """霜星齐射 (VolleyAction): 目标是玩家时, 第 11 tick 准备音, 第 47 tick 向出招时的玩家扇形投出 5 个冰球并播发射音."""
        target = self.target
        if _IsPlayer(target):
            cancel = self.ShouldCancelAttack
            self.preTickEvents.AddEvent(TimedEvent(lambda: self._ThrowMissiles(target), Config.VOLLEY_THROW_DELAY,
                                                   shouldCancel=cancel))
            self.preTickEvents.AddEvent(TimedEvent(
                lambda: self._PlayAttackSound(Config.MISSILE_PREPARE_SOUND, Config.MISSILE_PREPARE_VOLUME),
                Config.VOLLEY_PREPARE_DELAY, shouldCancel=cancel))
        return Config.VOLLEY_COOLDOWN

    def _ThrowMissiles(self, target):
        """原作持有玩家对象, 离线后仍用其最后位置; 这里取不到位置时这一轮跳过."""
        center = WorldServer.GetBoxCenter(target)
        eyePos = self.GetEyePos()
        rot = self._rotComp.GetRot()
        if center is None or eyePos is None or rot is None:
            return
        for offset in LichLogic.MissileLaunchOffsets(serverApi.GetDirFromRot(rot)):
            self.ThrowProjectile(Config.BLUE_FIREBALL, MathLogic.VecAdd(eyePos, offset),
                                 LichLogic.MissileAimPoint(center, offset), Config.PROJECTILE_SPEED)
        self._PlayAttackSound(Config.MISSILE_SHOOT_SOUND, Config.MISSILE_SHOOT_VOLUME)

    def _PlayAttackSound(self, event, volume):
        """招式音效: 巫妖脚底, 随机音高, 发给 64 格内玩家."""
        FxServer.PlaySoundInRange(self.GetPos(), self.GetDimension(), event, volume,
                                  soundRange=Config.ATTACK_SOUND_RANGE)

    def _Minion(self):
        """召唤幻翼 (MinionAction): 目标是玩家时, 第 41 tick 对出招时的玩家召唤一只."""
        target = self.target
        if _IsPlayer(target):
            self.preTickEvents.AddEvent(TimedEvent(lambda: self.SummonMinion(target), Config.MINION_SUMMON_DELAY,
                                                   shouldCancel=self.ShouldCancelAttack))
        return Config.MINION_COOLDOWN

    def SummonMinion(self, playerId):
        """召唤一只幻翼 (MinionAction.beginSummonSingleMob), 暴走幻翼复用. 以玩家脚底为中心找落点 (距离恒 4, 原作缺陷),
        30 次都不合格时这次不召唤; 成功时立即放魔法阵并播符文音, 41 tick 后 (巫妖死亡或丢目标则取消) 生成幻翼.

        :param str playerId: 目标玩家; 取不到位置 (已离线) 时不召唤
        :return: 是否找到落点
        """
        targetPos = compFactory.CreatePos(playerId).GetFootPos()
        if targetPos is None:
            return False
        dim = compFactory.CreateDimension(playerId).GetEntityDimensionId()
        return WorldLogic.TryPlacement(
            Config.MINION_TRIES,
            lambda: WorldLogic.RangedSpawnPosition(targetPos, Config.MINION_MIN_DISTANCE, Config.MINION_MAX_DISTANCE),
            lambda pos: WorldServer.CanSpawn(pos, dim, Config.PHANTOM_SIZE),
            lambda pos: self._SummonCircle(pos, dim))

    def _SummonCircle(self, pos, dim):
        FxServer.SpawnParticle(Config.MAGIC_CIRCLE, pos, dim)
        FxServer.PlaySoundInRange(pos, dim, Config.MINION_RUNE_SOUND, soundRange=Config.ATTACK_SOUND_RANGE)
        self.preTickEvents.AddEvent(TimedEvent(lambda: self._SpawnMinion(pos, dim), Config.MINION_SPAWN_DELAY,
                                               shouldCancel=self.ShouldCancelAttack))

    def _SpawnMinion(self, pos, dim):
        """生成幻翼 (SimpleMobSpawner.spawn, 带生成烟雾), 再在巫妖处播召唤音 (幻翼没生成也播, 同原作)."""
        phantomId = System.CreateEngineEntityByTypeStr(Config.PHANTOM, pos, (0, 0), dim)
        if phantomId is not None:
            attrComp = compFactory.CreateAttr(phantomId)
            attrComp.SetAttrMaxValue(_HEALTH, Config.MINION_HEALTH)
            attrComp.SetAttrValue(_HEALTH, Config.MINION_HEALTH)
            FxServer.Send(Config.SUMMON_SMOKE_EVENT, pos, dim, (pos, Config.PHANTOM_SIZE))
        lichPos = self.GetPos()
        if lichPos is not None:
            FxServer.PlaySoundInRange(lichPos, self.GetDimension(), Config.MINION_SUMMON_SOUND,
                                      Config.MINION_SUMMON_VOLUME, Config.MINION_SUMMON_PITCH)

    def _TeleportMove(self):
        """传送 (TeleportAction.perform): 目标是玩家时传送到其附近."""
        if _IsPlayer(self.target):
            self._Teleport(self.target)
        return Config.TELEPORT_COOLDOWN

    def _Teleport(self, playerId):
        """传送到玩家附近 (TeleportAction.performTeleport); 常规传送与被偷袭传送共用.

        第一轮以玩家脚底为中心, 谓词另要求玩家看得见巫妖 (原作缺陷: 查的是巫妖当前位置, 不成立时 100 次必败);
        失败后第二轮以玩家所在列的 MOTION_BLOCKING_NO_LEAVES 高度为中心, 只用生成谓词. 两轮都失败则不传送.
        找到落点后的准备事件带 shouldCancel (死亡或无目标): 被偷袭时巫妖没有目标, 下一 tick 就被取消 (原作同样如此).
        """
        targetPos = compFactory.CreatePos(playerId).GetFootPos()
        if targetPos is None:
            return
        dim = self.GetDimension()
        if self.InLineOfSight(playerId) and self._TryTeleport(targetPos, dim):
            return
        x, z = int(math.floor(targetPos[0])), int(math.floor(targetPos[2]))
        self._TryTeleport(tuple(float(c) for c in WorldServer.TopMotionBlocking(x, z, dim)), dim)

    def _TryTeleport(self, center, dim):
        return WorldLogic.TryPlacement(
            Config.TELEPORT_TRIES,
            lambda: WorldLogic.RangedSpawnPosition(center, Config.TELEPORT_MIN_DISTANCE, Config.TELEPORT_MAX_DISTANCE),
            lambda pos: WorldServer.CanSpawn(pos, dim, Config.LICH_SIZE),
            lambda pos: self.preTickEvents.AddEvent(TimedEvent(lambda: self._PrepareTeleport(pos),
                                                               Config.TELEPORT_SOUND_DELAY,
                                                               shouldCancel=self.ShouldCancelAttack)))

    def _PrepareTeleport(self, pos):
        self._PlayAttackSound(Config.TELEPORT_PREPARE_SOUND, Config.TELEPORT_PREPARE_VOLUME)
        # 原作这一层没有 shouldCancel: 之后死亡或丢目标也照传
        self.preTickEvents.AddEvent(TimedEvent(lambda: self._FinishTeleport(pos),
                                               Config.TELEPORT_DELAY - Config.TELEPORT_SOUND_DELAY))

    def _FinishTeleport(self, pos):
        compFactory.CreatePos(self.entityId).SetFootPos(pos)
        self.SendStatus(FxConfig.LICH_END_TELEPORT)
        FxServer.PlaySoundInRange(pos, self.GetDimension(), Config.TELEPORT_SOUND, Config.TELEPORT_VOLUME,
                                  soundRange=Config.ATTACK_SOUND_RANGE)

    def _CometRage(self):
        """暴走坠星 (CometRageAction): 目标是玩家时按此刻朝向定下 6 个偏移, 第 61, 91, .., 211 tick 各投出一颗, 出招时播准备音."""
        target = self.target
        rot = self._rotComp.GetRot()
        if _IsPlayer(target) and rot is not None:
            for i, offset in enumerate(LichLogic.RageCometOffsets(serverApi.GetDirFromRot(rot))):
                self.preTickEvents.AddEvent(TimedEvent(
                    lambda o=offset: self._ThrowRageComet(target, o),
                    Config.RAGE_COMET_INITIAL_DELAY + i * Config.RAGE_COMET_BETWEEN_DELAY,
                    shouldCancel=self.ShouldCancelAttack))
            self._PlayAttackSound(Config.RAGE_PREPARE_SOUND, Config.RAGE_PREPARE_VOLUME)
        return Config.COMET_RAGE_COOLDOWN

    def _ThrowRageComet(self, target, offset):
        """从当前眼睛 + 出招时的偏移投向目标此刻的包围盒中心; 取不到目标位置时不投, 发射音照播 (同 _ThrowComet)."""
        center = WorldServer.GetBoxCenter(target)
        eyePos = self.GetEyePos()
        if center is not None and eyePos is not None:
            _RegisterComet(self.ThrowProjectile(Config.COMET, MathLogic.VecAdd(eyePos, offset), center,
                                                Config.PROJECTILE_SPEED), self)
        self._PlayAttackSound(Config.COMET_SHOOT_SOUND, Config.COMET_SOUND_VOLUME)

    def _VolleyRage(self):
        """暴走霜星 (VolleyRageAction): 目标是玩家时播准备音, 第 61, 91, 121, 151 tick 各发一波; 目标不是玩家时返回 80."""
        target = self.target
        if not _IsPlayer(target):
            return Config.VOLLEY_RAGE_NON_PLAYER_COOLDOWN
        self._PlayAttackSound(Config.MISSILE_PREPARE_SOUND, Config.MISSILE_PREPARE_VOLUME)
        for i in xrange(Config.RAGE_VOLLEY_COUNT):
            self.preTickEvents.AddEvent(TimedEvent(
                lambda wave=i: self._RageVolley(target, wave),
                Config.RAGE_VOLLEY_INITIAL_DELAY + i * Config.RAGE_VOLLEY_BETWEEN_DELAY,
                shouldCancel=self.ShouldCancelAttack))
        return Config.VOLLEY_RAGE_COOLDOWN

    def _RageVolley(self, target, wave):
        """一波平行弹幕: 偏移按此刻朝向计算, 发射点 眼睛 + 偏移, 瞄准点 目标包围盒中心 + 偏移; 取不到目标位置时这一波跳过."""
        center = WorldServer.GetBoxCenter(target)
        eyePos = self.GetEyePos()
        rot = self._rotComp.GetRot()
        if center is None or eyePos is None or rot is None:
            return
        for offset in LichLogic.RageMissileVolleys(serverApi.GetDirFromRot(rot))[wave]:
            self.ThrowProjectile(Config.BLUE_FIREBALL, MathLogic.VecAdd(eyePos, offset),
                                 MathLogic.VecAdd(center, offset), Config.PROJECTILE_SPEED)
        self._PlayAttackSound(Config.MISSILE_SHOOT_SOUND, Config.MISSILE_SHOOT_VOLUME)

    def _MinionRage(self):
        """暴走召唤 (MinionRageAction): 目标是玩家时在第 41, 78, .., 253 tick 各召唤一只幻翼 (SummonMinion)."""
        target = self.target
        if _IsPlayer(target):
            for delay in LichLogic.RageMinionDelays():
                self.preTickEvents.AddEvent(TimedEvent(lambda: self.SummonMinion(target), delay,
                                                       shouldCancel=self.ShouldCancelAttack))
        return Config.MINION_RAGE_COOLDOWN

    # ---------- 投射物命中 (MagicMissileProjectile; 彗星见模块函数 _CometImpact) ----------

    def MissileHit(self, entityId, missileId):
        """冰球命中实体: 攻击力伤害; 命中生物时再加缓慢 (不论伤害是否生效)."""
        self.HurtByProjectile(entityId, missileId)
        if WorldServer.IsMob(entityId):
            compFactory.CreateEffect(entityId).AddEffectToEntity(
                Config.MISSILE_SLOWNESS, SettingsServer.Get(Config.MISSILE_DURATION_KEY) / 20.0,
                SettingsServer.Get(Config.MISSILE_POTENCY_KEY), True)

    # ---------- 受伤 ----------

    def _OnAttackedUnseen(self, attackerId):
        """没有目标时被攻击 (DamagedAttackerNotSeen): 攻击者是玩家时走传送流程, 不发状态 9, 不影响出招冷却
        (巫妖仍无目标时准备事件下一 tick 即被取消, 见 _Teleport)."""
        if _IsPlayer(attackerId):
            self._Teleport(attackerId)

    def TakeKnockback(self, strength, dx, dz):
        """击退 (LivingEntity.takeKnockback, 击退抗性 0): 水平速度减半后减去 normalize(dx, dz) * strength; 巫妖在空中, 竖直不变.

        :param float strength: 击退强度
        :param float dx: 方向 x (从巫妖指向来源)
        :param float dz: 方向 z
        """
        # 同原版: 方向近乎为零时换成随机的微小方向
        while dx * dx + dz * dz < 1e-5:
            dx = (random.random() - random.random()) * 0.01
            dz = (random.random() - random.random()) * 0.01
        nx, _, nz = MathLogic.VecMul(MathLogic.VecNormalize((dx, 0.0, dz)), strength)
        vx, vy, vz = self.velocity
        self.velocity = (vx / 2.0 - nx, vy, vz / 2.0 - nz)

    # ---------- 死亡 (LichEntity.onDeath) ----------

    def OnDeath(self, attackerId, cause):
        """引擎原生死亡 (约 20 tick 后移除): 死后第 1..18 tick 每 tick 在眼点发经验 (世界调度器, 实体移除后用最后的眼点),
        杀死 100 格盒内的全部幻翼, 下发状态 3. 死亡音 (实体声音) 与战利品 (minecraft:loot) 由引擎处理;
        尸体沿用 ServerTick 里死亡期间的速度衰减, 永夜随实例移除停止 (原作 serverTick 在死亡动画期间照常运行)."""
        pos = self.GetPos()
        if pos is None:
            return
        dim = self.GetDimension()
        amount = int(SettingsServer.Get(Config.EXPERIENCE_DROP_KEY) / float(Config.DEATH_EXPERIENCE_TICKS))
        lastEye = [self.GetEyePos()]

        def Award():
            lastEye[0] = self.GetEyePos() or lastEye[0]
            WorldServer.AwardExperience(amount, lastEye[0], dim)

        # 事件里加入的世界事件下一刻才计时, 延迟 0 即死后第 1 tick (同原作 preTickEvents)
        WorldServer.AddWorldEvent(TimedEvent(Award, 0, Config.DEATH_EXPERIENCE_TICKS))
        blockPos = tuple(int(math.floor(c)) for c in pos)
        start = tuple(c - Config.DEATH_PHANTOM_RANGE for c in blockPos)
        end = tuple(c + 1 + Config.DEATH_PHANTOM_RANGE for c in blockPos)
        for entityId in GameComp.GetEntitiesInSquareArea(None, start, end, dim):
            if compFactory.CreateEngineType(entityId).GetEngineTypeStr() == Config.PHANTOM:
                GameComp.KillEntity(entityId)
        self.SendStatus(FxConfig.LICH_DEATH)


class _KnockbackHandler(BossLogic.DamageHandler):
    """受伤生效且有攻击者时击退 (LivingEntity.damage 的 takeKnockback(0.4)): 弹射物沿其水平速度方向, 否则背离攻击者.
    引擎侧击退抗性为 1, 击退只作用在脚本维护的速度上."""

    def __init__(self, boss):
        self._boss = boss

    def AfterDamage(self, info, result):
        # shortcut: 没有攻击者的伤害 (火, 窒息等) 与爆炸不击退; 原作按 no_knockback 标签和爆炸冲量处理, 需要时补
        if not result or info.attackerId is None or info.IsExplosion():
            return
        if info.projectileId is not None:
            motion = compFactory.CreateActorMotion(info.projectileId).GetMotion()
            if motion is not None:
                self._boss.TakeKnockback(Config.KNOCKBACK_STRENGTH, -motion[0], -motion[2])
                return
        pos = self._boss.GetPos()
        attackerPos = compFactory.CreatePos(info.attackerId).GetFootPos()
        if pos is not None and attackerPos is not None:
            dx, _, dz = MathLogic.VecSub(attackerPos, pos)
            self._boss.TakeKnockback(Config.KNOCKBACK_STRENGTH, dx, dz)


def _IsPlayer(entityId):
    return entityId is not None and compFactory.CreateEngineType(entityId).GetEngineTypeStr() == _PLAYER


def _RegisterComet(cometId, owner):
    """登记刚投出的彗星 (原作彗星的 impactAction 闭包, 不存档); 有彗星时才逐 tick 检查箭和监听伤害."""
    if not _comets:
        serverUtil.AddGameTick(_CometGameTick)
        ListenForEvent(Events.DamageEvent, None, _CometDamageEvent)
    _comets[cometId] = owner


def _CometImpact(cometId):
    """彗星 onImpact (命中方块 / 实体, 被攻击), 只触发一次: 投出它的巫妖实体还在时在彗星当前位置爆炸 (威力读配置, 来源巫妖,
    不起火, 破坏方块看 mobGriefing), 然后移除彗星. 未登记的彗星 (原作从存档加载的彗星没有 impactAction) 不处理,
    由引擎命中时移除. 爆炸同步触发范围内其他彗星的 DamageEvent (实测), 它们在爆炸调用里接着引爆, 同原作."""
    owner = _comets.pop(cometId, None)
    _cometPrevPos.pop(cometId, None)
    if owner is None:
        return
    if not _comets:
        serverUtil.RemoveGameTick(_CometGameTick)
        UnListenForEvent(Events.DamageEvent, None, _CometDamageEvent)
    pos = compFactory.CreatePos(cometId).GetFootPos()
    if pos is None:
        return
    # 原作只要求主人实体还在 (死亡动画中的巫妖仍算 LivingEntity)
    if owner.GetPos() is not None:
        WorldServer.CreateExplosion(pos, compFactory.CreateDimension(cometId).GetEntityDimensionId(),
                                    SettingsServer.Get(Config.COMET_EXPLOSION_KEY), False, owner.entityId)
    DestroyEntity(cometId)


def _CometDamageEvent(args):
    """引擎对彗星造成的伤害 (爆炸等) 同原作 damage -> onImpact."""
    if args["entityId"] in _comets:
        _CometImpact(args["entityId"])


def _CometGameTick():
    """箭 / 三叉戟打中彗星, 或彗星进了岩浆 / 火 / 仙人掌时引爆; 已不存在的彗星去掉登记."""
    for cometId in list(_comets):
        pos = compFactory.CreatePos(cometId).GetFootPos()
        if pos is None or _InIgniteBlock(cometId, _cometPrevPos.get(cometId, pos), pos) or \
                _ShotByProjectile(cometId, pos):
            _CometImpact(cometId)
        else:
            _cometPrevPos[cometId] = pos


def _InIgniteBlock(cometId, prevPos, pos):
    """彗星碰撞盒中心从上次检查到现在经过的格里有岩浆 / 火 / 仙人掌 (两次检查之间常移动约 3 格, 只查当前格会漏过一格厚的火)."""
    half = Config.COMET_BOX[4] / 2.0
    name = WorldServer.BlockNameReader(compFactory.CreateDimension(cometId).GetEntityDimensionId())
    return any(name(cell) in Config.COMET_IGNITE_BLOCKS for cell in
               MathLogic.SegmentVoxels((prevPos[0], prevPos[1] + half, prevPos[2]), (pos[0], pos[1] + half, pos[2])))


def _ShotByProjectile(cometId, pos):
    """本 tick 是否有飞行中的箭 / 三叉戟穿过彗星 (原版投射物命中判定: 线段对目标碰撞盒外扩 0.3);
    双方都在移动, 用相对位移线段 (各自 位置 - 速度 -> 位置) 判定."""
    cometMotion = compFactory.CreateActorMotion(cometId).GetMotion() or MathLogic.ZERO
    start = tuple(int(math.floor(c - Config.COMET_BREAKER_SEARCH)) for c in pos)
    end = tuple(int(math.ceil(c + Config.COMET_BREAKER_SEARCH)) for c in pos)
    dim = compFactory.CreateDimension(cometId).GetEntityDimensionId()
    for entityId in GameComp.GetEntitiesInSquareArea(None, start, end, dim):
        if compFactory.CreateEngineType(entityId).GetEngineTypeStr() not in Config.COMET_BREAKERS:
            continue
        motion = compFactory.CreateActorMotion(entityId).GetMotion()
        arrowPos = compFactory.CreatePos(entityId).GetFootPos()
        # 插在方块上的箭速度为 0, 不再命中
        if not motion or not any(motion) or arrowPos is None:
            continue
        relative = MathLogic.VecSub(arrowPos, pos)
        if MathLogic.SegmentHitsBox(MathLogic.VecSub(relative, MathLogic.VecSub(motion, cometMotion)), relative,
                                    Config.COMET_PROJECTILE_HIT_BOX):
            return True
    return False


@AllowCall
@InjectRPCPlayerId
def CometAttacked(playerId, cometId):
    """玩家近战打中彗星 (客户端按视线判定, 见 LichClient): 彗星在攻击距离内时引爆 (原作 damage -> onImpact)."""
    gameType = GameComp.GetPlayerGameType(playerId)
    eyePos = compFactory.CreatePos(playerId).GetPos()
    cometPos = compFactory.CreatePos(cometId).GetFootPos()
    if cometId not in _comets or gameType == _SPECTATOR or eyePos is None or cometPos is None:
        return
    reach = Config.COMET_CREATIVE_REACH if gameType == _CREATIVE else Config.COMET_REACH
    center = MathLogic.VecAdd(cometPos, (0.0, Config.COMET_BOX[4] / 2.0, 0.0))
    if MathLogic.VecDistanceSq(eyePos, center) <= reach * reach:
        _CometImpact(cometId)


@Listen(Events.ProjectileDoHitEffectEvent)
def ProjectileDoHitEffectEvent(args):
    """彗星与冰球命中 (BaseThrownItemEntity.onCollision). 直接命中幻翼时穿过 (ExemptEntities, 取消这次碰撞);
    其余命中后由引擎移除 (remove_on_hit). 事件里投射物的位置是碰撞前的位置 (实测), 即原作的爆炸点 / 落地音位置.
    主人实体已不在时彗星只移除不爆炸, 冰球不造成伤害."""
    projectileId = args["id"]
    identifier = compFactory.CreateEngineType(projectileId).GetEngineTypeStr()
    if identifier != Config.COMET and identifier != Config.BLUE_FIREBALL:
        return
    entityHit = args["hitTargetType"] == _ENTITY_HIT
    if entityHit and compFactory.CreateEngineType(args["targetId"]).GetEngineTypeStr() in Config.PROJECTILE_EXEMPT:
        args["cancel"] = True
    elif identifier == Config.COMET:
        _CometImpact(projectileId)
    elif entityHit:
        owner = BossServer.GetBoss(args["srcId"])
        if isinstance(owner, LichBoss):
            owner.MissileHit(args["targetId"], projectileId)
    else:
        pos = compFactory.CreatePos(projectileId).GetFootPos()
        if pos is not None:
            FxServer.PlaySoundInRange(pos, compFactory.CreateDimension(projectileId).GetEntityDimensionId(),
                                      Config.MISSILE_LAND_SOUND, pitch=1.0)


BossServer.RegisterBoss(LichBoss)
