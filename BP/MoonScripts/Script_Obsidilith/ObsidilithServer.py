# -*- coding: utf-8 -*-
"""黑曜巨石柱服务端 (原作 ObsidilithEntity, ObsidilithMoveLogic, BurstAction, WaveAction, SpikeAction, AnvilAction,
PillarAction, ShieldDamageHandler, ObsidilithRuneBlock, ObsidilithUtils.onDeath): 接入 Boss 共用框架, 选招, 迸发, 火浪,
地刺, 铁砧, 石柱防御, 符文登记与护盾, 死亡柱与战利品."""
import itertools
import math
import random

from ..QuModLibs.Server import *
from ..Config import Fx as FxConfig
from ..Config import Obsidilith as Config
from ..Script_Common import BossLogic, BossServer, FxServer, MathLogic, RiftServer, WorldLogic, WorldServer
from ..Script_Common.EventLogic import Event, TimedEvent
from ..Script_Settings import SettingsServer

_BURST = FxConfig.OBSIDILITH_BURST
_WAVE = FxConfig.OBSIDILITH_WAVE
_SPIKE = FxConfig.OBSIDILITH_SPIKE
_ANVIL = FxConfig.OBSIDILITH_ANVIL
_PILLAR_DEFENSE = FxConfig.OBSIDILITH_PILLAR_DEFENSE

_BURST_POINTS = MathLogic.BuildBlockCircle(Config.BURST_RADIUS)
_WAVE_POINTS = MathLogic.BuildBlockCircle(Config.WAVE_RADIUS)
_SPIKE_POINTS = MathLogic.BuildBlockCircle(Config.SPIKE_RADIUS)
_ANVIL_POINTS = MathLogic.BuildBlockCircle(Config.ANVIL_RADIUS)

_PILLAR_CIRCLE = MathLogic.BuildBlockCircle(Config.DEATH_PILLAR_RADIUS)
# 死亡柱的经验在第 0 层后 15 * 5 + 20 tick 内发完; 柱子区块常加载到这之后
_PILLAR_KEEP_LOADED_TICKS = Config.DEATH_PILLAR_TOP_LAYER * Config.DEATH_PILLAR_LAYER_TICKS + Config.EXPERIENCE_TICKS
_pillarAreaIds = itertools.count()

_BLOCK_CENTER = (0.5, 0.5, 0.5)
_PILLAR_BLOCK = {"name": Config.PILLAR_BLOCK, "aux": 0}
_RUNE_BLOCK = {"name": Config.RUNE, "aux": 0}
_DEATH_PILLAR_BLOCK = {"name": Config.DEATH_PILLAR_BLOCK, "aux": 0}
_blockInfo = compFactory.CreateBlockInfo(levelId)
_chunkSource = compFactory.CreateChunkSource(levelId)


