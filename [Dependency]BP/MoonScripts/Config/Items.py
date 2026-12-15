# -*- coding: utf-8 -*-
"""道具常量: 遁地尖矛 (EarthdiveSpear, WallTeleport), 充能末影珍珠 (ChargedEnderPearlItem, ChargedEnderPearlEntity)."""

# ---------- 遁地尖矛 ----------

EARTHDIVE_SPEAR = "moon:earthdive_spear"
# isCharged: 72000 - remainingUseTicks >= 10
SPEAR_CHARGE_TICKS = 10
# WallTeleport: 眼前 3 格内找墙, 墙起点 + floor(方向 * 20) 内找落点
SPEAR_START_RANGE = 3.0
SPEAR_END_RANGE = 20.0
# 先从眼睛, 再从眼睛下方 1 格尝试
SPEAR_LOWER_OFFSET = (0.0, -1.0, 0.0)
# 落点为方块底部中心 (teleportTo)
SPEAR_LANDING_OFFSET = (0.5, 0.0, 0.5)
SPEAR_THROW_SOUND = "moon.earthdive_spear_throw"
# 耐久损耗: 传送 1, 近战命中 1 (postHit); 挖掘 (postMine) 由引擎扣
SPEAR_TELEPORT_DAMAGE = 1
SPEAR_HIT_DAMAGE = 1
# use(): damage >= maxDamage - 1 时不能使用, 即剩余耐久 <= 1
SPEAR_MIN_USE_DURABILITY = 1
# 蓄力指示粒子 (spawnTeleportParticles): 位置 眼睛 + 视线 * 0.15 + randVec, 速度 (眼睛 + 视线 * 4 - 位置) * 0.07
SPEAR_INDICATOR = "earthdive_indicator"
SPEAR_INDICATOR_FORWARD = 0.15
SPEAR_INDICATOR_TARGET = 4.0
SPEAR_INDICATOR_SPEED = 0.07
# 第三人称举矛 (UseAction.SPEAR, throwing 模型): 挂进原版玩家 root 控制器的 third_person 状态
SPEAR_BRANDISH_KEY = "moon_earthdive_spear_brandish"
SPEAR_BRANDISH_ANIMATION = "animation.moon.earthdive_spear.brandish"
SPEAR_BRANDISH_CONDITION = ("query.is_item_name_any('slot.weapon.mainhand', 0, 'moon:earthdive_spear')"
                            " && query.main_hand_item_use_duration > 0.0")
# 物品损坏 (原版 ItemStack.damage 损坏时的声音)
ITEM_BREAK_SOUND = "random.break"

# ---------- 充能末影珍珠 ----------

CHARGED_ENDER_PEARL = "moon:charged_ender_pearl"
PEARL_COOLDOWN_TICKS = 180
# setVelocity(user, pitch, yaw, 0, 1.5, 1.0); 出生点 眼睛 - 0.1 (ThrownItemEntity(type, owner, world))
PEARL_SPEED = 1.5
PEARL_DIVERGENCE = 1.0
PEARL_SPAWN_OFFSET = (0.0, -0.1, 0.0)
# 抛出音: 原版 ENTITY_ENDER_PEARL_THROW 对应基岩扔投掷物的 random.bow (同灵魂之星的推断), 音量 0.5, 音高 0.4 / (r * 0.4 + 0.8)
PEARL_THROW_SOUND = "random.bow"
PEARL_THROW_VOLUME = 0.5
PEARL_IMPACT_SOUND = "moon.charged_ender_pearl"
PEARL_IMPACT_PITCH_SCALE = 0.8
# 命中实体: damageSources.thrown(珍珠, 主人) 0 伤害
PEARL_HIT_CAUSE = "projectile"
# applyStatusEffects: 抗性提升 II 6 秒, 缓降 I 1 秒 (效果名, 秒, 等级)
PEARL_EFFECTS = (("resistance", 6, 1), ("slow_falling", 1, 0))
# 击退: radius 3, impactHeight 3, 强度 0.4
PEARL_RADIUS = 3.0
PEARL_IMPACT_HEIGHT = 3.0
PEARL_KNOCKBACK = 0.4
# 落点粒子 (handlePearlImpact): 11 个旋转雾气 (第 i 个高 i / 15), 4 层光柱 (每层 30 - 3y 个点, 高 y + [0, 1))
PEARL_FLUFF = "fluff_charged_ender_pearl"
PEARL_FLUFF_COUNT = 11
PEARL_FLUFF_HEIGHT_STEP = 1.0 / 15.0
PEARL_FLUFF_RADIUS = (2.0, 3.0)
PEARL_FLUFF_SPEED = (3.0, 4.0)
PEARL_ROD = "rod_charged_ender_pearl"
PEARL_ROD_LAYERS = 4
PEARL_ROD_POINTS = 30
PEARL_ROD_POINTS_PER_LAYER = 3
PEARL_ROD_VELOCITY = (0.0, 0.1, 0.0)

# ---------- 硫磺花蜜 (BrimstoneNectarItem, BrimstoneNectarItemEffects) ----------

BRIMSTONE_NECTAR = "moon:brimstone_nectar"
BRIMSTONE_REPAIR_DELAY = 30
BRIMSTONE_COOLDOWN_TICKS = 80
BRIMSTONE_SOUND = "moon.brimstone"
# 使用粒子: 3 圈水平光杆 (半径 1..3, 点数 半径 * 6, 高 0.1, 水平抖动 [-0.5, 0.5), 朝向 -directionToYaw + 90 度)
BRIMSTONE_ROD = "ground_rod_brimstone"
BRIMSTONE_ROD_RADII = (1, 2, 3)
BRIMSTONE_ROD_POINTS_PER_RADIUS = 6
BRIMSTONE_ROD_HEIGHT = 0.1
BRIMSTONE_ROD_JITTER = 0.5
BRIMSTONE_ROD_YAW_OFFSET = 90.0
# 两组各 31 个旋转粒子 (高 range(0, 1.5)): (半径范围, 每 tick 转速范围 (度), 粒子变量)
BRIMSTONE_ORBIT = "earthdive_indicator_brimstone"
BRIMSTONE_ORBIT_COUNT = 31
BRIMSTONE_ORBIT_HEIGHT = (0.0, 1.5)
BRIMSTONE_ORBITS = (
    ((1.5, 2.5), (0.0, 2.0), {}),
    ((2.0, 3.0), (-1.0, 0.0), {"color0": (1.0, 1.0, 1.0), "color1": (0.5, 0.5, 0.5), "life_min": 40, "life_max": 49}),
)
