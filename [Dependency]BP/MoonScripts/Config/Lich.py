# -*- coding: utf-8 -*-
"""暗夜巫妖与巫妖塔的常量."""

# ---------- 巫妖塔刷怪笼 (lich_tower/bottom.nbt) ----------

# 刷怪笼在下段结构件里的坐标 (地下室冰柱, 祭坛层冰柱)
TOWER_SPAWNERS = ((16, 3, 14), (16, 24, 14))
TOWER_SKELETON = "minecraft:skeleton"
# SpawnRange 4: 生成点水平在刷怪笼中心 ±4 以内, 脚底在刷怪笼 -1..+1 层 (Java); 识别时水平多留 0.5 格
TOWER_SPAWN_RANGE = 4.5
TOWER_SPAWN_MIN_DY = -1
TOWER_SPAWN_MAX_DY = 1
# SpawnData.entity 的 ArmorItems / HandItems: (ItemPosType 名, 槽位, 物品, ((EnchantType 名, 等级), ...))
TOWER_SKELETON_GEAR = (
    ("ARMOR", 0, "minecraft:chainmail_helmet", (("ArmorAll", 1),)),
    ("ARMOR", 1, "minecraft:chainmail_chestplate", (("ArmorAll", 1),)),
    ("ARMOR", 2, "minecraft:chainmail_leggings", (("ArmorAll", 1),)),
    ("ARMOR", 3, "minecraft:chainmail_boots", (("ArmorAll", 1), ("ArmorFall", 2))),
    ("CARRIED", 0, "minecraft:stone_sword", (("WeaponDamage", 1),)),
)
# Java MobEntity 装备掉率默认 0.085, 抢夺每级 +0.01 (looting 的 equipment_drops 效果)
GEAR_DROP_CHANCE = 0.085
GEAR_DROP_CHANCE_PER_LOOTING = 0.01

# ---------- 塔内冰块 (IceBlockMixin) ----------

# IceBlock 及其子类 FrostedIceBlock
TOWER_ICE = frozenset(["minecraft:ice", "minecraft:frosted_ice"])

# ---------- 灵魂之星 (SoulStarItem, SoulStarEntity, LichKillCounter) ----------

# 物品与指路实体同名
SOUL_STAR = "moon:soul_star"
SOUL_STAR_ITEM = {"newItemName": SOUL_STAR, "newAuxValue": 0, "count": 1}
# 玩家 ExtraData: 击杀的计数生物总数 (原作读原版终身击杀统计)
KILL_COUNT_KEY = "moon_soul_star_kills"
SOUL_FLAME = "soul_flame"
SOUL_FLAME_OFFSET = (1.0, 1.0, 1.0)
KILL_PARTICLE_COUNT = 15
KILL_PARTICLE_HEIGHT = 1.0
LOCATE_RADIUS = 100
# 使用当刻没查完 (Worldgen.LOCATE_MAX_EVALUATIONS 用完) 时, 之后每游戏刻每人再评估这么多个新区域 (群系查询约 1 ms / 个)
LOCATE_TICK_EVALUATIONS = 12
# 事件里加入的世界事件晚 1 刻计时: 延迟 3 即挡住随后 4 tick
USE_COOLDOWN = 3
# 基岩没有末影之眼抛出音; 原版扔末影之眼用默认 throw 音 random.bow
LAUNCH_SOUND = "random.bow"
LAUNCH_VOLUME = 0.5
SOUL_STAR_SOUND = "moon.soul_star"
LAND_VOLUME = 1.0
LAND_PITCH = 1.0
# 拖尾 (SoulStarEntity.spawnTrailParticles): 绕速度方向螺旋, 半径 0.25, 每 tick 30 度, 粒子速度 = 实体速度 * 0.1
TRAIL_PARTICLE = "sparkles_soul_star"
TRAIL_RADIUS = 0.25
TRAIL_DEGREES_PER_TICK = 30.0
TRAIL_SPEED = 0.1