class ObsidilithBoss(BossServer.BossBase):
    IDENTIFIER = Config.IDENTIFIER
    HEALTH_KEY = "obsidilith.health"
    ARMOR_KEY = "obsidilith.armor"
    ATTACK_KEY = "obsidilith.attack"
    IDLE_HEAL_KEY = "obsidilith.idleHealingPerTick"
    FOLLOW_RANGE = Config.FOLLOW_RANGE
    IDLE_ARMOR = Config.IDLE_ARMOR
    IMMUNE_EFFECTS = Config.IMMUNE_EFFECTS
    HP_MILESTONES = Config.HP_MILESTONES

    def OnInit(self, isFirstSpawn):
        # 原作在构造函数里加入, 从存档加载时同样会播
        self.preTickEvents.AddEvent(TimedEvent(self._PlaySpawnSound, Config.SPAWN_SOUND_DELAY))
        self.moveHistory = BossLogic.HistoricalData(0)
        self.shouldDoPillarDefense = False
        flat = self.LoadData(Config.DATA_ACTIVE_PILLARS, [])
        self.activePillars = set(tuple(int(c) for c in flat[i:i + 3]) for i in xrange(0, len(flat), 3))
        # None: 第一次 ServerTick 必定同步给客户端 (存档里的 mark_variant 可能已过时)
        self.isShielded = None
        self._definitionsComp = compFactory.CreateEntityDefinitions(self.entityId)
        self.damageHandlers = [
            BossLogic.StagedDamageHandler(Config.HP_MILESTONES, self._OnHpMilestone),
            _ShieldDamageHandler(self),
            self.damageMemory,
        ]
        self._moves = {
            _BURST: self._Burst,
            _WAVE: self._Wave,
            _SPIKE: self._Spike,
            _ANVIL: self._Anvil,
            _PILLAR_DEFENSE: self._PillarDefense,
        }

    def ServerTick(self):
        pos = self.GetPos()
        dim = self.GetDimension()
        blockPos = tuple(int(math.floor(c)) for c in pos)
        stale = [rune for rune in self.activePillars
                 if _blockInfo.GetBlockNew(rune, dim)["name"] != Config.RUNE
                 or MathLogic.VecDistanceSq(rune, blockPos) >= Config.RUNE_MAX_DISTANCE_SQ]
        if stale:
            self.activePillars.difference_update(stale)
            self._SaveActivePillars()
        shielded = bool(self.activePillars)
        if shielded != self.isShielded:
            self.isShielded = shielded
            # 客户端渲染控制器按 query.mark_variant 显示护盾覆盖层
            self._definitionsComp.SetMarkVariant(int(shielded))
        if self.age % Config.RUNE_PARTICLE_INTERVAL == 0 and self.activePillars:
            start = MathLogic.VecAdd(random.choice(list(self.activePillars)), _BLOCK_CENTER)
            eyePos = (pos[0], pos[1] + Config.EYE_HEIGHT, pos[2])
            for i, point in enumerate(MathLogic.LinePoints(start, eyePos, Config.RUNE_PARTICLE_POINTS)):
                self.preTickEvents.AddEvent(TimedEvent(
                    lambda point=point: FxServer.SpawnParticle(Config.RUNE_PARTICLE, point, dim), i))

    def AddActivePillar(self, pos):
        if pos not in self.activePillars:
            self.activePillars.add(pos)
            self._SaveActivePillars()

    def _SaveActivePillars(self):
        self.SaveData(Config.DATA_ACTIVE_PILLARS, [c for pos in self.activePillars for c in pos])

    def _OnHpMilestone(self):
        self.shouldDoPillarDefense = True

    def PerformMove(self):
        self.TrySwitchTarget()
        move = self.ChooseMove()
        # 招式因目标类型不对而什么都不做时, 状态字节照发
        self.SendStatus(move)
        return self._moves[move]()

    def ChooseMove(self):
        """选招 (ObsidilithMoveLogic.chooseMove).

        :return: 招式状态字节
        """
        targetPos = compFactory.CreatePos(self.target).GetFootPos() if self.target is not None else None
        pos = self.GetPos()
        if targetPos is None or pos is None:
            # 原作目标不是 LivingEntity 时直接返回迸发, 不记入历史
            return _BURST
        if self.shouldDoPillarDefense:
            self.shouldDoPillarDefense = False
            move = _PILLAR_DEFENSE
        else:
            close = MathLogic.VecDistanceSq(targetPos, pos) < Config.MOVE_CLOSE_DISTANCE_SQ
            anvilBanned = close or _ANVIL in self.moveHistory.GetAll()
            move = (BossLogic.WeightedRandom()
                    .Add(1.0 if close else 0.0, _BURST)
                    .Add(0.0 if anvilBanned else 1.0, _ANVIL)
                    .Add(0.0 if close else 1.0, _SPIKE)
                    .Add(0.5 if close else 1.0, _WAVE)
                    .Next())
        self.moveHistory.Set(move)
        return move

    # ---------- 迸发 (BurstAction.kt) ----------

    def _Burst(self):
        pos = self.GetPos()
        dim = self.GetDimension()
        rift = RiftServer.RiftBurst(self, dim, Config.BURST_INDICATOR, Config.BURST_COLUMN, Config.BURST_DELAY,
                                    self._BurstImpact)
        FxServer.PlaySoundInRange(pos, dim, Config.PREPARE_SOUND, Config.PREPARE_SOUND_VOLUME,
                                  Config.BURST_PREPARE_PITCH, Config.ATTACK_SOUND_RANGE)
        WorldServer.AddWorldEvent(TimedEvent(self._PlayBurstSound, Config.BURST_DELAY, shouldCancel=self._IsDead))
        rift.TryPlaceRifts([MathLogic.VecAdd(pos, point) for point in _BURST_POINTS])
        return Config.BURST_COOLDOWN

    def _PlayBurstSound(self):
        FxServer.PlaySoundInRange(self.GetPos(), self.GetDimension(), Config.BURST_SOUND, Config.BURST_SOUND_VOLUME,
                                  soundRange=Config.ATTACK_SOUND_RANGE)

    def _BurstImpact(self, entityId):
        _Launch(entityId, Config.BURST_LAUNCH_Y)
        WorldServer.DamageByMob(entityId, self.attackDamage, self.entityId)

    # ---------- 火浪 (WaveAction.kt) ----------

    def _Wave(self):
        target = self.target
        pos = self.GetPos()
        # 原作持有目标对象, 目标死后仍能取到最后位置; 基岩实体移除后取不到, 退回出招时的位置
        lastTargetPos = compFactory.CreatePos(target).GetFootPos() if target is not None else None
        if lastTargetPos is None or pos is None:
            return Config.WAVE_COOLDOWN
        dim = self.GetDimension()
        rift = RiftServer.RiftBurst(self, dim, Config.WAVE_INDICATOR, Config.WAVE_COLUMN, Config.WAVE_DELAY,
                                    self._WaveImpact)
        FxServer.PlaySoundInRange(pos, dim, Config.PREPARE_SOUND, Config.PREPARE_SOUND_VOLUME,
                                  Config.WAVE_PREPARE_PITCH, Config.ATTACK_SOUND_RANGE)
        WorldServer.AddWorldEvent(TimedEvent(lambda: self._StartWave(rift, target, lastTargetPos),
                                             Config.WAVE_START_DELAY, shouldCancel=self._IsDead))
        return Config.WAVE_COOLDOWN

    def _StartWave(self, rift, target, lastTargetPos):
        pos = self.GetPos()
        targetPos = compFactory.CreatePos(target).GetFootPos() or lastTargetPos
        direction = MathLogic.VecMul(MathLogic.VecNormalize(MathLogic.VecSub(targetPos, pos)), Config.WAVE_RADIUS)
        start = MathLogic.VecAdd(pos, direction)
        end = MathLogic.VecAdd(start, MathLogic.VecMul(direction, Config.WAVE_RINGS * 1.5))
        for i, center in enumerate(MathLogic.LinePoints(start, end, Config.WAVE_RINGS)):
            WorldServer.AddWorldEvent(TimedEvent(lambda center=center: self._WaveRing(rift, center),
                                                 i * Config.WAVE_RING_INTERVAL, shouldCancel=self._IsDead))

    def _WaveRing(self, rift, center):
        FxServer.PlaySoundInRange(center, rift.dim, Config.WAVE_INDICATOR_SOUND, Config.WAVE_INDICATOR_VOLUME,
                                  soundRange=Config.WAVE_SOUND_RANGE)
        WorldServer.AddWorldEvent(TimedEvent(
            lambda: FxServer.PlaySoundInRange(center, rift.dim, Config.WAVE_SOUND, Config.WAVE_SOUND_VOLUME,
                                              soundRange=Config.WAVE_SOUND_RANGE),
            Config.WAVE_DELAY, shouldCancel=self._IsDead))
        rift.TryPlaceRifts([MathLogic.VecAdd(center, point) for point in _WAVE_POINTS])

    def _WaveImpact(self, entityId):
        _Launch(entityId, Config.WAVE_LAUNCH_Y)
        compFactory.CreateAttr(entityId).SetEntityOnFire(Config.WAVE_FIRE_SECONDS)
        WorldServer.DamageByMob(entityId, self.attackDamage, self.entityId)

    # ---------- 地刺 (SpikeAction.kt) ----------

    def _Spike(self):
        target = self.target
        if target is None or compFactory.CreateEngineType(target).GetEngineTypeStr() != "minecraft:player":
            return Config.SPIKE_NON_PLAYER_COOLDOWN
        dim = self.GetDimension()
        rift = RiftServer.RiftBurst(self, dim, Config.SPIKE_INDICATOR, Config.SPIKE_COLUMN, Config.SPIKE_DELAY,
                                    self._SpikeImpact)
        FxServer.PlaySoundInRange(self.GetPos(), dim, Config.PREPARE_SOUND, Config.PREPARE_SOUND_VOLUME,
                                  Config.SPIKE_PREPARE_PITCH, Config.ATTACK_SOUND_RANGE)
        for i in xrange(Config.SPIKE_ROUNDS):
            WorldServer.AddWorldEvent(TimedEvent(lambda: self._SpikeRound(rift, target),
                                                 Config.SPIKE_INITIAL_DELAY + i * Config.SPIKE_ROUND_INTERVAL,
                                                 shouldCancel=self._IsDead))
        return Config.SPIKE_COOLDOWN

    def _SpikeRound(self, rift, target):
        targetPos = compFactory.CreatePos(target).GetFootPos()
        if targetPos is None:
            return
        placement = WorldLogic.ApproximatePlayerNextPosition(WorldServer.GetPlayerPositions(target), targetPos)
        FxServer.PlaySoundInRange(placement, rift.dim, Config.SPIKE_INDICATOR_SOUND, soundRange=Config.SPIKE_SOUND_RANGE)
        WorldServer.AddWorldEvent(TimedEvent(
            lambda: FxServer.PlaySoundInRange(placement, rift.dim, Config.SPIKE_SOUND, Config.SPIKE_SOUND_VOLUME,
                                              soundRange=Config.SPIKE_SOUND_RANGE),
            Config.SPIKE_DELAY, shouldCancel=self._IsDead))
        rift.TryPlaceRifts([MathLogic.VecAdd(placement, point) for point in _SPIKE_POINTS])

    def _SpikeImpact(self, entityId):
        WorldServer.DamageByMob(entityId, self.attackDamage, self.entityId)
        # 伤害被无敌帧挡掉时同样施加
        compFactory.CreateEffect(entityId).AddEffectToEntity(Config.SPIKE_SLOWNESS, Config.SPIKE_SLOWNESS_SECONDS,
                                                             Config.SPIKE_SLOWNESS_AMPLIFIER, True)

    # ---------- 铁砧 (AnvilAction.kt) ----------

    def _Anvil(self):
        target = self.target
        pos = self.GetPos()
        # 同火浪: 目标实体移除后退回出招时的位置
        lastTargetPos = compFactory.CreatePos(target).GetFootPos() if target is not None else None
        if lastTargetPos is None or pos is None:
            return Config.ANVIL_COOLDOWN
        FxServer.PlaySoundInRange(pos, self.GetDimension(), Config.PREPARE_SOUND, Config.PREPARE_SOUND_VOLUME,
                                  Config.ANVIL_PREPARE_PITCH, Config.ATTACK_SOUND_RANGE)
        WorldServer.AddWorldEvent(TimedEvent(lambda: self._AnvilTeleport(target, lastTargetPos),
                                             Config.ANVIL_TELEPORT_DELAY, shouldCancel=self._IsDead))
        return Config.ANVIL_COOLDOWN

    def _AnvilTeleport(self, target, lastTargetPos):
        dim = self.GetDimension()
        targetPos = compFactory.CreatePos(target).GetFootPos() or lastTargetPos
        teleportPos = (targetPos[0], targetPos[1] + Config.ANVIL_HEIGHT, targetPos[2])
        originalPos = self.GetPos()
        self._posComp.SetFootPos(teleportPos)
        FxServer.PlaySoundInRange(teleportPos, dim, Config.ANVIL_TELEPORT_SOUND, Config.ANVIL_TELEPORT_VOLUME,
                                  soundRange=Config.ATTACK_SOUND_RANGE)
        indicators = []
        for point in _ANVIL_POINTS:
            x, y, z = (int(math.floor(c)) for c in MathLogic.VecAdd(point, targetPos))
            ground = WorldServer.FindGroundBelow((x, y + Config.ANVIL_INDICATOR_SEARCH_UP, z), dim)
            # 原作判定 "地面上一格的 y != 0", 末地 (bottomY 0) 找不到地面时也成立
            if ground[1] + 1 != 0:
                indicators.append(MathLogic.VecAdd(ground, Config.ANVIL_INDICATOR_OFFSET))
        FxServer.SpawnParticles(Config.ANVIL_INDICATOR, indicators, dim)
        # 服务端查不到 onGround: 开始下落后 y 连续几刻不再下降视为落地 (瞬移后引擎要停 2 刻才开始下落,
        # 下落中脚本刻与引擎刻错开也会偶尔读到同一高度); 迟迟不下落 (卡在方块里) 也视为落地.
        # condition 每刻只调用一次, 由它推进状态
        state = {"y": teleportPos[1], "fell": False, "still": 0, "landed": False}

        def checkLanded():
            pos = self.GetPos()
            if pos is None:
                # 实体已移除, 由 shouldCancel 移除事件
                return False
            y = pos[1]
            if y < state["y"]:
                state["fell"] = True
                state["still"] = 0
            else:
                state["still"] += 1
            state["y"] = y
            limit = Config.ANVIL_LAND_STILL_TICKS if state["fell"] else Config.ANVIL_FALL_START_TICKS
            state["landed"] = state["still"] >= limit or y < 0
            return state["landed"]

        WorldServer.AddWorldEvent(Event(checkLanded, lambda: self._AnvilLand(originalPos),
                                        shouldCancel=lambda: self._IsDead() or state["landed"]))

    def _AnvilLand(self, originalPos):
        WorldServer.CreateExplosion(self.GetPos(), self.GetDimension(), SettingsServer.Get(Config.ANVIL_EXPLOSION_KEY),
                                    False, self.entityId)
        WorldServer.AddWorldEvent(TimedEvent(lambda: self._AnvilReturn(originalPos), Config.ANVIL_RETURN_DELAY,
                                             shouldCancel=self._IsDead))

    def _AnvilReturn(self, originalPos):
        self._posComp.SetFootPos(originalPos)
        FxServer.PlaySoundInRange(self.GetPos(), self.GetDimension(), Config.ANVIL_TELEPORT_SOUND,
                                  Config.ANVIL_RETURN_VOLUME, soundRange=Config.ATTACK_SOUND_RANGE)

    # ---------- 石柱防御 (PillarAction.kt) ----------

    def _PillarDefense(self):
        pos = self.GetPos()
        dim = self.GetDimension()
        # 方向方形采样再归一化 (对角偏多), 4 根必放, 可重叠
        grounds = []
        for _ in xrange(Config.PILLAR_COUNT):
            direction = MathLogic.VecNormalize(MathLogic.PlaneProject(MathLogic.RandVec(), MathLogic.Y_AXIS))
            position = MathLogic.VecAdd(MathLogic.VecMul(direction, Config.PILLAR_XZ_DISTANCE), pos)
            x, y, z = (int(math.floor(c)) for c in position)
            # 原作从这里再向下找一次地面并检查高差, 结果恒等于第一次, 是死代码 (Prompt.md 0.5 第 7 条)
            grounds.append(WorldServer.FindGroundBelow((x, y + Config.PILLAR_SEARCH_UP, z), dim))
        FxServer.PlaySoundInRange(pos, dim, Config.PREPARE_SOUND, Config.PREPARE_SOUND_VOLUME,
                                  Config.PILLAR_PREPARE_PITCH, Config.ATTACK_SOUND_RANGE)
        eyePos = (pos[0], pos[1] + Config.EYE_HEIGHT, pos[2])
        linePoints = []
        for x, y, z in grounds:
            linePoints.extend(MathLogic.LinePoints(eyePos, (x + 0.5, y + 0.5, z + 0.5), Config.PILLAR_LINE_POINTS))
            FxServer.SpawnParticle(Config.PILLAR_INDICATOR, (x, y + Config.PILLAR_INDICATOR_HEIGHT, z), dim,
                                   Config.PILLAR_INDICATOR_SPREAD, Config.PILLAR_INDICATOR_COUNT)
        FxServer.SpawnParticles(Config.PILLAR_LINE_INDICATOR, linePoints, dim)
        WorldServer.AddWorldEvent(TimedEvent(lambda: _BuildPillars(grounds, dim), Config.PILLAR_DELAY,
                                             shouldCancel=self._IsDead))
        return Config.PILLAR_DEFENSE_COOLDOWN

    # ---------- 死亡 (ObsidilithUtils.onDeath) ----------

    def OnDeath(self, attackerId, cause):
        """爆炸, 16 层黑曜石柱, 柱顶潜影盒, 逐 tick 经验; 全部在世界调度器上, 实体移除后继续."""
        pos = self.GetPos()
        if pos is None or not SettingsServer.Get(Config.SPAWN_PILLAR_ON_DEATH_KEY):
            return
        dim = self.GetDimension()
        blockPos = tuple(int(math.floor(c)) for c in pos)
        WorldServer.CreateExplosion(pos, dim, Config.DEATH_EXPLOSION_POWER, False, self.entityId)
        PlacePillarLayers(blockPos, dim, _DEATH_PILLAR_BLOCK, pos)
        topDelay = Config.DEATH_PILLAR_TOP_LAYER * Config.DEATH_PILLAR_LAYER_TICKS
        boxPos = (blockPos[0], blockPos[1] + Config.DEATH_PILLAR_TOP_LAYER + 1, blockPos[2])
        WorldServer.AddWorldEvent(TimedEvent(
            lambda: WorldServer.PlaceLootContainer(boxPos, dim, Config.LOOT_BOX, Config.LOOT_TABLE), topDelay))
        expPerTick = SettingsServer.Get(Config.EXPERIENCE_DROP_KEY) // Config.EXPERIENCE_TICKS
        pillarTop = (pos[0], pos[1] + Config.DEATH_PILLAR_TOP_LAYER, pos[2])
        WorldServer.AddWorldEvent(TimedEvent(
            lambda: WorldServer.AwardExperienceAround(expPerTick, pillarTop, Config.EXPERIENCE_SPREAD, dim), topDelay,
            Config.EXPERIENCE_TICKS))
        # 原作客户端收到死亡状态后按实体方块坐标播圆环; 这里用服务端坐标下发, 与柱子严格对齐, 与竞技场重置共用事件
        center = MathLogic.VecAdd(blockPos, _BLOCK_CENTER)
        FxServer.Send(FxConfig.OBSIDILITH_REVIVE, center, dim, (center,))

    # ---------- 其他 ----------

    def _IsDead(self):
        return not self.IsAlive()

    def _PlaySpawnSound(self):
        pos = self.GetPos()
        if pos is None:
            return
        FxServer.PlaySoundInRange(pos, self.GetDimension(), Config.SPAWN_SOUND, Config.SPAWN_SOUND_VOLUME,
                                  Config.SPAWN_SOUND_PITCH)


