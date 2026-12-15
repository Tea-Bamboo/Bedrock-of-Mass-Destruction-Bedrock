# -*- coding: utf-8 -*-
"""虚空之花服务端 (原作 VoidBlossomEntity, VoidBlossomHitboxes, VoidBlossomCompoundHitbox, VoidBlossomSpikeTick,
LightBlockPlacer, LightBlockRemover, VoidBlossomDropExpDeathTick, VoidBlossomMoveLogic, SpikeAction, SpikeWaveAction,
SporeAction, BladeAction, SporeBallProjectile, PetalBladeProjectile, BlossomAction): 接入 Boss 共用框架, 出场音, 看向目标,
姿态命中盒与部位判定, 部位反伤, 接触荆棘, 发光, 选招, 地刺, 刺浪, 孢子, 叶刃, 两种投射物的命中与孢子球落地, 开花,
死亡 (掉落, 70 tick 光照渐暗, 倒下音, 逐 tick 经验, 移除).

投射物由引擎 minecraft:projectile 飞行 (runtime_identifier 为雪球时每 tick "先移动, 速度乘 0.99, 再减重力",
与原作 ThrownEntity 一致, 已实测); 命中在 ProjectileDoHitEffectEvent 里按原作处理. 回复花与禁壁方块见 BlossomBlockServer,
洞窟重置见 RepairServer. 死亡由框架自管 (CUSTOM_DEATH): 原作死亡期间 serverTick 照常运行, 接触荆棘也照常伤人."""
import math
import random

from ..QuModLibs.Server import *
from ..Config import Blocks as BlocksConfig
from ..Config import Fx as FxConfig
from ..Config import VoidBlossom as Config
from ..Script_Common import BossLogic, BossServer, FxServer, MathLogic, RiftLogic, RiftServer, WorldLogic, WorldServer
from ..Script_Common.EventLogic import EventSeries, TimedEvent
from ..Script_Settings import SettingsServer
from . import BlossomBlockServer, VoidBlossomLogic

_PLAYER = "minecraft:player"
_ENTITY_HIT = "ENTITY"
_LIGHT_BLOCK = {"name": Config.LIGHT_BLOCK, "aux": 0}
_AIR_BLOCK = {"name": BlocksConfig.AIR, "aux": 0}
_MOSS_BLOCK = {"name": Config.MOSS_BLOCK, "aux": 0}
_HEAL_BLOSSOM = {"name": Config.HEAL_BLOSSOM, "aux": 0}
_blockInfo = compFactory.CreateBlockInfo(levelId)

_SPIKE = FxConfig.VOID_BLOSSOM_SPIKE
_SPIKE_WAVE = FxConfig.VOID_BLOSSOM_SPIKE_WAVE
_SPORE = FxConfig.VOID_BLOSSOM_SPORE
_BLADE = FxConfig.VOID_BLOSSOM_BLADE
_BLOSSOM = FxConfig.VOID_BLOSSOM_BLOSSOM

_SPIKE_POINTS = MathLogic.BuildBlockCircle(Config.SPIKE_RADIUS)
_SPORE_POINTS = MathLogic.BuildBlockCircle(Config.SPORE_RADIUS)
_BLOCK_CENTER = (0.5, 0.5, 0.5)


def _BuildRings(radii):
    """每圈为该半径内的格点减去内圈 (buildBlockCircle(r).subtract(...))."""
    rings = []
    inner = set()
    for radius in radii:
        points = MathLogic.BuildBlockCircle(radius)
        rings.append([point for point in points if point not in inner])
        inner.update(points)
    return rings


# 149, 464, 760 格
_SPIKE_WAVE_RINGS = _BuildRings(Config.SPIKE_WAVE_RADII)

# 初始俯仰换成旋转矩阵, 供 MathLogic.PartObbs 使用
_HITBOX_PARTS = dict(
    (hitbox, [(name, size, offset, parent, MathLogic.RotationX(pitch)) for name, size, offset, parent, pitch in parts])
    for hitbox, parts in Config.HITBOX_PARTS.items())