# ---------- 雕纹石头祭坛 (ChiseledStoneAltarBlock, SoulStarItem.useOnBlock) ----------

ALTAR = "moon:chiseled_stone_altar"
ALTAR_LIT_STATE = "moon:lit"
# 以被点击的祭坛为原点, (12, 0, 0) 与 (6, 0, 6) 的 4 个旋转
ALTAR_OFFSETS = ((12, 0, 0), (6, 0, 6), (0, 0, 12), (-6, 0, 6), (-12, 0, 0), (-6, 0, -6), (0, 0, -12), (6, 0, -6))
ALTARS_LIT_TO_SUMMON = 3
PLACE_VOLUME = 0.5
# 点亮时使用者客户端的蓝火圈: 中心 方块角 + (0.5, 1.2, 0.5), 半径 0.5, 15 点, 向上速度 0.03 ± 0.01
LIGHT_CENTER = (0.5, 1.2, 0.5)
LIGHT_RADIUS = 0.5
LIGHT_POINTS = 15
LIGHT_SPEED = 0.03
LIGHT_SPEED_RAND = 0.01
# blueFireParticleFactory: soulFlame, blueColorFade, 寿命 range(30, 40), 颜色偏移 0.5, 0.15 - 0.1t
BLUE_FIRE_VARS = {"life_min": 30, "life_max": 39, "color0": (0.0, 1.0, 1.0), "color1": (0.0, 0.3, 0.3),
                  "color_var": 0.5, "scale_rand": 0, "scale_a": 0.15, "scale_b": -0.1}
# randomDisplayTick: 触发概率见 Config/Blocks.RANDOM_DISPLAY_CHANCE
ALTAR_DISPLAY_EVENT = "lich_altar_display"
ALTAR_LIT_FIRE_ODDS = 3
ALTAR_FIRE_OFFSET = (0.5, 1.0, 0.5)
ALTAR_FIRE_SPREAD = 0.5
ALTAR_FIRE_VELOCITY = (0.0, 0.05, 0.0)
# paleSparkleParticleFactory: downsparkle, 白 -> 灰, 寿命 range(20, 30), 颜色偏移 0.1, 0.15 - 0.1t
ALTAR_SPARKLE = "downsparkle"
ALTAR_SPARKLE_OFFSET = (0.5, 2.0, 0.5)
ALTAR_SPARKLE_SPREAD = 0.5
ALTAR_SPARKLE_VELOCITY = (0.0, -0.05, 0.0)
ALTAR_SPARKLE_VARS = {"life_min": 20, "life_max": 29, "color0": (1.0, 1.0, 1.0), "color1": (0.5, 0.5, 0.5),
                      "color_var": 0.1, "scale_rand": 0, "scale_a": 0.15, "scale_b": -0.1}

# ---------- 召唤巫妖 (SoulStarItem.spawnLich) ----------

LICH = "moon:lich"
LICH_SIZE = (1.8, 3.0)
SUMMON_DELAY = 20
SUMMON_TRIES = 200
SUMMON_MIN_DISTANCE = 15.0
SUMMON_MAX_DISTANCE = 30.0
SUMMON_FALLBACK_OFFSET = (5.0, 0.0, 0.0)
# 生成烟雾 (MobEntity.playSpawnEffects): 包围盒内 20 个 poof, 用 VoidBlossom 的原版死亡烟雾副本; 巫妖与幻翼共用
SUMMON_SMOKE_EVENT = "lich_summon_smoke"
SUMMON_SMOKE = "death_explosion"

# ---------- 巫妖塔重置 (LichStructureRepair) ----------

REPAIR_ALTAR_DISTANCE = 6
REPAIR_CHEST = "minecraft:chest"
REPAIR_LICH_RANGE_SQ = 100 * 100
REPAIR_PARTICLE_OFFSET = (0.5, 1.0, 0.5)
REPAIR_PARTICLE_COUNT = 10

# ---------- 巫妖实体 (LichEntity, LichMovement, LichMoveLogic) ----------

