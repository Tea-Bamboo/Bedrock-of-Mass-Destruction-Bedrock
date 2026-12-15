# -*- coding: utf-8 -*-
"""虚空之花常量 (原作 VoidBlossomEntity, VoidBlossomHitboxes, VoidBlossomSummonBlockEntity, VoidLilyBlockEntity)."""

IDENTIFIER = "moon:void_blossom"

# ---------- 实体 (P18) ----------

# Entities.kt:148-155; VoidBlossomEntity.kt:130: 无目标时 getArmor() 返回 20
FOLLOW_RANGE = 32.0
IDLE_ARMOR = 20
# VoidBlossomEntity.hpMilestones: 封顶回血与开花 (StagedDamageHandler) 共用
HP_MILESTONES = [0.0, 0.25, 0.5, 0.75, 1.0]

# 构造后 1 tick 播放出场音 (VoidBlossomEntity.kt:90-92); entity.playSound 音量 2.0, 范围按默认 16 * 2 = 32
SPAWN_SOUND = "moon.spike_wave_indicator"
SPAWN_SOUND_DELAY = 1
SPAWN_SOUND_VOLUME = 2.0
SPAWN_SOUND_PITCH = 0.7

# 攻击时看向目标 (MobEntity.lookAtEntity): 眼高 10 * 0.85; 每 tick 偏航最多转 10 度, 俯仰 40 度
EYE_HEIGHT = 8.5
MAX_LOOK_YAW_CHANGE = 10.0
MAX_LOOK_PITCH_CHANGE = 40.0

# 接触荆棘 (VoidBlossomSpikeTick.kt): 碰撞盒与搜索盒 (相对脚底: x, z 各 ±3, y -1.5..4.5) 相交,
# 且脚底到 Boss 脚底的距离平方 < 9 的生物, 受攻击力的荆棘伤害; 部位反伤 (VoidBlossomCompoundHitbox.kt) 同为攻击力
THORNS_BOX = (-3.0, -1.5, -3.0, 3.0, 4.5, 3.0)
THORNS_RANGE_SQ = 9.0
THORNS_CAUSE = "thorns"

# 每 tick 把脚底所在方块设为亮度 15 的光源 (LightBlockPlacer.kt)
LIGHT_BLOCK = "minecraft:light_block_15"