class VoidBlossomBoss(BossServer.BossBase):
    IDENTIFIER = Config.IDENTIFIER
    HEALTH_KEY = "voidBlossom.health"
    ARMOR_KEY = "voidBlossom.armor"
    ATTACK_KEY = "voidBlossom.attack"
    IDLE_HEAL_KEY = "voidBlossom.idleHealingPerTick"
    FOLLOW_RANGE = Config.FOLLOW_RANGE
    IDLE_ARMOR = Config.IDLE_ARMOR
    HP_MILESTONES = Config.HP_MILESTONES
    STOP_ATTACK_STATUS = FxConfig.VOID_BLOSSOM_STOP_ATTACK
    CUSTOM_DEATH = True

    def OnInit(self, isFirstSpawn):
        # 原作在构造函数里加入, 从存档加载时同样会播
        self.preTickEvents.AddEvent(TimedEvent(self._PlaySpawnSound, Config.SPAWN_SOUND_DELAY))
        # 原作 shouldSpawnBlossoms: 血量跨过阶段时置位, 选招时取走并清零 (P19)
        self.shouldSpawnBlossoms = False
        self._rotComp = compFactory.CreateRot(self.entityId)
        self._entityEventComp = compFactory.CreateEntityEvent(self.entityId)
        # 原作姿态是不存档的追踪数据, 加载后回到 Idle; 组件组会存档, 这里同步重置
        self.SetHitbox(Config.HITBOX_IDLE)
        self.damageHandlers = [
            BossLogic.StagedDamageHandler(Config.HP_MILESTONES, self._OnHpMilestone),
            _SpikedPartHandler(self),
            self.damageMemory,
        ]
        self._moves = {
            _SPIKE: self._Spike,
            _SPIKE_WAVE: self._SpikeWave,
            _SPORE: self._Spore,
            _BLADE: self._Blade,
            _BLOSSOM: self._Blossom,
        }

    def ServerTick(self):
        pos = self.GetPos()
        dim = self.GetDimension()
        # 原作死亡期间 LightBlockPlacer 先写回 15, 同 tick 被 LightBlockRemover 覆盖; 这里死亡期间只写递减等级, tick 末状态相同
        if not self.dead:
            self._PlaceLight(pos, dim)
        self._ContactThorns(pos, dim)

    def MovementTick(self):
        """攻击时看向目标 (原作攻击 goal 的 tickAction lookAtTarget)."""
        if self.target is None:
            return
        # shortcut: 非玩家目标取脚底而不是眼睛 (只影响俯仰角, 俯仰不参与判定与渲染), 有地方用到俯仰时改取眼高
        targetPos = compFactory.CreatePos(self.target).GetPos()
        eyePos = self.GetEyePos()
        rot = self._rotComp.GetRot()
        if targetPos is None or eyePos is None or rot is None:
            return
        pitch, yaw = rot
        yaw, pitch = BossLogic.LookAtAngles(eyePos, targetPos, yaw, pitch, Config.MAX_LOOK_YAW_CHANGE,
                                            Config.MAX_LOOK_PITCH_CHANGE)
        self._rotComp.SetRot((pitch, yaw))

    # ---------- 选招 (VoidBlossomMoveLogic.kt) ----------

    def PerformMove(self):
        self.TrySwitchTarget()
        move = self.ChooseMove()
        if move is None:
            return Config.NO_TARGET_COOLDOWN
        # 招式因目标不是玩家而什么都不做时, 状态字节照发
        self.SendStatus(move)
        return self._moves[move]()

    def ChooseMove(self):
        """选招: 开花标志置位时取走并必出开花, 否则按距离与血量加权抽取.

        :return: 招式状态字节; 目标已不存在时为 None (原作目标不是 LivingEntity)
        """
        targetPos = compFactory.CreatePos(self.target).GetFootPos() if self.target is not None else None
        pos = self.GetPos()
        if targetPos is None or pos is None:
            return None
        if self.shouldSpawnBlossoms:
            self.shouldSpawnBlossoms = False
            return _BLOSSOM
        hp = float(self.GetHealth()) / self.GetMaxHealth()
        far = MathLogic.VecDistanceSq(targetPos, pos) > Config.SHORT_DISTANCE * Config.SHORT_DISTANCE
        short = 0.0 if far else 1.0
        return (BossLogic.WeightedRandom()
                .Add(1.0, _SPIKE)
                .Add(short, _SPIKE_WAVE)
                .Add(short if hp < Config.HP_MILESTONES[Config.SPORE_HP_INDEX] else 0.0, _SPORE)
                .Add(1.0 if hp < Config.HP_MILESTONES[Config.BLADE_HP_INDEX] else 0.0, _BLADE)
                .Next())

    # ---------- 地刺 (SpikeAction.kt) ----------

    def _Spike(self):
        target = self.target
        if not _IsPlayer(target):
            return Config.NON_PLAYER_COOLDOWN
        dim = self.GetDimension()
        spikes = self._NewSpikes(dim, Config.SPIKE_INDICATOR, Config.SPIKE_DELAY)
        FxServer.PlaySoundInRange(self.GetPos(), dim, Config.BURROW_SOUND, Config.BURROW_SOUND_VOLUME,
                                  soundRange=Config.SPIKE_SOUND_RANGE)
        self.preTickEvents.AddEvent(EventSeries(
            TimedEvent(lambda: self.SetHitbox(Config.HITBOX_SPIKE), Config.SPIKE_HITBOX_DELAY,
                       shouldCancel=self.ShouldCancelAttack),
            TimedEvent(lambda: self.SetHitbox(Config.HITBOX_IDLE), Config.SPIKE_IDLE_DELAY)))
        for i in xrange(Config.SPIKE_ROUNDS):
            self.preTickEvents.AddEvent(TimedEvent(lambda: self._SpikeRound(spikes, target),
                                                   Config.SPIKE_INITIAL_DELAY + i * Config.SPIKE_ROUND_INTERVAL,
                                                   shouldCancel=self.ShouldCancelAttack))
        return Config.SPIKE_COOLDOWN

    def _SpikeRound(self, spikes, target):
        targetPos = compFactory.CreatePos(target).GetFootPos()
        if targetPos is None:
            return
        placement = WorldLogic.ApproximatePlayerNextPosition(WorldServer.GetPlayerPositions(target), targetPos)
        dim = spikes.dim
        FxServer.PlaySoundInRange(placement, dim, Config.SPIKE_INDICATOR_SOUND, soundRange=Config.SPIKE_SOUND_RANGE)
        grounds = spikes.TryPlaceRifts([MathLogic.VecAdd(placement, point) for point in _SPIKE_POINTS])
        self.preTickEvents.AddEvent(TimedEvent(lambda: self._SpikeBurst(placement, grounds, dim), Config.SPIKE_DELAY,
                                               shouldCancel=self.ShouldCancelAttack))

    def _SpikeBurst(self, placement, grounds, dim):
        FxServer.PlaySoundInRange(placement, dim, Config.SPIKE_SOUND, Config.SPIKE_SOUND_VOLUME,
                                  soundRange=Config.SPIKE_SOUND_RANGE)
        _SendSpikes(grounds, dim)

    # ---------- 刺浪 (SpikeWaveAction.kt) ----------

    def _SpikeWave(self):
        if not _IsPlayer(self.target):
            return Config.NON_PLAYER_COOLDOWN
        cancel = self.ShouldCancelAttack
        self.preTickEvents.AddEvent(EventSeries(
            TimedEvent(lambda: self.SetHitbox(Config.HITBOX_SPIKE_WAVE_1), Config.SPIKE_WAVE_FIRST_HITBOX_DELAY,
                       shouldCancel=cancel),
            TimedEvent(lambda: self.SetHitbox(Config.HITBOX_SPIKE_WAVE_2), Config.SPIKE_WAVE_HITBOX_INTERVAL,
                       shouldCancel=cancel),
            TimedEvent(lambda: self.SetHitbox(Config.HITBOX_SPIKE_WAVE_3), Config.SPIKE_WAVE_HITBOX_INTERVAL,
                       shouldCancel=cancel),
            TimedEvent(lambda: self.SetHitbox(Config.HITBOX_IDLE), Config.SPIKE_WAVE_HITBOX_INTERVAL)))
        spikes = self._NewSpikes(self.GetDimension(), Config.SPIKE_WAVE_INDICATOR, Config.SPIKE_WAVE_DELAY)
        for i, delay in enumerate(Config.SPIKE_WAVE_DELAYS):
            self.preTickEvents.AddEvent(TimedEvent(lambda i=i: self._SpikeWaveRing(spikes, i), delay,
                                                   shouldCancel=cancel))
        return Config.SPIKE_WAVE_COOLDOWN

    def _SpikeWaveRing(self, spikes, index):
        pos = self.GetPos()
        dim = spikes.dim
        grounds = spikes.TryPlaceRifts([MathLogic.VecAdd(pos, point) for point in _SPIKE_WAVE_RINGS[index]])
        self.preTickEvents.AddEvent(TimedEvent(lambda: self._SpikeWaveBurst(index, grounds, dim),
                                               Config.SPIKE_WAVE_DELAY, shouldCancel=self.ShouldCancelAttack))
        self._PlayRingSound(index, dim, Config.SPIKE_WAVE_INDICATOR_SOUND, Config.SPIKE_WAVE_INDICATOR_VOLUME,
                            Config.SPIKE_WAVE_INDICATOR_PITCH)

    def _SpikeWaveBurst(self, index, grounds, dim):
        _SendSpikes(grounds, dim)
        self._PlayRingSound(index, dim, Config.SPIKE_SOUND, Config.SPIKE_SOUND_VOLUME, MathLogic.RandomPitch())

    def _PlayRingSound(self, index, dim, event, volume, pitch):
        """第 1 圈在 Boss 位置播一次, 第 2, 3 圈在北东南西距 Boss 一个半径处各播一次 (playSoundsInRadius)."""
        pos = self.GetPos()
        if index == 0:
            positions = [pos]
        else:
            radius = Config.SPIKE_WAVE_RADII[index]
            positions = [MathLogic.VecAdd(pos, MathLogic.VecMul(direction, radius))
                         for direction in Config.SPIKE_WAVE_SOUND_DIRECTIONS]
        for soundPos in positions:
            FxServer.PlaySoundInRange(soundPos, dim, event, volume, pitch, Config.SPIKE_WAVE_SOUND_RANGE)

    # ---------- 地刺共用 (Spikes.kt) ----------

    def _NewSpikes(self, dim, indicator, riftTime):
        return RiftServer.Spikes(self, dim, indicator, riftTime, self._SpikeImpact,
                                 lambda pos, name=None: _IsSpikeOpen(pos, dim, name))

    def _SpikeImpact(self, entityId):
        WorldServer.DamageByMob(entityId, self.attackDamage, self.entityId)

    # ---------- 孢子 (SporeAction.kt) ----------

    def _Spore(self):
        target = self.target
        if not _IsPlayer(target):
            return Config.NON_PLAYER_COOLDOWN
        cancel = self.ShouldCancelAttack
        self.preTickEvents.AddEvent(EventSeries(
            TimedEvent(lambda: self.SetHitbox(Config.HITBOX_SPORE), Config.SPORE_HITBOX_DELAY, shouldCancel=cancel),
            TimedEvent(lambda: self.SetHitbox(Config.HITBOX_IDLE), Config.SPORE_IDLE_DELAY)))
        self.preTickEvents.AddEvent(TimedEvent(self._PlaySporePrepareSound, Config.SPORE_PREPARE_DELAY))
        self.preTickEvents.AddEvent(TimedEvent(lambda: self._ThrowSpore(target), Config.SPORE_THROW_DELAY,
                                               shouldCancel=cancel))
        return Config.SPORE_COOLDOWN

    def _PlaySporePrepareSound(self):
        pos = self.GetPos()
        if pos is not None:
            FxServer.PlaySoundInRange(pos, self.GetDimension(), Config.SPORE_PREPARE_SOUND, Config.SPORE_PREPARE_VOLUME,
                                      soundRange=Config.SPORE_PREPARE_RANGE)

    def _ThrowSpore(self, target):
        # 玩家 GetPos 为眼睛位置
        targetEye = compFactory.CreatePos(target).GetPos()
        eyePos = self.GetEyePos()
        if targetEye is None or eyePos is None:
            return
        self.ThrowProjectile(Config.SPORE_BALL, eyePos, targetEye, Config.SPORE_BALL_SPEED,
                             Config.THROW_GRAVITY_COMPENSATION)

    # ---------- 叶刃 (BladeAction.kt) ----------

    def _Blade(self):
        target = self.target
        if not _IsPlayer(target):
            return Config.NON_PLAYER_COOLDOWN
        cancel = self.ShouldCancelAttack
        self.preTickEvents.AddEvent(EventSeries(
            TimedEvent(lambda: self.SetHitbox(Config.HITBOX_PETAL), Config.BLADE_HITBOX_DELAY, shouldCancel=cancel),
            TimedEvent(lambda: self.SetHitbox(Config.HITBOX_IDLE), Config.BLADE_IDLE_DELAY)))
        for delay in Config.BLADE_ROUND_DELAYS:
            self.preTickEvents.AddEvent(TimedEvent(lambda: self._BladeRound(target), delay, shouldCancel=cancel))
        return Config.BLADE_COOLDOWN

    def _BladeRound(self, target):
        box = WorldServer.GetEntityBox(target)
        eyePos = self.GetEyePos()
        if box is None or eyePos is None:
            return
        center = MathLogic.VecMul(MathLogic.VecAdd(box[:3], box[3:]), 0.5)
        targets = VoidBlossomLogic.BladeTargets(eyePos, center, MathLogic.RandSign() * Config.BLADE_TILT)
        FxServer.PlaySoundInRange(self.GetPos(), self.GetDimension(), Config.BLADE_SOUND, Config.BLADE_SOUND_VOLUME,
                                  soundRange=Config.BLADE_SOUND_RANGE)
        spawnPos = MathLogic.VecAdd(eyePos, Config.BLADE_SPAWN_OFFSET)
        for point in targets:
            self.ThrowProjectile(Config.PETAL_BLADE, spawnPos, point, Config.PETAL_BLADE_SPEED, 0.0)

    # ---------- 投射物 (SporeBallProjectile.kt, PetalBladeProjectile.kt) ----------

    def SporeImpact(self, sporeId):
        """孢子球命中方块 (doExplosion). 引擎上报命中时球还在碰撞前的位置 (实测), 即原作落地后停留的位置."""
        pos = compFactory.CreatePos(sporeId).GetFootPos()
        if pos is None:
            return
        dim = compFactory.CreateDimension(sporeId).GetEntityDimensionId()
        compFactory.CreateEntityDefinitions(sporeId).SetMarkVariant(Config.SPORE_IMPACTED_VARIANT)
        FxServer.SendEntityStatus(sporeId, Config.SPORE_BALL, FxConfig.SPORE_BALL_LAND)
        FxServer.PlaySoundInRange(pos, dim, Config.SPORE_LAND_SOUND,
                                  pitch=MathLogic.RandomPitch() + Config.SPORE_LAND_PITCH_OFFSET)
        # 引擎把球插在碰撞点上, 下一 tick 放回碰撞前的位置 (原作落地后速度恒为 0, 原地不动)
        posComp = compFactory.CreatePos(sporeId)
        WorldServer.AddWorldEvent(TimedEvent(lambda: posComp.SetFootPos(pos), 0))
        WorldServer.AddWorldEvent(TimedEvent(lambda: _SporeExplode(sporeId, pos, dim), Config.SPORE_EXPLOSION_DELAY))
        bottomY = BlocksConfig.MIN_BUILD_HEIGHT.get(dim, 0)
        isOpen = lambda cell, name=None: _IsSpikeOpen(cell, dim, name)
        isTopSolid = lambda cell, name: WorldServer.IsTopSolid(cell, dim, name)
        findPos = lambda point, blockName: RiftLogic.FindRiftPos(point, blockName, isTopSolid, isOpen, bottomY,
                                                                 Config.SPORE_SEARCH_HEIGHT, Config.SPORE_MAX_DROP)
        rifts = RiftServer.RiftBurst(self, dim, Config.SPORE_INDICATOR, Config.SPORE_COLUMN, Config.SPORE_EXPLOSION_DELAY,
                                     self._SporeColumnHit, isOpen, findPos)
        center = MathLogic.VecAdd(tuple(math.floor(c) for c in pos), _BLOCK_CENTER)
        rifts.TryPlaceRifts([MathLogic.VecAdd(center, point) for point in _SPORE_POINTS])

    def _SporeColumnHit(self, entityId):
        # 原作 this.owner?.let: Boss 已不在世界里时不伤害也不加中毒
        if self.GetPos() is None:
            return
        WorldServer.DamageByMob(entityId, self.attackDamage, self.entityId)
        compFactory.CreateEffect(entityId).AddEffectToEntity(Config.SPORE_POISON, Config.SPORE_POISON_SECONDS,
                                                             Config.SPORE_POISON_AMPLIFIER, True)

    # ---------- 开花 (BlossomAction.kt) ----------

    def _Blossom(self):
        """开花: 8 朵回复花依次种在 15 格外 (不论目标类型); 回血与禁壁剥落见 BlossomBlockServer."""
        cancel = self.ShouldCancelAttack
        self.preTickEvents.AddEvent(EventSeries(
            TimedEvent(lambda: self.SetHitbox(Config.HITBOX_SPIKE_WAVE_3), Config.BLOSSOM_HITBOX_DELAY,
                       shouldCancel=cancel),
            TimedEvent(lambda: self.SetHitbox(Config.HITBOX_IDLE), Config.BLOSSOM_IDLE_DELAY)))
        pos = self.GetPos()
        dim = self.GetDimension()
        positions = VoidBlossomLogic.BlossomPositions(pos)
        random.shuffle(positions)
        protectedCount = VoidBlossomLogic.ProtectedBlossomCount(float(self.GetHealth()) / self.GetMaxHealth())
        FxServer.PlaySoundInRange(pos, dim, Config.BLOSSOM_SOUND, Config.BLOSSOM_SOUND_VOLUME, Config.BLOSSOM_SOUND_PITCH,
                                  Config.BLOSSOM_SOUND_RANGE)
        for i, blossomPos in enumerate(positions):
            self.preTickEvents.AddEvent(TimedEvent(
                lambda blossomPos=blossomPos, walled=i < protectedCount: _PlaceBlossom(blossomPos, walled, dim),
                Config.BLOSSOM_PLACE_DELAY + i * Config.BLOSSOM_PLACE_INTERVAL, shouldCancel=cancel))
        return Config.BLOSSOM_COOLDOWN

    # ---------- 命中盒 (VoidBlossomHitboxes.kt, VoidBlossomCompoundHitbox.kt) ----------

    def SetHitbox(self, hitbox):
        """切换命中盒姿态 (原作 dataTracker.set(hitboxTrackedData, id)). 脚本的部位判定立即生效;
        引擎命中盒与客户端 query.variant 由实体事件换组件组, 下一帧生效.

        :param int hitbox: Config.HITBOX_*
        """
        self.hitbox = hitbox
        self._entityEventComp.TriggerCustomEvent(self.entityId, Config.HITBOX_EVENT % hitbox)

    def GetPartObbs(self):
        """当前姿态各部件的有向盒 (世界坐标); 根部件随 Boss 朝向转动, 绕 Y 轴 -yaw (同原作 rootYaw).

        :return: list of (部件名, 有向盒); 实体不存在时为空
        """
        pos = self.GetPos()
        rot = self._rotComp.GetRot()
        if pos is None or rot is None:
            return []
        return MathLogic.PartObbs(_HITBOX_PARTS[self.hitbox], pos, MathLogic.RotationY(-rot[1]))

    # ---------- 接触荆棘与发光 (VoidBlossomSpikeTick.kt, LightBlockPlacer.kt) ----------

    def _ContactThorns(self, pos, dim):
        box = MathLogic.BoxOffset(Config.THORNS_BOX, pos)
        start = tuple(int(math.floor(c)) for c in box[:3])
        end = tuple(int(math.ceil(c)) for c in box[3:])
        for entityId in GameComp.GetEntitiesInSquareArea(None, start, end, dim):
            if entityId == self.entityId or not WorldServer.IsMob(entityId):
                continue
            targetBox = WorldServer.GetEntityBox(entityId)
            if targetBox is None or not MathLogic.BoxIntersects(box, targetBox):
                continue
            feet = ((targetBox[0] + targetBox[3]) * 0.5, targetBox[1], (targetBox[2] + targetBox[5]) * 0.5)
            if MathLogic.VecDistanceSq(feet, pos) < Config.THORNS_RANGE_SQ:
                self.HurtByThorns(entityId)

    def HurtByThorns(self, entityId):
        """荆棘伤害 (原作 damageSources.thorns(Boss), 数值为攻击力); 带击退, 无敌帧由引擎处理."""
        compFactory.CreateHurt(entityId).Hurt(self.attackDamage, Config.THORNS_CAUSE, self.entityId, None, True)

    def _PlaceLight(self, pos, dim):
        blockPos = tuple(int(math.floor(c)) for c in pos)
        # 原作每 tick 写一次; 同一状态的 setBlockState 不产生更新, 这里已是光源时跳过
        if _blockInfo.GetBlockNew(blockPos, dim)["name"] != Config.LIGHT_BLOCK:
            _blockInfo.SetBlockNew(blockPos, _LIGHT_BLOCK, 0, dim)

    # ---------- 死亡 (LivingEntity.onDeath, LightBlockRemover.kt, VoidBlossomDropExpDeathTick.kt) ----------

    def OnDeath(self, attackerId, cause):
        """死亡当刻: 死亡音, 按实体战利品表掉落, 通知客户端 (状态 3 播烟雾; 标记变种切死亡动画, 去受击红色并渐暗)."""
        pos = self.GetPos()
        dim = self.GetDimension()
        FxServer.PlaySoundInRange(pos, dim, Config.DEATH_SOUND, Config.DEATH_SOUND_VOLUME)
        _DropLoot(self.entityId, pos, dim, attackerId)
        compFactory.CreateEntityDefinitions(self.entityId).SetMarkVariant(Config.DEATH_MARK_VARIANT)
        self.SendStatus(FxConfig.VOID_BLOSSOM_DEATH)

    def DeathTick(self):
        pos = self.GetPos()
        dim = self.GetDimension()
        blockPos = tuple(int(math.floor(c)) for c in pos)
        level = VoidBlossomLogic.DeathLightLevel(self.deathTime)
        _blockInfo.SetBlockNew(blockPos, {"name": Config.LIGHT_BLOCK_PREFIX + str(level), "aux": 0}, 0, dim)
        if self.deathTime == Config.FALL_SOUND_TICK:
            FxServer.PlaySoundInRange(pos, dim, Config.FALL_SOUND, Config.FALL_SOUND_VOLUME,
                                      soundRange=Config.FALL_SOUND_RANGE)
        if self.deathTime == 1:
            self._ScheduleDeathExperience(pos, dim)
        if self.deathTime == Config.DEATH_TICKS:
            if _blockInfo.GetBlockNew(blockPos, dim)["name"].startswith(Config.LIGHT_BLOCK_PREFIX):
                _blockInfo.SetBlockNew(blockPos, _AIR_BLOCK, 0, dim)
            self.SendStatus(FxConfig.VOID_BLOSSOM_DEATH_PARTICLES)
            DestroyEntity(self.entityId)

    def _ScheduleDeathExperience(self, pos, dim):
        """deathTime == 1 时排入经验: deathTime 50..69 每 tick 一次; 倒下方向与原点在此刻取定."""
        rot = self._rotComp.GetRot()
        fallDirection = VoidBlossomLogic.FallDirection(rot) if rot is not None else MathLogic.ZERO
        origin = MathLogic.VecAdd(pos, Config.DEATH_ORIGIN_OFFSET)
        amount = VoidBlossomLogic.DeathExperiencePerTick(SettingsServer.Get(Config.DEATH_EXPERIENCE_KEY))
        award = lambda: WorldServer.AwardExperience(
            amount, VoidBlossomLogic.DeathScatterPos(origin, fallDirection, Config.DEATH_EXPERIENCE_SPREAD), dim)
        self.preTickEvents.AddEvent(TimedEvent(award, Config.DEATH_TICKS - Config.DEATH_EXPERIENCE_TICKS - 1,
                                               Config.DEATH_EXPERIENCE_TICKS))

    # ---------- 其他 ----------

    def GetEyePos(self):
        """眼睛位置 (脚底 + 8.5); 实体不存在时为 None."""
        pos = self.GetPos()
        return None if pos is None else (pos[0], pos[1] + Config.EYE_HEIGHT, pos[2])

    def _OnHpMilestone(self):
        self.shouldSpawnBlossoms = True

    def _PlaySpawnSound(self):
        pos = self.GetPos()
        if pos is None:
            return
        FxServer.PlaySoundInRange(pos, self.GetDimension(), Config.SPAWN_SOUND, Config.SPAWN_SOUND_VOLUME,
                                  Config.SPAWN_SOUND_PITCH)