# Entities.kt: 跟随范围 64, 眼高 3.0 * 0.85; LichEntity: DamageMemory(5), hpPercentRageModes
FOLLOW_RANGE = 64.0
EYE_HEIGHT = 2.55
HITS_TO_REMEMBER = 5
HP_MILESTONES = [0.0, 0.25, 0.5, 0.75, 1.0]

# 飞行 (VelocitySteering(flying_speed 5, 质量 120), VanillaCopies.travel 空气摩擦 0.91, 无重力):
# 每 tick 速度加 (normalize(方向) * 5 - 速度) / 120, 按速度移动, 再乘摩擦; 直线稳态速度 0.3886, 每 tick 位移 0.4270
FLYING_SPEED = 5.0
MASS = 120.0
AIR_FRICTION = 0.91
# 候选方向: 前方 4 格 (加当前速度) 的碰撞盒与射线检查, 射线从前方 1 格起, 液体也算挡住;
# 有目标时前方 4 格处与目标距离保持 15..30; 无目标时以 idlePosition 为中心 50 格 (见 LichServer._IsValidWanderDirection)
REACTION_DISTANCE = 4.0
TOO_CLOSE_DISTANCE = 15.0
TOO_FAR_DISTANCE = 30.0
IDLE_WANDER_DISTANCE = 50.0
# 游荡 goal 不是每 tick 都执行 (shouldRunEveryTick 为 false), 隔 1 tick 执行一次
WANDER_TICK_INTERVAL = 2
# lookAtTarget: 每 tick 偏航最多转 10 度, 俯仰 40 度
MAX_LOOK_YAW_CHANGE = 10.0
MAX_LOOK_PITCH_CHANGE = 40.0
# SwimGoal: 在液体中每 tick 80% 概率上浮, 竖直速度 + 0.04 (swimUpward)
SWIM_CHANCE = 0.8
SWIM_SPEED = 0.04
# LivingEntity.damage -> takeKnockback(0.4): 击退抗性 0, 水平速度减半后背离攻击者 0.4, 空中竖直速度不变
KNOCKBACK_STRENGTH = 0.4

# 永夜 (LichUtils.timeToNighttime): 每 tick 把时间设为当天 16000; 原作非主世界维度的 setTimeOfDay 不生效
ETERNAL_NIGHT_KEY = "lich.eternalNighttime"
DAY_LENGTH = 24000
NIGHT_TIME = 16000
OVERWORLD = 0

# 选招 (LichMoveLogic.kt): 常规招只记最近 4 次, 幻翼在其中时权重 0, 否则 2; 位置历史 10 tick
MOVE_HISTORY_SIZE = 4
MINION_WEIGHT = 2.0
POSITION_HISTORY_SIZE = 10
# 传送权重: 目标看不见巫妖 +4, 10 tick 内移动距离 <= 0.25 时 +8, 与目标脚底距离 < 6 时 +8
TELEPORT_WEIGHT_UNSEEN = 4.0
TELEPORT_WEIGHT_STUCK = 8.0
STUCK_DISTANCE = 0.25
TELEPORT_WEIGHT_CLOSE = 8.0
TELEPORT_CLOSE_DISTANCE = 6.0
# 各招冷却 (perform 返回值); 目标不是玩家时什么都不做, 返回同样的值, 暴走霜星例外返回 80
COMET_COOLDOWN = 80
VOLLEY_COOLDOWN = 80
MINION_COOLDOWN = 80
TELEPORT_COOLDOWN = 80
COMET_RAGE_COOLDOWN = 240
VOLLEY_RAGE_COOLDOWN = 180
VOLLEY_RAGE_NON_PLAYER_COOLDOWN = 80
MINION_RAGE_COOLDOWN = 292

