# -*- coding: utf-8 -*-
"""黑曜巨石柱常量 (原作 ObsidilithEntity, ObsidilithUtils, ObsidilithBoneLight)."""

IDENTIFIER = "moon:obsidilith"

# Entities.kt:131-138
FOLLOW_RANGE = 32.0
# ObsidilithEntity.kt:169: 无目标时 getArmor() 返回 24
IDLE_ARMOR = 24
# ObsidilithEntity.kt:65
IMMUNE_EFFECTS = ("wither", "poison")
# ObsidilithUtils.hpPillarShieldMilestones: 封顶回血与阶段 (石柱防御) 共用
HP_MILESTONES = [0.0, 0.25, 0.5, 0.75, 1.0]

# 构造后 1 tick 播放出场音 (ObsidilithEntity.kt:76-78); 范围按 playSound 默认 16 * 1.5 = 24
SPAWN_SOUND = "moon.wave_indicator"
SPAWN_SOUND_DELAY = 1
SPAWN_SOUND_VOLUME = 1.5
SPAWN_SOUND_PITCH = 0.7

# ---------- 黑曜石祭坛 (ObsidilithSummonBlock.kt) ----------

ALTAR = "moon:obsidilith_end_frame"
ALTAR_EYE_STATE = "moon:eye"
ENDER_EYE = "minecraft:ender_eye"
# 放眼后多少 tick 祭坛变空气并生成 Boss (:112-127)
SUMMON_DELAY = 100
# 原版 worldEvent 1503: 方块中心播放放眼音 (音量 1, 音高 1), 顶面 16 个烟雾
EYE_FILL_EVENT = "obsidilith_eye_fill"
EYE_FILL_SOUND = "block.end_portal_frame.fill"
EYE_FILL_SMOKE = "minecraft:basic_smoke_particle"
EYE_FILL_SMOKE_COUNT = 16
# 使用者客户端的符文粒子 (:77-79, 93-109): 每 tick 1 个, 持续 80 tick, 中心 blockPos.up() 方块中心, 每轴偏移 randVec() * 2
SUMMON_RUNE_TICKS = 80
SUMMON_RUNE_SPREAD = 2.0
SUMMON_RUNE_VELOCITY = (0.0, -0.03, 0.0)
SUMMON_RUNE_LIFE = 30
SUMMON_RUNE_SCALE_SIN = 0.05

# ---------- 选招 (ObsidilithMoveLogic.kt) ----------

# 目标与 Boss 脚底距离平方小于此值 (6 格) 时用近距权重
MOVE_CLOSE_DISTANCE_SQ = 36
# 各招 perform 返回的冷却 (tick)
BURST_COOLDOWN = 80
WAVE_COOLDOWN = 80
SPIKE_COOLDOWN = 100
ANVIL_COOLDOWN = 80
PILLAR_DEFENSE_COOLDOWN = 100

# 每招开头的蓄力音: 音量 3.0, 范围 64, 音高各招不同
PREPARE_SOUND = "moon.obsidilith_prepare_attack"
PREPARE_SOUND_VOLUME = 3.0
ATTACK_SOUND_RANGE = 64.0

# ---------- 迸发 (BurstAction.kt) ----------

BURST_RADIUS = 7.0
BURST_DELAY = 30
BURST_PREPARE_PITCH = 0.7
BURST_SOUND = "moon.obsidilith_burst"
BURST_SOUND_VOLUME = 1.2
BURST_INDICATOR = "obsidilith_burst_indicator"
BURST_COLUMN = "obsidilith_burst"
# 命中时把竖直速度设为此值 (格/tick)
BURST_LAUNCH_Y = 1.3

# ---------- 火浪 (WaveAction.kt) ----------

WAVE_RADIUS = 4.0
WAVE_RINGS = 5
# 出招后多少 tick 取目标方向, 之后每圈间隔
WAVE_START_DELAY = 20
WAVE_RING_INTERVAL = 8
WAVE_DELAY = 20
WAVE_PREPARE_PITCH = 0.8
WAVE_INDICATOR_SOUND = "moon.wave_indicator"
WAVE_INDICATOR_VOLUME = 0.7
WAVE_SOUND = "moon.obsidilith_wave"
WAVE_SOUND_VOLUME = 1.2
WAVE_SOUND_RANGE = 32.0
WAVE_INDICATOR = "obsidilith_wave_indicator"
WAVE_COLUMN = "obsidilith_wave"
WAVE_LAUNCH_Y = 0.8
WAVE_FIRE_SECONDS = 5