def _IsPlayer(entityId):
    return entityId is not None and compFactory.CreateEngineType(entityId).GetEngineTypeStr() == _PLAYER


def _DropLoot(entityId, pos, dim, attackerId):
    """按实体战利品表掉落 (LivingEntity.drop, 战利品表无条件); mobLoot 规则关闭时不掉.
    引擎接口要以一名附近的玩家调用 (文档要求), 取击杀者, 否则取同维度最近的玩家; 维度里没有玩家时不掉落."""
    if not WorldServer.MobLoot():
        return
    killer = attackerId if _IsPlayer(attackerId) else None
    caller = killer
    if caller is None:
        distances = [(MathLogic.VecDistanceSq(compFactory.CreatePos(playerId).GetFootPos() or pos, pos), playerId)
                     for playerId in WorldServer.GetPlayersInDimension(dim)]
        caller = min(distances)[1] if distances else None
    if caller is not None:
        compFactory.CreateActorLoot(caller).SpawnLootTableWithActor(pos, entityId, killer, attackerId)


def _IsSpikeOpen(pos, dim, name=None):
    """地刺与孢子球的可替换判定 (Spikes.isOpenBlock, SporeBallProjectile.isOpenBlock): 原版可替换, 另加苔藓地毯.
    name 为已读到的方块名, None 时现读."""
    if name is None:
        name = _blockInfo.GetBlockNew(pos, dim)["name"]
    return WorldServer.IsOpenBlock(pos, dim, name) or name == Config.SPIKE_OPEN_EXTRA