# 客户端动画 (AnimationHolder): 收到状态字节时写入动画序号和递增序列号, 动画控制器在序列号变化时切换 (同一动画再来时重播)
ANIMATION_QUERY = "query.mod.moon_lich_anim"
ANIMATION_SEQ_QUERY = "query.mod.moon_lich_anim_seq"
# 状态字节 -> 动画序号 (见 lich.animation_controllers.json): 1 summon_fireball, 2 summon_missiles, 3 summon_minions,
# 4 rage_mode, 5 teleport (之后循环 teleporting), 6 unteleport, 7 idle
ANIMATIONS = {5: 1, 6: 2, 7: 3, 8: 4, 11: 4, 12: 4, 9: 5, 10: 6, 3: 7}

# 待机粒子 (LichParticleHandler.tick): 每 tick 10% 在 脚底 - (0, 1, 0) + randVec * 2 放 1 个 soulFlame, 速度 = 巫妖速度;
# blueColorFade, 寿命 range(30, 40), 颜色偏移 0.5, 缩放 0.25 - 0.1t
IDLE_PARTICLE_CHANCE = 0.9
IDLE_PARTICLE_OFFSET = (0.0, -1.0, 0.0)
IDLE_PARTICLE_SPREAD = 2.0
IDLE_PARTICLE_VARS = {"life_min": 30, "life_max": 39, "color0": (0.0, 1.0, 1.0), "color1": (0.0, 0.3, 0.3),
                      "color_var": 0.5, "scale_rand": 0, "scale_a": 0.25, "scale_b": -0.1}
# 血量跨过 25 / 50 / 75% (状态 13, hpThresholdEffect): 眼睛处 20 个 soulFlame, 速度 randVec, 寿命 20, 缩放 0.5
THRESHOLD_PARTICLE_COUNT = 20
THRESHOLD_PARTICLE_VARS = {"life_min": 20, "life_max": 20, "scale_rand": 0, "scale_a": 0.5}

# ---------- 坠星, 霜星齐射 (CometAction, VolleyAction, CometProjectile, MagicMissileProjectile) ----------

# 投射物 (ProjectileThrower): 速度 = normalize(dx, dy + 水平距离 * 0.2, dz) * 1.6, 散度 0; 由引擎 minecraft:projectile 飞行
COMET = "moon:comet"
BLUE_FIREBALL = "moon:blue_fireball"
PROJECTILE_SPEED = 1.6
# 直接命中时穿过的实体 (ExemptEntities(listOf(MinionAction.summonEntityType)), 即所有幻翼)
PROJECTILE_EXEMPT = frozenset(["minecraft:phantom"])
ATTACK_SOUND_RANGE = 64.0
# 坠星: 第 10 tick 后在脚底播准备音; 第 60 tick 后从 眼睛 + (0, 2, 0) 向当时目标的包围盒中心投出彗星, 再播发射音
COMET_PREPARE_DELAY = 10
COMET_THROW_DELAY = 60
COMET_LAUNCH_OFFSET = (0.0, 2.0, 0.0)
COMET_PREPARE_SOUND = "moon.comet_prepare"
COMET_SHOOT_SOUND = "moon.comet_shoot"
COMET_SOUND_VOLUME = 3.0
# 彗星命中 (onImpact): 在彗星位置爆炸, 来源巫妖, 不起火
COMET_EXPLOSION_KEY = "lich.comet.explosionStrength"
# 彗星被攻击 (damage) 也会引爆: 爆炸等引擎伤害走 DamageEvent; 基岩雪球 runtime 的投射物准星选不中, 箭也会穿过 (实测), 由脚本判定:
# 箭 / 三叉戟本 tick 的相对位移线段穿过彗星的投射物命中盒 (原版投射物命中实体时外扩 0.3); 每 tick 在彗星周围这么大范围内找
COMET_BREAKERS = frozenset(["minecraft:arrow", "minecraft:thrown_trident"])
# 彗星碰撞盒 (以脚底为原点), 以及外扩 0.3 后的投射物命中盒
COMET_BOX = (-0.125, 0.0, -0.125, 0.125, 0.25, 0.125)
COMET_PROJECTILE_HIT_BOX = (-0.425, -0.3, -0.425, 0.425, 0.55, 0.425)
# 彗星中心经过这些方块时引爆 (原作进岩浆, 碰到火 / 仙人掌受伤 -> damage -> onImpact)
COMET_IGNITE_BLOCKS = frozenset(["minecraft:lava", "minecraft:flowing_lava", "minecraft:fire", "minecraft:soul_fire",
                                 "minecraft:cactus"])