# ---------- 地刺 (SpikeAction.kt) ----------

# 目标不是玩家时的冷却
SPIKE_NON_PLAYER_COOLDOWN = 80
SPIKE_RADIUS = 2.0
SPIKE_ROUNDS = 3
SPIKE_INITIAL_DELAY = 30
SPIKE_ROUND_INTERVAL = 30
SPIKE_DELAY = 20
SPIKE_PREPARE_PITCH = 1.2
SPIKE_INDICATOR_SOUND = "moon.spike_indicator"
SPIKE_SOUND = "moon.spike"
SPIKE_SOUND_VOLUME = 1.2
SPIKE_SOUND_RANGE = 32.0
SPIKE_INDICATOR = "obsidilith_spike_indicator"
SPIKE_COLUMN = "obsidilith_spike"
# 缓慢 III 120 tick
SPIKE_SLOWNESS = "slowness"
SPIKE_SLOWNESS_SECONDS = 6
SPIKE_SLOWNESS_AMPLIFIER = 2

# ---------- 铁砧 (AnvilAction.kt) ----------

ANVIL_EXPLOSION_KEY = "obsidilith.anvilAttackExplosionStrength"
ANVIL_RADIUS = 2.0
ANVIL_TELEPORT_DELAY = 20
ANVIL_HEIGHT = 24.0
ANVIL_RETURN_DELAY = 20
ANVIL_PREPARE_PITCH = 1.0
ANVIL_TELEPORT_SOUND = "moon.obsidilith_teleport"
ANVIL_TELEPORT_VOLUME = 3.0
ANVIL_RETURN_VOLUME = 1.0
# 地面预警: 从目标位置 + 偏移上方 3 格向下找地面, 放在地面上一格
ANVIL_INDICATOR = "obsidilith_anvil_indicator"
ANVIL_INDICATOR_SEARCH_UP = 3
ANVIL_INDICATOR_OFFSET = (0.5, 1.1, 0.5)
# 服务端查不到 onGround: 开始下落后 y 连续这么多游戏刻不再下降视为落地; 瞬移后这么多刻仍未下落也视为落地
ANVIL_LAND_STILL_TICKS = 2
ANVIL_FALL_START_TICKS = 5

# ---------- 石柱防御 (PillarAction.kt) ----------

PILLAR_COUNT = 4
PILLAR_XZ_DISTANCE = 13.0
# 从柱位方块上方这么多格向下找地面
PILLAR_SEARCH_UP = 14
PILLAR_DELAY = 40
PILLAR_PREPARE_PITCH = 1.4
# 地面方块和上一格换成黑曜石, 再上一格放符文
PILLAR_BLOCK = "minecraft:obsidian"
PILLAR_HEIGHT = 2
# 原作 BLOCK_BASALT_PLACE (音量 1, 范围 16); 基岩玄武岩的放置音同为 dig.basalt
PILLAR_BUILD_SOUND = "dig.basalt"
# 眼睛到柱位地面方块中心的连线上取 13 点 (int(PILLAR_XZ_DISTANCE))
PILLAR_LINE_INDICATOR = "pillar_spawn_indicator_2"
PILLAR_LINE_POINTS = 13
# 柱位地面上方 5 格的整数角点, 20 个, 高斯偏移
PILLAR_INDICATOR = "pillar_spawn_indicator"
PILLAR_INDICATOR_HEIGHT = 5
PILLAR_INDICATOR_SPREAD = (0.3, 3.0, 0.3)
PILLAR_INDICATOR_COUNT = 20

# ---------- 符文与护盾 (ObsidilithRuneBlock.kt, ObsidilithEntity.kt, ShieldDamageHandler.kt) ----------