def _SendSpikes(grounds, dim):
    """下发尖刺 (sendSpikePacket): 同一方块重复时客户端只留一根 (原作按方块坐标存), 这里先去重."""
    FxServer.SendPositions(FxConfig.VOID_BLOSSOM_SPIKES, list(set(grounds)), dim)


def _PlaceBlossom(blossomPos, walled, dim):
    """种一朵回复花: 苔藓, 其上回复花, 放置粒子与出击音; walled 时用 24 格禁壁围住 (无视原方块直接覆盖)."""
    x, y, z = blossomPos
    _blockInfo.SetBlockNew(blossomPos, _MOSS_BLOCK, 0, dim)
    _blockInfo.SetBlockNew((x, y + 1, z), _HEAL_BLOSSOM, 0, dim)
    center = MathLogic.VecAdd(blossomPos, _BLOCK_CENTER)
    FxServer.Send(FxConfig.VOID_BLOSSOM_PLACE, center, dim, (center,))
    FxServer.PlaySoundInRange(blossomPos, dim, Config.BLOSSOM_PLACE_SOUND, soundRange=Config.BLOSSOM_PLACE_SOUND_RANGE)
    if walled:
        BlossomBlockServer.PlaceVineCage([MathLogic.VecAdd(blossomPos, offset)
                                          for offset in VoidBlossomLogic.VINE_WALL_OFFSETS], dim)