COMET_BREAKER_SEARCH = 5.0
# 玩家近战: 客户端按眼睛与视线在 5 格内判定, 服务端按攻击距离 (生存 3, 创造 5, entity_interaction_range) 复核
COMET_REACH = 3.0
COMET_CREATIVE_REACH = 5.0
# 霜星齐射: 第 10 tick 后播准备音; 第 46 tick 后从 眼睛 + 偏移 向 出招时目标的包围盒中心 + 偏移的水平分量 各投出一个冰球, 再播发射音.
# 偏移为 MathLogic.AxisOffset 的 (前, 上, 侧), 以巫妖朝向为前方 (getMissileLaunchOffsets)
VOLLEY_PREPARE_DELAY = 10
VOLLEY_THROW_DELAY = 46
MISSILE_LAUNCH_OFFSETS = ((0.0, 1.0, 2.0), (0.0, 1.5, 1.0), (0.0, 2.0, 0.0), (0.0, 1.5, -1.0), (0.0, 1.0, -2.0))
MISSILE_PREPARE_SOUND = "moon.missile_prepare"
MISSILE_PREPARE_VOLUME = 4.0
MISSILE_SHOOT_SOUND = "moon.missile_shoot"
MISSILE_SHOOT_VOLUME = 3.0
# 冰球命中生物: 伤害为巫妖攻击力 (damageSources.thrown), 再加缓慢 (时长 tick 与等级读配置); 命中方块播落地音 (音量 1, 音高 1)
MISSILE_SLOWNESS = "slowness"
MISSILE_DURATION_KEY = "lich.missile.statusEffectDuration"
MISSILE_POTENCY_KEY = "lich.missile.statusEffectPotency"
MISSILE_LAND_SOUND = "moon.blue_fireball_land"
# 客户端蓄力粒子 (cometEffect, volleyEffect): 收到状态后第 16..60 tick 每 tick 在彗星发射点放 1 个 cometTrail (颜色偏移 0.5);
# 第 17..46 tick 每 tick 在 5 个冰球发射点各放 1 个 soulFlame (寿命 2, 颜色偏移 0.5)
COMET_CHARGE_DELAY = 15
COMET_CHARGE_PARTICLE = "disappearing_swirl_comet"
VOLLEY_CHARGE_DELAY = 16
VOLLEY_CHARGE_VARS = {"life_min": 2, "life_max": 2, "color_var": 0.5}

# ---------- 传送 (TeleportAction) ----------

# 落点: 目标脚底为中心 RangedSpawnPosition(20, 35) (距离恒 20, 原作缺陷), 最多 100 次, 按巫妖碰撞箱判定生成谓词;
# 第一轮另要求巫妖当前在目标视线内 (与候选点无关, 原作缺陷), 失败后第二轮以目标所在列的最高方块之上为中心
TELEPORT_TRIES = 100
TELEPORT_MIN_DISTANCE = 20.0
TELEPORT_MAX_DISTANCE = 35.0
# 找到落点后第 10 tick 后播准备音 (巫妖脚底), 第 40 tick 后瞬移, 发状态 10, 在新位置播传送音
TELEPORT_SOUND_DELAY = 10
TELEPORT_DELAY = 40
TELEPORT_PREPARE_SOUND = "moon.teleport_prepare"
TELEPORT_PREPARE_VOLUME = 3.0
TELEPORT_SOUND = "moon.lich_teleport"
TELEPORT_VOLUME = 2.0
# 客户端 (teleportEffect, endTeleportEffect): 状态 9 后第 16..25 tick, 状态 10 后第 2..11 tick,
# 每 tick 在 眼睛 + randVec * 3 放 1 个传送紫旋涡 (寿命 range(10, 15), 全亮)
TELEPORT_PARTICLE = "disappearing_swirl_teleport"
TELEPORT_PARTICLE_DELAY = 15
END_TELEPORT_PARTICLE_DELAY = 1
TELEPORT_PARTICLE_DURATION = 10
TELEPORT_PARTICLE_SPREAD = 3.0