# 命中盒姿态 (HitboxId.kt), 默认 Idle
HITBOX_IDLE = 0
HITBOX_SPIKE = 1
HITBOX_PETAL = 2
HITBOX_SPIKE_WAVE_1 = 3
HITBOX_SPIKE_WAVE_2 = 4
HITBOX_SPIKE_WAVE_3 = 5
HITBOX_SPORE = 6
# 实体事件: 切到该姿态的组件组 (引擎命中盒 custom_hit_test, variant = 姿态号)
HITBOX_EVENT = "moon:hitbox_%d"
# 各姿态的部件 (VoidBlossomHitboxes.kt): (名称, 全尺寸 (x, y, z), 中心偏移, 父部件, 初始俯仰 (度, 正值低头)).
# 根部件 rootYaw 中心 = 脚底 + 偏移, 随 Boss 朝向转动 (局部 +z 为朝向); 子部件中心 = 父部件中心 + 父部件旋转 * 偏移
HITBOX_PARTS = {
    HITBOX_IDLE: [
        ("rootYaw", (1.0, 5.5, 1.5), (0.0, 2.75, 0.0), None, 0.0),
        ("neck", (1.0, 1.0, 3.5), (0.0, 3.75, 1.25), "rootYaw", -15.0),
        ("flower", (4.0, 4.0, 1.0), (0.0, 3.75, 3.5), "rootYaw", 10.0),
        ("flowerBottom", (1.0, 1.0, 0.5), (0.0, -2.5, -0.5), "flower", 0.0),
    ],
    HITBOX_SPIKE: [
        ("rootYaw", (1.0, 5.5, 1.5), (0.0, 2.75, 0.0), None, 0.0),
        ("neck", (1.0, 1.0, 1.0), (0.0, 2.25, 1.25), "rootYaw", 0.0),
        ("flower", (4.0, 4.0, 1.0), (0.0, 2.0, 2.0), "rootYaw", 20.0),
    ],
    HITBOX_PETAL: [
        ("rootYaw", (1.0, 9.0, 1.0), (0.0, 4.5, 0.0), None, 0.0),
        ("flower", (4.0, 1.0, 4.0), (0.0, 5.0, 0.0), "rootYaw", 0.0),
    ],
    HITBOX_SPIKE_WAVE_1: [
        ("rootYaw", (1.0, 6.5, 1.0), (0.0, 3.25, 0.0), None, 0.0),
        ("flower", (4.0, 1.0, 4.0), (0.0, 3.75, 0.0), "rootYaw", 0.0),
    ],
    HITBOX_SPIKE_WAVE_2: [
        ("rootYaw", (1.0, 4.0, 1.0), (0.0, 2.0, 0.0), None, 0.0),
        ("flower", (4.0, 1.0, 4.0), (0.0, 2.5, 0.0), "rootYaw", 0.0),
    ],
    HITBOX_SPIKE_WAVE_3: [
        ("rootYaw", (1.5, 3.75, 1.5), (0.0, 1.875, 0.0), None, 0.0),
    ],
    HITBOX_SPORE: [
        ("rootYaw", (1.0, 8.0, 1.0), (0.0, 4.0, 0.0), None, 0.0),
        ("flower", (2.0, 3.0, 3.0), (0.0, 5.5, -1.0), "rootYaw", 0.0),
    ],
}
# 各姿态的荆棘部位: 玩家近战打中时反伤 (花朵安全)
SPIKED_PARTS = {
    HITBOX_IDLE: ("neck", "rootYaw"),
    HITBOX_SPIKE: ("neck", "rootYaw"),
    HITBOX_PETAL: ("rootYaw",),
    HITBOX_SPIKE_WAVE_1: ("rootYaw",),
    HITBOX_SPIKE_WAVE_2: ("rootYaw",),
    HITBOX_SPIKE_WAVE_3: ("rootYaw",),
    HITBOX_SPORE: ("rootYaw",),
}

# 客户端动画 (AnimationHolder): 收到状态字节时写入状态和递增序号, 动画控制器在序号变化时按状态切换 (同一动画再来时重播)
ANIMATION_QUERY = "query.mod.moon_void_blossom_anim"
ANIMATION_SEQ_QUERY = "query.mod.moon_void_blossom_anim_seq"

# ---------- 选招, 地刺, 刺浪 (P19) ----------

# VoidBlossomMoveLogic.kt: 目标不是生物时返回 20; 目标离 Boss 超过 21 格时刺浪与孢子权重为 0;
# 血量比例低于 HP_MILESTONES[3] (0.75) 可出孢子, 低于 HP_MILESTONES[2] (0.5) 可出叶刃
NO_TARGET_COOLDOWN = 20
SHORT_DISTANCE = 21.0
SPORE_HP_INDEX = 3
BLADE_HP_INDEX = 2
# 各招的冷却 (perform 返回值); 目标不是玩家时 (开花除外) 什么都不做, 返回 80
NON_PLAYER_COOLDOWN = 80
SPIKE_COOLDOWN = 150
SPIKE_WAVE_COOLDOWN = 120
SPORE_COOLDOWN = 100
BLADE_COOLDOWN = 120
BLOSSOM_COOLDOWN = 120

# 地刺与刺浪的裂隙 (Spikes.kt): 伤害为攻击力; 苔藓地毯也算可替换
SPIKE_OPEN_EXTRA = "minecraft:moss_carpet"