class _ShieldDamageHandler(BossLogic.DamageHandler):
    """有活跃符文时拒绝除虚空, /kill 外的全部伤害 (ShieldDamageHandler.kt)."""

    def __init__(self, boss):
        self._boss = boss

    def ShouldDamage(self, info):
        boss = self._boss
        if not boss.isShielded or info.BypassesInvulnerability():
            return True
        boss.KnockBackAttacker(info, Config.SHIELD_KNOCKBACK)
        FxServer.PlaySoundInRange(boss.GetPos(), boss.GetDimension(), Config.SHIELD_SOUND)
        return False


def _Launch(entityId, y):
    """保留水平速度, 竖直速度设为 y (原作 sendVelocity)."""
    motion = compFactory.CreateActorMotion(entityId).GetMotion() or MathLogic.ZERO
    WorldServer.SendVelocity(entityId, (motion[0], y, motion[2]))


def PlacePillarLayers(base, dim, block, soundPos):
    """死亡柱与竞技场重置共用: 自 base 起 16 层, 第 y 层在 y * 5 tick 播放放置音, 把该层 21 格圆直接设为 block.

    柱子所在区块常加载到死亡柱的经验发完: 玩家中途离开该维度 (如被死亡爆炸炸死后重生) 也照常放完.

    :param tuple base: 第 0 层圆心方块坐标 (int)
    :param int dim: 维度
    :param dict block: 方块字典 (SetBlockNew 格式)
    :param tuple soundPos: 放置音位置
    """
    areaKey = "moon_pillar_%d" % next(_pillarAreaIds)
    # 脚本热重载后编号从 0 重来, 先删掉可能残留的同名区域, 否则添加失败
    _chunkSource.DeleteArea(areaKey)
    radius = int(Config.DEATH_PILLAR_RADIUS)
    _chunkSource.SetAddArea(areaKey, dim, (base[0] - radius, 0, base[2] - radius),
                            (base[0] + radius, 0, base[2] + radius))
    for y in xrange(Config.DEATH_PILLAR_TOP_LAYER + 1):
        layer = (base[0], base[1] + y, base[2])
        WorldServer.AddWorldEvent(TimedEvent(lambda layer=layer: _PlacePillarLayer(layer, dim, block, soundPos),
                                             y * Config.DEATH_PILLAR_LAYER_TICKS))
    WorldServer.AddWorldEvent(TimedEvent(lambda: _chunkSource.DeleteArea(areaKey), _PILLAR_KEEP_LOADED_TICKS))