# ---------- 召唤幻翼 (MinionAction) ----------

# 出招后第 40 tick 后召唤一只: 目标脚底为中心 RangedSpawnPosition(4, 8) (距离恒 4, 原作缺陷), 最多 30 次,
# 按幻翼碰撞箱 (Java 0.9 x 0.5) 判定; 成功时落点放魔法阵并播符文音, 再 40 tick 后生成幻翼, 巫妖处播召唤音
MINION_SUMMON_DELAY = 40
MINION_TRIES = 30
MINION_MIN_DISTANCE = 4.0
MINION_MAX_DISTANCE = 8.0
MINION_SPAWN_DELAY = 40
PHANTOM = "minecraft:phantom"
PHANTOM_SIZE = (0.9, 0.5)
# 原版幻翼, 普通体型 (原作 NBT 的 Size 2 被 PhantomEntity.initialize 重置为 0), 生命与上限 14
MINION_HEALTH = 14.0
MAGIC_CIRCLE = "magic_circle"
MINION_RUNE_SOUND = "moon.minion_rune"
MINION_SUMMON_SOUND = "moon.minion_summon"
MINION_SUMMON_VOLUME = 0.7
MINION_SUMMON_PITCH = 1.0
# 客户端 (minionEffect): 状态 7 后第 11..40 tick 每 tick 在 眼睛 + (0, 1, 0) + 水平方向 * 高斯 放 1 个白色 soulFlame,
# 速度 (0, 0.2 + [-0.2, 0.2), 0)
MINION_PARTICLE_DELAY = 10
MINION_PARTICLE_OFFSET = (0.0, 1.0, 0.0)
MINION_PARTICLE_SPEED = 0.2
MINION_PARTICLE_VARS = {"color0": (1.0, 1.0, 1.0), "color1": (1.0, 1.0, 1.0)}

# ---------- 暴走 (CometRageAction, VolleyRageAction, MinionRageAction) ----------