# 地刺 (SpikeAction.kt): 出招时在 Boss 位置播钻地音; 第 20 tick 后切命中盒 Spike, 再过 100 tick 回 Idle;
# 第 30 / 60 / 90 tick 后在预判位置放 2 格圆的裂隙并播预警音, 再过 20 tick 伤害, 播刺出音, 下发尖刺
SPIKE_RADIUS = 2.0
SPIKE_ROUNDS = 3
SPIKE_INITIAL_DELAY = 30
SPIKE_ROUND_INTERVAL = 30
SPIKE_DELAY = 20
SPIKE_HITBOX_DELAY = 20
SPIKE_IDLE_DELAY = 100
SPIKE_INDICATOR = "void_blossom_spike_indicator"
BURROW_SOUND = "moon.void_blossom_burrow"
BURROW_SOUND_VOLUME = 1.5
SPIKE_INDICATOR_SOUND = "moon.void_spike_indicator"
SPIKE_SOUND = "moon.void_blossom_spike"
SPIKE_SOUND_VOLUME = 1.2
SPIKE_SOUND_RANGE = 32.0

# 刺浪 (SpikeWaveAction.kt): 半径 7 的圆, 14 / 21 的环 (各减去内圈), 圆心取触发时的 Boss 位置;
# 第 20 / 45 / 70 tick 后放裂隙并播预警音, 再过 30 tick 伤害, 播刺出音, 下发尖刺.
# 第 1 圈的声音在 Boss 位置, 第 2, 3 圈在 Boss 位置 + 北东南西单位向量 * 半径 (四点刺出音共用一个随机音高)
SPIKE_WAVE_RADII = (7.0, 14.0, 21.0)
SPIKE_WAVE_DELAYS = (20, 45, 70)
SPIKE_WAVE_DELAY = 30
SPIKE_WAVE_INDICATOR = "void_blossom_spike_wave_indicator"
SPIKE_WAVE_INDICATOR_SOUND = "moon.spike_wave_indicator"
SPIKE_WAVE_INDICATOR_VOLUME = 2.0
SPIKE_WAVE_INDICATOR_PITCH = 0.7
SPIKE_WAVE_SOUND_RANGE = 64.0
SPIKE_WAVE_SOUND_DIRECTIONS = ((0.0, 0.0, -1.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (-1.0, 0.0, 0.0))
# 命中盒: 第 20 tick 后 SpikeWave1, 之后每 26 tick 依次 SpikeWave2, SpikeWave3, Idle (后一个从前一个触发的下一 tick 起计)
SPIKE_WAVE_FIRST_HITBOX_DELAY = 20
SPIKE_WAVE_HITBOX_INTERVAL = 26

# 客户端尖刺 (VoidBlossomClientSpikeHandler.kt, VoidBlossomSpikeRenderer.kt): 每个地面方块一根, 中心在方块中心,
# 高 4 + [-0.5, 0.5), 轴向 normalize(randVec + Y * 高); 寿命 10 tick, 由两个交叉面片粒子组成 (见 build_particles.py);
# 第 5 tick 在 地面方块角 + randVec + Y * (2.5 + [-2, 2)) 放 1 个火花
SPIKE_PARTICLES = ("void_blossom_spike_a", "void_blossom_spike_b")
SPIKE_HEIGHT = 4.0
SPIKE_HEIGHT_VAR = 0.5
SPIKE_SPARKLE = "sparkles_void_blossom_spike"
SPIKE_SPARKLE_DELAY = 5
SPIKE_SPARKLE_HEIGHT = 2.5
SPIKE_SPARKLE_HEIGHT_VAR = 2.0
# 性能 (P46, 只影响客户端画面): 离本地玩家这么远之外的尖刺只画 SPIKE_PARTICLES[0] 一片, 不放火花;
# 一批尖刺与火花拆到连续几个渲染帧生成, 每帧最多这么多根
SPIKE_FULL_DETAIL_RADIUS = 24.0
SPIKES_PER_FRAME = 300

# ---------- 孢子, 叶刃 (P20) ----------

# 投射物 (Entities.kt): 由引擎 minecraft:projectile 飞行, 主人为 Boss; 伤害为主人攻击力 (BossBase.HurtByProjectile)
SPORE_BALL = "moon:spore_ball"
PETAL_BLADE = "moon:petal_blade"

# 孢子 (SporeAction.kt): 第 20 tick 后切命中盒 Spore, 再过 27 tick 回 Idle; 第 26 tick 后在 Boss 脚底播蓄力音 (不可取消);
# 第 45 tick 后从眼睛向目标眼睛投出孢子球 (ProjectileThrower: 速度 0.75, 竖直分量加水平距离 * 0.2, 散度 0)
SPORE_HITBOX_DELAY = 20
SPORE_IDLE_DELAY = 27
SPORE_PREPARE_DELAY = 26
SPORE_PREPARE_SOUND = "moon.spore_prepare"
SPORE_PREPARE_VOLUME = 1.5
SPORE_PREPARE_RANGE = 32.0
SPORE_THROW_DELAY = 45
SPORE_BALL_SPEED = 0.75
THROW_GRAVITY_COMPENSATION = 0.2

# 孢子球落地 (SporeBallProjectile.kt): 标记变种 1 (客户端停转, 放大, 变白); 落地音音高 randomPitch - 0.2;
# 30 tick 后播爆炸音并移除; 以球所在方块中心为圆心, 半径 7 的 149 个点放裂隙: 点上方 2 格向下找地面, 最多低 8 格;
# 30 tick 后升起 7 层孢子柱, 每层伤害为主人攻击力, 并加中毒 I 7 秒
SPORE_IMPACTED_VARIANT = 1
SPORE_LAND_SOUND = "moon.spore_ball_land"
SPORE_LAND_PITCH_OFFSET = -0.2
SPORE_IMPACT_SOUND = "moon.spore_impact"
SPORE_IMPACT_VOLUME = 1.5
SPORE_EXPLOSION_DELAY = 30
SPORE_RADIUS = 7.0
SPORE_SEARCH_HEIGHT = 2
SPORE_MAX_DROP = 8
SPORE_INDICATOR = "spore_indicator"
SPORE_COLUMN = "spore"
SPORE_POISON = "poison"
SPORE_POISON_SECONDS = 7
SPORE_POISON_AMPLIFIER = 0

# 客户端蓄力粒子 (ClientSporeEffectHandler.kt): 收到孢子状态后第 25..39 tick 每 tick 1 个,
# 位置 眼睛 + randVec() * 3 - 朝向 * 2, 速度 (0, 0.1, 0); 绿色 (ModColors.GREEN), 色差 0.4, 缩放 0.5
GREEN = (0.3, 0.8, 0.3)
SPORE_CHARGE_PARTICLE = "obsidilith_burst"
SPORE_CHARGE_DELAY = 25
SPORE_CHARGE_TICKS = 15
SPORE_CHARGE_SPREAD = 3.0
SPORE_CHARGE_BACK = 2.0
SPORE_CHARGE_VELOCITY = (0.0, 0.1, 0.0)
SPORE_CHARGE_VARS = {"color0": GREEN, "color1": GREEN, "color_var": 0.4, "scale_rand": 0, "scale_a": 0.5}
# 孢子球落地旋涡 (状态 5): 球位置 + circlePoints(0.8, 16, Y), 速度 = 点 * 0.1
SPORE_SWIRL = "disappearing_swirl_spore_ball"
SPORE_SWIRL_RADIUS = 0.8
SPORE_SWIRL_COUNT = 16
SPORE_SWIRL_SPEED = 0.1

# 叶刃 (BladeAction.kt): 第 10 tick 后切命中盒 Petal, 再过 90 tick 回 Idle; 第 28 / 52 / 75 tick 后各一轮:
# 在 Boss 脚底播出击音, 从眼睛上方 1 格向一条直线上的 11 个点各发射一枚花瓣刃 (速度 0.9, 无重力, 不补偿).
# 直线过目标包围盒中心, 垂直于 "中心 -> Boss 眼睛", 绕该方向随机倾斜 ±20 度, 两端距中心 7 格
BLADE_HITBOX_DELAY = 10
BLADE_IDLE_DELAY = 90
BLADE_ROUND_DELAYS = (28, 52, 75)
BLADE_SOUND = "moon.petal_blade"
BLADE_SOUND_VOLUME = 3.0
BLADE_SOUND_RANGE = 64.0
BLADE_SPAWN_OFFSET = (0.0, 1.0, 0.0)
PETAL_BLADE_SPEED = 0.9
BLADE_TILT = 20.0
BLADE_HALF_LENGTH = 7.0
BLADE_COUNT = 11

# ---------- 开花, 回复花, 禁壁 (P21) ----------

# 开花 (BlossomAction.kt): 出招时在 Boss 脚底播预警音; 第 20 tick 后切命中盒 SpikeWave3, 再过 80 tick 回 Idle.
# 8 个方向归一化后 x 15 加 Boss 位置, 向下取整为苔藓位置 (其上一格为回复花), 打乱后第 i 个在第 40 + 8i tick 后放置并播出击音;
# 出招时血量比例低于 HP_MILESTONES[下标] 时前若干朵用禁壁围住 (先匹配的优先)
BLOSSOM_DIRECTIONS = ((1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0),
                      (1.0, 0.0, 1.0), (1.0, 0.0, -1.0), (-1.0, 0.0, 1.0), (-1.0, 0.0, -1.0))
BLOSSOM_DISTANCE = 15.0
BLOSSOM_HITBOX_DELAY = 20
BLOSSOM_IDLE_DELAY = 80
BLOSSOM_PLACE_DELAY = 40
BLOSSOM_PLACE_INTERVAL = 8
BLOSSOM_PROTECTED = ((1, 6), (2, 3))
BLOSSOM_SOUND = "moon.spike_wave_indicator"
BLOSSOM_SOUND_VOLUME = 2.0
BLOSSOM_SOUND_PITCH = 0.7
BLOSSOM_SOUND_RANGE = 64.0
BLOSSOM_PLACE_SOUND = "moon.petal_blade"
BLOSSOM_PLACE_SOUND_RANGE = 64.0
MOSS_BLOCK = "minecraft:moss_block"

# 回复花方块 (VoidBlossomBlock.kt, 与 Boss 实体同名): 放置后第 1 tick 起每 64 tick, 对 Box(方块).expand(40, 20, 40) 内
# (与原作 8 x 10 的包围盒相交) 的每个虚空之花下发治疗粒子 (方块中心 -> Boss 脚底 + 5), 16 tick 后封顶回血 10
HEAL_BLOSSOM = "moon:void_blossom"
HEAL_INTERVAL = 64
HEAL_RANGE = (40.0, 20.0, 40.0)
JAVA_SIZE = (8.0, 10.0)
HEAL_ANIMATION_DELAY = 16
HEAL_STRENGTH = 10.0
HEAL_TARGET_OFFSET = (0.0, 5.0, 0.0)

# 灌木禁壁 (VineWallBlock.kt, PaneBlock): 四向连接状态 (状态名, 方向); 每朵受保护的花周围 3x3 去掉中心列, 苔藓层起 3 层高.
# 回复花被玩家破坏或失去支撑时 (onBroken), 周围 3x3x3 (中心列除外) 的禁壁在 (2 - dy) * 20 + range(0, 19) tick 后不掉落地破坏
VINE_WALL = "moon:vine_wall"
VINE_WALL_STATES = (("moon:north", (0, 0, -1)), ("moon:east", (1, 0, 0)),
                    ("moon:south", (0, 0, 1)), ("moon:west", (-1, 0, 0)))
VINE_WALL_HEIGHTS = (0, 1, 2)
VINE_DECAY_HEIGHTS = (-1, 0, 1)
VINE_DECAY_TOP = 2
VINE_DECAY_LAYER_TICKS = 20
VINE_DECAY_RANDOM = 19

# 客户端放置粒子 (handleVoidBlossomPlace): 13 个, 方块中心 + 水平随机方向 * 0.5, 向上初速 range(0.1, 0.3)
PINK = (0.9, 0.6, 0.8)
ULTRA_DARK_PURPLE = (0.3, 0.0, 0.2)
BLOSSOM_PLACE_PARTICLE = "petal_void_blossom"
BLOSSOM_PLACE_COUNT = 13
BLOSSOM_PLACE_SPEED = (0.1, 0.3)
BLOSSOM_PARTICLE_RADIUS = 0.5
# 玩家破坏 (onBreak, 只有破坏者的客户端): 12 个, 位置同上, 向上初速 range(0.1, 0.2)
BLOSSOM_BREAK_PARTICLE = "line_void_blossom"
BLOSSOM_BREAK_COUNT = 12
BLOSSOM_BREAK_SPEED = (0.1, 0.2)
# 治疗 (handleVoidBlossomHeal): source -> dest 的 32 个点各加半径 0.5, 16 点一圈的圆 (法向为连线方向), 每 tick 2 个共 16 tick;
# 第 32 tick 后每 tick 1 个蓄力粒子共 32 个, 位置 source + (0, 0.25, 0) + randVec * 0.2
HEAL_PARTICLE = "obsidilith_burst"
HEAL_PARTICLE_VARS = {"life_min": 10, "life_max": 10, "color0": PINK, "color1": ULTRA_DARK_PURPLE, "color_var": 0.15,
                      "scale_rand": 0, "scale_a": 0.4, "scale_b": -0.3}
HEAL_SPIRAL_POINTS = 32
HEAL_SPIRAL_CIRCLE = 16
HEAL_SPIRAL_RADIUS = 0.5
HEAL_CHARGE_DELAY = 32
HEAL_CHARGE_TICKS = 32
HEAL_CHARGE_OFFSET = (0.0, 0.25, 0.0)
HEAL_CHARGE_SPREAD = 0.2

# ---------- 死亡与洞窟重置 (P22) ----------

# 死亡 (VoidBlossomEntity.onDeath, LightBlockRemover.kt): 当刻按实体战利品表掉落, 播死亡音 (getDeathSound = 受击音,
# 实体音量 1.5, 范围按默认 24); 之后自管 70 tick: 每 tick 把脚底方块设为光源, 等级 round((1 - ratioLerp(t, 0.5, 70) * 0.7) * 15)
# (前 35 tick 为 15, 第 70 tick 为 4); 第 49 tick 在脚底播倒下音; 第 70 tick 光源改空气, 下发原版死亡烟雾 (状态 60) 并移除实体
DEATH_TICKS = 70
DEATH_LIGHT_RATIO = 0.5
DEATH_LIGHT_DIM = 0.7
LIGHT_BLOCK_PREFIX = "minecraft:light_block_"
DEATH_SOUND = "moon.void_blossom_hurt"
DEATH_SOUND_VOLUME = 1.5
FALL_SOUND = "moon.void_blossom_fall"
FALL_SOUND_TICK = 49
FALL_SOUND_VOLUME = 1.5
FALL_SOUND_RANGE = 32.0
# 死亡状态同步给客户端 (动画控制器切 death, 渲染控制器去受击红色并渐暗)
DEATH_MARK_VARIANT = 1
# 倒下方向 (VoidBlossomDropExpDeathTick.kt, ClientDeathEffectHandler.kt): 朝向的水平分量 rotateY(180f), 180 被当作弧度
# (原作缺陷, 约转 233.25 度); 偏移点 = 死亡时脚底 + (0, 2, 0) + randVec * 散布 + 倒下方向 * (RandDouble(6) + 6)
FALL_ROTATION_RADIANS = 180.0
FALL_DISTANCE = 6.0
DEATH_ORIGIN_OFFSET = (0.0, 2.0, 0.0)
# 经验: deathTime == 1 时排入 preTickEvents, 延迟 70 - 20 - 1, 共 20 次 (deathTime 50..69), 每次 int(总量 / 20), 散布 2
DEATH_EXPERIENCE_KEY = "voidBlossom.experienceDrop"
DEATH_EXPERIENCE_TICKS = 20
DEATH_EXPERIENCE_SPREAD = 2.0
# 客户端死亡烟雾: 收到状态 3 后第 31..70 tick 每 tick 1 个 fluff, 散布 5, 速度 (randVec + Y) * 0.05;
# 深灰 (ModColors.DARK_GREY), 色差 0.1, 寿命 range(20, 30), 缩放 0.3, 不满亮
DARK_GREY = (0.3, 0.3, 0.3)
DEATH_FLUFF = "fluff"
DEATH_FLUFF_DELAY = 30
DEATH_FLUFF_SPREAD = 5.0
DEATH_FLUFF_SPEED = 0.05
DEATH_FLUFF_VARS = {"life_min": 20, "life_max": 29, "color0": DARK_GREY, "color1": DARK_GREY, "color_var": 0.1,
                    "scale_rand": 0, "scale_a": 0.3}
# 移除时的原版死亡烟雾 (LivingEntity.addDeathParticles): Java 包围盒 8 x 10, 水平 ±8, 高 0..10; 用基岩原版的同款发射器
# 原版 death_explosion_emitter 的副本 (RP/particles/moon/vanilla/): 原版用结构体变量 variable.aabb, 脚本设不了
DEATH_PARTICLES = "death_explosion"
DEATH_PARTICLES_AABB = {"aabb_x": 8.0, "aabb_y": 10.0, "aabb_z": 8.0}

# 洞窟重置 (VoidBlossomStructureRepair.kt): 刷怪笼位置 = 结构包围盒中心 (x + 3, 维度最低 y + 5, z + 3);
# 该点 100 格内 (距离平方 < 100²) 没有虚空之花时可重置; 重置时下发复活特效, 60 tick 后放回刷怪笼
REPAIR_SPAWNER_OFFSET = (3, 5, 3)
REPAIR_BOSS_RANGE_SQ = 100.0 * 100.0
REPAIR_DELAY = 60
# 客户端复活特效 (handleVoidBlossomRevivePacket), 以刷怪笼方块角为圆心: 50 tick 内每 tick 1 个紫色火花,
# 高度 range(1, 10), 绕中心水平旋转 (半径 range(1, 2), 每 tick range(3, 4) 度); 寿命 20, 缩放 0.5 * (1 - t * 0.25), 全亮;
# 另在 buildBlockCircle(2.3) 的每格 (高 + 0.1) 放一个寿命 60 的地刺预警
REVIVE_SPARKLE = "sparkles_void_blossom_revive"
REVIVE_SPARKLE_TICKS = 50
REVIVE_SPARKLE_HEIGHT = (1.0, 10.0)
REVIVE_SPARKLE_RADIUS = (1.0, 2.0)
REVIVE_SPARKLE_SPEED = (3.0, 4.0)
REVIVE_INDICATOR = "void_blossom_spike_indicator"
REVIVE_INDICATOR_RADIUS = 2.3
REVIVE_INDICATOR_OFFSET = (0.0, 0.1, 0.0)
REVIVE_INDICATOR_VARS = {"life_min": 60, "life_max": 60}

# ---------- 刷怪笼与虚空百合 (P17) ----------

SPAWNER = "moon:void_blossom_block"
# VoidBlossomSummonBlockEntity.kt:19-29: age % 20 == 0 时 (age 从 0 起) 检查 Box(pos).expand(40) 内的非旁观玩家,
# 有则在 pos + (0.5, 0, 0.5) 生成 Boss (yaw 0) 并移除自身
SPAWNER_CHECK_INTERVAL = 20
SPAWNER_RANGE = 40
SPAWNER_BOSS_OFFSET = (0.5, 0.0, 0.5)

LILY = "moon:void_lily"
# VoidLilyBlockEntity.kt:45-68: 每 tick range(0, 30) == 0 时动作; 定位半径 50 (区域环数)
LILY_CHANCE = 30
LILY_LOCATE_RADIUS = 50
# 方块实体数据里缓存的方向 [x, y, z] (原作 NBT dirX / dirY / dirZ)
LILY_DIRECTION_KEY = "moon_dir"
# 客户端花粉 (:75-93): 起点 pos + (0.5, 0.7, 0.5) + randVec * 0.5; 每 tick 1 个, 共 range(7, 10) 个,
# 位置再加 randVec * 0.05; 侧摆频率 range(8.0, 11.0) * randSign (弧度), 漂移长度 range(1.2, 1.6)
POLLEN_PARTICLE = "pollen_void_lily"
POLLEN_OFFSET = (0.5, 0.7, 0.5)
POLLEN_SPREAD = 0.5
POLLEN_JITTER = 0.05
POLLEN_AMOUNT = (7, 10)
POLLEN_SIN_CURVE = (8.0, 11.0)
POLLEN_CURVE_LENGTH = (1.2, 1.6)