def _PlacePillarLayer(center, dim, block, soundPos):
    FxServer.PlaySoundInRange(soundPos, dim, Config.DEATH_PILLAR_SOUND)
    for point in _PILLAR_CIRCLE:
        _blockInfo.SetBlockNew(MathLogic.VecAdd(center, point), block, 0, dim)


def _BuildPillars(grounds, dim):
    for x, y, z in grounds:
        for i in xrange(Config.PILLAR_HEIGHT):
            _blockInfo.SetBlockNew((x, y + i, z), _PILLAR_BLOCK, 0, dim)
        _blockInfo.SetBlockNew((x, y + Config.PILLAR_HEIGHT, z), _RUNE_BLOCK, 0, dim)
        FxServer.PlaySoundInRange((x, y, z), dim, Config.PILLAR_BUILD_SOUND)


@Listen(Events.ServerPlaceBlockEntityEvent)
def ServerPlaceBlockEntityEvent(args):
    # 符文的 onBlockAdded: 玩家放置, /setblock, SetBlockNew 都会触发 (实测)
    if args["blockName"] != Config.RUNE:
        return
    pos = (args["posX"], args["posY"], args["posZ"])
    dim = args["dimension"]
    WorldServer.AddWorldEvent(TimedEvent(lambda: _LinkRune(pos, dim), Config.RUNE_LINK_DELAY))


def _LinkRune(pos, dim):
    """符文方块刻: 登记到碰撞盒与范围相交的黑曜巨石柱 (ObsidilithRuneBlock.linkToEntities); 方块已不是符文时不触发."""
    if _blockInfo.GetBlockNew(pos, dim)["name"] != Config.RUNE:
        return
    ex, ey, ez = Config.RUNE_LINK_EXPAND
    box = (pos[0] - ex, pos[1] - ey, pos[2] - ez, pos[0] + 1 + ex, pos[1] + 1 + ey, pos[2] + 1 + ez)
    for boss in BossServer.GetBosses():
        if not isinstance(boss, ObsidilithBoss) or boss.GetDimension() != dim:
            continue
        bossBox = WorldServer.GetEntityBox(boss.entityId)
        if bossBox is not None and MathLogic.BoxIntersects(box, bossBox):
            boss.AddActivePillar(pos)


BossServer.RegisterBoss(ObsidilithBoss)