# 暴走坠星: 出招当刻按朝向算出半径 3, 6 等分, 垂直于朝向的圆上的 6 个偏移 (circleCallback);
# 第 i 颗在第 60 + 30i tick 后从 当前眼睛 + 偏移 i 投向当时目标的包围盒中心, 每颗播发射音; 出招时播暴走准备音
RAGE_COMET_COUNT = 6
RAGE_COMET_RADIUS = 3.0
RAGE_COMET_INITIAL_DELAY = 60
RAGE_COMET_BETWEEN_DELAY = 30
RAGE_PREPARE_SOUND = "moon.rage_prepare"
RAGE_PREPARE_VOLUME = 1.0
# 暴走霜星: 4 波, 第 i 波在第 60 + 30i tick 后, 按当时朝向算该波偏移, 从 眼睛 + 偏移 投向 目标中心 + 偏移 (同波平行);
# 横线为 (前 3, 侧 +4) 到 (前 3, 侧 -4) 的 9 点, 竖线为横线各点绕朝向转 90 度, 十字为两者相加, X 为十字绕朝向再转 45 度
RAGE_VOLLEY_COUNT = 4
RAGE_VOLLEY_INITIAL_DELAY = 60
RAGE_VOLLEY_BETWEEN_DELAY = 30
RAGE_VOLLEY_LINE_START = (3.0, 0.0, 4.0)
RAGE_VOLLEY_LINE_END = (3.0, 0.0, -4.0)
RAGE_VOLLEY_LINE_POINTS = 9
RAGE_VOLLEY_UP_DOWN_DEGREES = 90.0
RAGE_VOLLEY_X_DEGREES = 45.0
# 暴走召唤: 第 k 只 (k = 0..8) 在第 40 + 40k - 3 * (0 + .. + k) tick 后召唤 (40, 77, .., 252), 总占用 252 + 40 = 292
RAGE_MINION_COUNT = 9
RAGE_MINION_INITIAL_DELAY = 40
RAGE_MINION_BETWEEN_DELAY = 40
RAGE_MINION_DELAY_DECREASE = 3
# 客户端 (cometRageEffect): 第 i 个发射点在状态后第 30i + 1 .. 30i + 60 tick 每 tick 放 1 个彗星蓄力旋涡 (按当前朝向重算);
# 第 1..240 tick 每 tick 在眼睛周围半径 3, 72 点, 垂直于朝向的圆环上各放 1 个 soulFlame (白 -> 灰, 寿命 range(0, 7))
RAGE_RING_RADIUS = 3.0
RAGE_RING_POINTS = 72
RAGE_RING_VARS = {"life_min": 0, "life_max": 6, "color0": (1.0, 1.0, 1.0), "color1": (0.5, 0.5, 0.5)}
# 客户端 (volleyRageEffect): 第 i 波的各发射点在状态后第 31 + 30i .. 60 + 30i tick 每 tick 放 soulFlame (同霜星蓄力)
RAGE_VOLLEY_PARTICLE_DELAY = 30
# 客户端 (minionRageEffect): 状态后第 11 tick 在脚底 (此刻) 起画 3 个垂直于朝向的环 (半径, 点数, 画完的 tick 数);
# 第 j 点在 int(j * tick 数 / 点数) tick 后放 blueColorFade soulFlame (寿命 10, 颜色偏移 0.5), 画完时所有点再放白色 soulFlame
# (寿命 range(20, 30)). 原作给环 2, 3 的 120 / 240 度旋转结果被丢弃 (Vec3d 不可变), 三环没有相位差, 这里同样不转
RAGE_SUMMON_RING_DELAY = 10
RAGE_SUMMON_RINGS = ((3.0, 30, 12), (6.0, 60, 24), (9.0, 90, 36))
RAGE_SUMMON_RING_VARS = {"life_min": 10, "life_max": 10, "color0": (0.0, 1.0, 1.0), "color1": (0.0, 0.3, 0.3),
                         "color_var": 0.5}
RAGE_SUMMON_RING_COMPLETE_VARS = {"life_min": 20, "life_max": 29, "color0": (1.0, 1.0, 1.0),
                                  "color1": (1.0, 1.0, 1.0)}

# ---------- 死亡 (LichEntity.onDeath, LichParticleHandler.deathEffect) ----------

# 死后第 1..18 tick 每 tick 在眼点发 int(经验总量 / 18) 点, 余数不补 (1500 -> 83 x 18 = 1494)
EXPERIENCE_DROP_KEY = "lich.experienceDrop"
DEATH_EXPERIENCE_TICKS = 18
# 以巫妖方块坐标所在格为中心外扩 100 格的盒内, 全部幻翼 (含自然生成的) 当刻被杀死
DEATH_PHANTOM_RANGE = 100
# 客户端 (deathEffect): 状态 3 后第 1..10 tick 每 tick 在眼点放 5 个 soulFlame, 速度 randVec;
# blueColorFade, 寿命 range(40, 80), 颜色偏移 0.5, 缩放 0.5 - 0.3t
DEATH_PARTICLE_TICKS = 10
DEATH_PARTICLE_COUNT = 5
DEATH_PARTICLE_VARS = {"life_min": 40, "life_max": 79, "color0": (0.0, 1.0, 1.0), "color1": (0.0, 0.3, 0.3),
                       "color_var": 0.5, "scale_rand": 0, "scale_a": 0.5, "scale_b": -0.3}