RUNE = "moon:obsidilith_rune"
# 原作符文放置后 10 tick 的方块刻 (在实体更新前) 登记到范围内的 Boss. 世界调度器在 Boss 之后更新,
# 且新加的事件下一刻才计时, 延迟取 8 使 Boss 与原作同一刻开始有护盾
RUNE_LINK_DELAY = 8
# 登记范围: 符文方块盒各轴向外扩展 (x, y, z), 与 Boss 碰撞盒相交即登记
RUNE_LINK_EXPAND = (15, 40, 15)
# 符文方块与 Boss 所在方块的距离平方 >= 此值时失效
RUNE_MAX_DISTANCE_SQ = 64 * 64
# 实体 ExtraData 子键: 活跃符文, 展平的 [x1, y1, z1, ...]
DATA_ACTIVE_PILLARS = "activePillars"
# 每 40 tick 从随机一个符文中心到眼睛取 15 点, 第 i 点延迟 i tick 生成
RUNE_PARTICLE = "pillar_rune"
RUNE_PARTICLE_INTERVAL = 40
RUNE_PARTICLE_POINTS = 15
SHIELD_KNOCKBACK = 0.5
SHIELD_SOUND = "moon.energy_shield"

# ---------- 死亡 (ObsidilithEntity.onDeath, ObsidilithUtils.onDeath) ----------

SPAWN_PILLAR_ON_DEATH_KEY = "obsidilith.spawnPillarOnDeath"
EXPERIENCE_DROP_KEY = "obsidilith.experienceDrop"
DEATH_EXPLOSION_POWER = 2.0
# 自基准方块起 0..15 共 16 层, 第 y 层在 y * 5 tick; 每层为 buildBlockCircle(sqrt(5)) 的 21 格
DEATH_PILLAR_TOP_LAYER = 15
DEATH_PILLAR_LAYER_TICKS = 5
DEATH_PILLAR_RADIUS = 5 ** 0.5
DEATH_PILLAR_BLOCK = "minecraft:obsidian"
# 原作 BLOCK_STONE_PLACE (音量 1, 随机音高, 范围 16); 基岩石头的放置音同为 dig.stone
DEATH_PILLAR_SOUND = "dig.stone"
# 脚底方块 + 16 处的潜影盒, 与最后一层同 tick 放下; 战利品在第一次打开时生成
LOOT_BOX = "minecraft:undyed_shulker_box"
LOOT_TABLE = "loot_tables/moon/chests/obsidilith.json"
# 与最后一层同 tick 起连续 20 tick, 每 tick floor(总量 / 20), 位置 = 实体位置 + (0, 15, 0) + 水平 randVec * 2
EXPERIENCE_TICKS = 20
EXPERIENCE_SPREAD = 2.0
# 死亡 / 竞技场重置的客户端圆环 (spawnPillarParticles): 第 i 层与柱子同步, 高 +i, 半径 3, 30 点
DEATH_PILLAR_PARTICLE = "downsparkle_pillar"
DEATH_PILLAR_PARTICLE_RADIUS = 3.0
DEATH_PILLAR_PARTICLE_POINTS = 30

# ---------- 竞技场重置 (ObsidilithStructureRepair.kt) ----------

# 顶部中心方块角这么远内 (欧氏距离平方) 有黑曜巨石柱时不重置
REPAIR_BOSS_RANGE_SQ = 100 * 100

# ---------- 客户端蓄力粒子 (ObsidilithEffectHandler.kt) ----------

# 眼高 0.85 * 4.4
EYE_HEIGHT = 3.74
CHARGE_PARTICLES = 51
CHARGE_RADIUS = 3.0
CHARGE_SPEED = 0.1
CHARGE_COLOR_VAR = 0.2
ORANGE = (1.0, 0.65, 0.1)
RED = (0.8, 0.2, 0.4)
COMET_BLUE = (0.0, 1.0, 1.0)
ENDER_PURPLE = (158 / 255.0, 66 / 255.0, 245 / 255.0)
# 铁砧蓄力: 粒子在眼高的水平圆上, 上升速度 0.4 * 0.1
ANVIL_CHARGE_RISE = 0.04
# 铁砧尾迹 (teleportFactory): 每 tick 1 个, 持续 80 tick, 位置 Boss 脚底 + randVec() * 3, 速度 = Boss 速度 * 0.7
ANVIL_TRAIL = "downsparkle_teleport"
ANVIL_TRAIL_TICKS = 80
ANVIL_TRAIL_SPREAD = 3.0
ANVIL_TRAIL_VELOCITY_SCALE = 0.7

# 客户端 currentAttack: 收到攻击状态字节时设置, 40 tick 后归 0; 渲染控制器读这个 Molang 节点给 middle_runes 着色
CURRENT_ATTACK_QUERY = "query.mod.moon_obsidilith_attack"
CURRENT_ATTACK_RESET_TICKS = 40