def _SporeExplode(sporeId, pos, dim):
    """孢子球落地 30 tick 后: 爆炸音, 移除 (世界级调度器, 不随 Boss 取消)."""
    FxServer.PlaySoundInRange(pos, dim, Config.SPORE_IMPACT_SOUND, Config.SPORE_IMPACT_VOLUME)
    DestroyEntity(sporeId)


@Listen(Events.ProjectileDoHitEffectEvent)
def ProjectileDoHitEffectEvent(args):
    """投射物命中 (BaseThrownItemEntity.onCollision). 两种投射物都穿过虚空之花 (ExemptEntities, 取消这次碰撞);
    主人不是已加载的 Boss 时 (原作 owner 不是 LivingEntity) 不造成伤害, 孢子球落地时直接移除."""
    identifier = compFactory.CreateEngineType(args["id"]).GetEngineTypeStr()
    if identifier != Config.SPORE_BALL and identifier != Config.PETAL_BLADE:
        return
    entityHit = args["hitTargetType"] == _ENTITY_HIT
    if entityHit and compFactory.CreateEngineType(args["targetId"]).GetEngineTypeStr() == Config.IDENTIFIER:
        args["cancel"] = True
        return
    owner = BossServer.GetBoss(args["srcId"])
    if identifier == Config.PETAL_BLADE:
        # 命中实体或方块后由引擎移除 (remove_on_hit)
        if entityHit and owner is not None:
            owner.HurtByProjectile(args["targetId"], args["id"])
    elif entityHit:
        # 孢子球命中实体不落地, 继续飞 (原作 entityHit 不 discard)
        args["cancel"] = True
        if owner is not None:
            owner.HurtByProjectile(args["targetId"], args["id"])
    elif compFactory.CreateEntityDefinitions(args["id"]).GetMarkVariant() != Config.SPORE_IMPACTED_VARIANT:
        if owner is None:
            DestroyEntity(args["id"])
        else:
            owner.SporeImpact(args["id"])


class _SpikedPartHandler(BossLogic.DamageHandler):
    """部位反伤 (VoidBlossomCompoundHitbox.afterDamage): 伤害生效, 命中当前姿态的荆棘部位且不是弹射物时,
    攻击者受荆棘伤害."""

    def __init__(self, boss):
        self._boss = boss

    def AfterDamage(self, info, result):
        boss = self._boss
        if (result and info.attackerId is not None and info.projectileId is None and not info.IsProjectile()
                and info.part in Config.SPIKED_PARTS[boss.hitbox]):
            boss.HurtByThorns(info.attackerId)


BossServer.RegisterBoss(VoidBlossomBoss)
