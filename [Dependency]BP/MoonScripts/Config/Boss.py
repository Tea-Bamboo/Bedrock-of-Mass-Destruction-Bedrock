# -*- coding: utf-8 -*-
"""Boss 共用框架常量 (原作 BaseEntity, CooldownAction, DamageMemory, TargetSwitcher 与伤害类型标签)."""

# 首招冷却, 也是丢目标后再次开战的最短等待 (tick), 四个 Boss 相同
INITIAL_COOLDOWN = 80

# DamageMemory: 原始伤害严格大于此值才记录
DAMAGE_MEMORY_MIN_AMOUNT = 4

# TargetSwitcher: 只统计最近 600 tick 的伤害; 选中新目标后以 1 / SWITCH_TARGET_CHANCE 概率切换
TARGET_MEMORY_TICKS = 20 * 30
SWITCH_TARGET_CHANCE = 2

# 换目标的视线检测距离 (原版 LivingEntity.canSee 超过 128 格视为看不见)
CAN_SEE_RANGE = 128.0

# 实体 ExtraData: 框架数据所在的键, 以及其中框架保留的子键
EXTRA_DATA_KEY = "moon_boss"
DATA_ARMOR = "armor"
DATA_ATTACK = "attack"
# 自管死亡的 Boss 已死亡的 tick 数 (原作 NBT DeathTime); 有此键即处于死亡状态
DATA_DEATH_TIME = "deathTime"

# 瞬间伤害类药水效果的伤害 cause (Java 为 magic / indirect_magic)
INSTANT_EFFECT_CAUSE = "magic"
INSTANT_DAMAGE_EFFECT = "instant_damage"
# 伤害被拒绝的弹射物速度倍率 (PersistentProjectileEntity.onEntityHit)
REJECTED_PROJECTILE_BOUNCE = -0.1

# 飞行 Boss (FlightServer): CanMoveThrough 的射线从前方 1 格起; 速度分量小于此值时不判定是否被方块挡住
RAY_START_DISTANCE = 1.0
BLOCKED_EPSILON = 1e-4
# 引擎每个引擎刻把生物的俯仰朝 0 转的度数 (实测, 脚本 SetRot 之后, 同步给客户端之前)
ENGINE_PITCH_RESET = 10.0
# Entity.isCollidable 为 true 的实体 (船, 矿车, 潜影贝, 黑曜巨石柱): 默认 collidesWith 只与它们碰撞
COLLIDABLE_ENTITIES = frozenset((
    "minecraft:boat",
    "minecraft:chest_boat",
    "minecraft:minecart",
    "minecraft:chest_minecart",
    "minecraft:hopper_minecart",
    "minecraft:tnt_minecart",
    "minecraft:command_block_minecart",
    "minecraft:shulker",
    "moon:obsidilith",
))

# 以下为基岩 ActorDamageCause 字符串, 对应 Java 伤害类型标签

# bypasses_armor: on_fire, in_wall, cramming, drown, fly_into_wall, generic, wither, dragon_breath, starve, fall,
# freeze, stalagmite, magic, indirect_magic, out_of_world, generic_kill, sonic_boom, outside_border
BYPASSES_ARMOR_CAUSES = frozenset((
    "fire_tick",
    "suffocation",
    "drowning",
    "fly_into_wall",
    "none",
    "wither",
    "starve",
    "fall",
    "freezing",
    "stalagmite",
    "magic",
    "void",
    "self_destruct",
    "sonic_boom",
    "override",
))

# bypasses_invulnerability: out_of_world, generic_kill
BYPASSES_INVULNERABILITY_CAUSES = frozenset(("void", "self_destruct"))

# is_projectile; Boss 投射物的命中伤害 (damageSources.thrown) 也用它
THROWN_CAUSE = "projectile"
PROJECTILE_CAUSES = frozenset((THROWN_CAUSE,))

# is_explosion
EXPLOSION_CAUSES = frozenset(("block_explosion", "entity_explosion", "fireworks"))

# is_fire: in_fire, on_fire, lava, hot_floor, campfire
FIRE_CAUSES = frozenset(("fire", "fire_tick", "lava", "magma", "campfire", "soul_campfire"))
