# -*- coding: utf-8 -*-
"""下界铁掌常量 (原作 GauntletEntity, GauntletGoalHandler, GauntletBlackstoneBlock)."""

IDENTIFIER = "moon:gauntlet"

# Entities.kt:140-146
FOLLOW_RANGE = 48.0
# GauntletEntity.kt:113: 无目标时 getArmor() 返回 24
IDLE_ARMOR = 24
# GauntletEntity.kt:69
IMMUNE_EFFECTS = ("wither", "poison")

# GauntletGoalHandler.isAggroed: 框架 ExtraData 子键; 激活时触发的实体事件 (休眠组件组换成激活组件组)
DATA_AGGROED = "isAggroed"
ACTIVATE_EVENT = "moon:activate"

# ---------- 实体与飞行 (Entities.kt:86, GauntletHitboxes, GauntletMovement, VanillaCopies.travel) ----------

# 眼高 4.0 * 0.4
EYE_HEIGHT = 1.6
# 只在有目标时: 每 tick 速度加 (normalize(方向) * 4 - 速度) / 120, 按速度移动, 再乘摩擦 0.85;
# 直线稳态速度 0.1804, 每 tick 位移 0.2122
FLYING_SPEED = 4.0
MASS = 120.0
AIR_FRICTION = 0.85
# 候选方向: 前方 4 格 (加当前速度) 的碰撞盒与射线检查; 前方 4 格处与目标脚底保持 5..25 格
REACTION_DISTANCE = 4.0
TOO_CLOSE_DISTANCE = 5.0
TOO_FAR_DISTANCE = 25.0
# lookAtEntity(目标, 10, 90): 看向目标眼睛, 每 tick 偏航最多 10 度, 俯仰 90 度; 没有目标时 LookControl 把俯仰归 0
MAX_LOOK_YAW_CHANGE = 10.0
MAX_LOOK_PITCH_CHANGE = 90.0

# ---------- 部件命中盒与弱点判定 (GauntletHitboxes.kt) ----------

# 姿态: 张手 (默认, 也是加载后的姿态, 原作不存档) / 握拳
HITBOX_OPEN_HAND = 0
HITBOX_FIST = 1
# 换组件组的实体事件 (方块碰撞箱与引擎命中盒一起换)
HITBOX_EVENTS = {HITBOX_OPEN_HAND: "moon:open_hand", HITBOX_FIST: "moon:fist"}
# 方块碰撞盒 (宽, 高): overrideCollisionBox 张手 2 x 4 x 2, 握拳 2 x 2 x 2
HITBOX_SIZES = {HITBOX_OPEN_HAND: (2.0, 4.0), HITBOX_FIST: (2.0, 2.0)}
# 部件: (名称, 全尺寸 (x, y, z), 偏移, 父部件, 固定俯仰 (度, None 为运行时的实体俯仰), 旋转枢轴 (相对旋转点到盒心));
# 根部件绕 Y 轴 -yaw. 中心 = 父中心 + 父旋转 * (偏移 - 枢轴 + 自身旋转 * 枢轴), 自身倾角只转自己的盒子
_NO_PIVOT = (0.0, 0.0, 0.0)
HITBOX_PARTS = {
    HITBOX_OPEN_HAND: (
        ("rootYaw", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), None, 0.0, _NO_PIVOT),
        ("rootPitch", (2.0, 2.6, 0.6), (0.0, 1.3, 0.0), "rootYaw", None, (0.0, -0.2, 0.0)),
        ("eye", (1.1, 1.2, 0.2), (-0.025, 0.35, 0.4), "rootPitch", 0.0, _NO_PIVOT),
        ("fingers", (1.5, 2.0, 0.5), (0.0, 1.8, 0.5), "rootPitch", 35.0, _NO_PIVOT),
        ("thumb", (0.3, 1.6, 0.3), (1.0, 0.6, 0.7), "rootPitch", 30.0, _NO_PIVOT),
        ("pinky", (0.25, 1.0, 0.25), (-0.9, 1.7, 0.5), "rootPitch", 35.0, _NO_PIVOT),
    ),
    HITBOX_FIST: (
        ("rootFistYaw", (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), None, 0.0, _NO_PIVOT),
        ("rootFist", (2.0, 1.5, 2.0), (0.0, 1.0, 0.0), "rootFistYaw", None, _NO_PIVOT),
    ),
}
EYE_PART = "eye"
# 原作 isInsideWall() 恒 false, 没有窒息伤害; 引擎仍上报 DamageEvent (damage_sensor 只挡扣血)
IN_WALL_CAUSE = "suffocation"
# 被拒绝时: 非弹射物且直接来源是生物则把它推离铁掌 (takeKnockback 0.5); 非火焰伤害播叮当声 (音量 1, 随机音高, 16 格)
DEFLECT_KNOCKBACK = 0.5
CLINK_SOUND = "moon.gauntlet_clink"

# 客户端动画 (AnimationHolder, 过渡 0): 收到状态字节时写入动画序号和递增序列号, 动画控制器在序列号变化时切换
ANIMATION_QUERY = "query.mod.moon_gauntlet_anim"
ANIMATION_SEQ_QUERY = "query.mod.moon_gauntlet_anim_seq"
# 状态字节 -> 动画序号 (见 gauntlet.animation_controllers.json): 1 punch_start (之后循环 punch_loop), 2 punch_stop,
# 3 laser_eye_start (之后循环 laser_eye_loop), 4 laser_eye_stop, 5 swirl_punch, 6 cast, 7 death, 其余播完循环 idle;
# 8 为停止攻击 (6): 立即回到 idle, 已在 idle 时不重播
ANIMATIONS = {4: 1, 5: 2, 8: 3, 9: 4, 10: 5, 11: 6, 3: 7, 6: 8}
# 受伤贴图 (GauntletTextureProvider: hurtTime > 0, 受伤后 10 tick): 客户端生命下降时置 1, 10 tick 后清零
HURT_QUERY = "query.mod.moon_gauntlet_hurt"
HURT_TEXTURE_TICKS = 10

# ---------- 选招 (GauntletMoveLogic.kt, GauntletAttacks.kt; 状态字节见 Config/Fx.py 的 GAUNTLET_*) ----------

# HistoricalData(0, 4): 初始含 0, 保留最近 4 招
MOVE_HISTORY_SIZE = 4
# 普通拳恒 1; 激光 0.7 (血量 < 85% 且上一招不是激光); 转体拳 0.7 (血量 < 70% 且上一招不是转体拳);
# 致盲 1.0 (血量 < 50% 且历史里没有致盲)
PUNCH_WEIGHT = 1.0
LASER_WEIGHT = 0.7
SWIRL_PUNCH_WEIGHT = 0.7
BLINDNESS_WEIGHT = 1.0
LASER_HEALTH_RATIO = 0.85
SWIRL_PUNCH_HEALTH_RATIO = 0.7
BLINDNESS_HEALTH_RATIO = 0.5
# 冷却; 出拳, 转体拳, 激光在出招时没有目标则返回 40 (致盲不判断)
PUNCH_COOLDOWN = 80
LASER_COOLDOWN = 120
BLINDNESS_COOLDOWN = 80
NO_TARGET_COOLDOWN = 40

# ---------- 普通拳与转体拳 (PunchAction.kt, SwirlPunchAction.kt) ----------

# 冲刺目标点 = 眼睛 + (瞄准点 - 眼睛) * 1.2, 出招时定下; 普通拳瞄目标脚底, 转体拳瞄目标碰撞盒中心
DASH_TARGET_SCALE = 1.2
# 出招时 addVelocity(0, 0.7, 0) (无重力, 衰减 0.85, 共上升约 4.67 格)
PUNCH_JUMP = (0.0, 0.7, 0.0)
# 普通拳出招时破坏 c = floor(脚底 + 视线) 周围 c - (1, 1, 1) .. c + (2, 3, 2) 的方块 (Box.enclosing 含端点, 4x5x4, 原作缺陷)
PUNCH_BREAK_LOW = (-1, -1, -1)
PUNCH_BREAK_HIGH = (2, 3, 2)
# 握拳 (可取消); 张手 (不可取消, 保证回到张手)
CLOSE_FIST_DELAY = 7
PUNCH_OPEN_HAND_DELAY = 64
SWIRL_OPEN_HAND_DELAY = 60
# 普通拳 T+12 叮当声: 音量 2, 音高 randomPitch * 0.8, 32 格
PUNCH_CLINK_DELAY = 12
PUNCH_CLINK_VOLUME = 2.0
PUNCH_CLINK_PITCH_SCALE = 0.8
PUNCH_CLINK_RANGE = 32.0
# 转体拳 T 旋转音: 音量 2, 音高 1, 64 格
SPIN_PUNCH_SOUND = "moon.gauntlet_spin_punch"
SPIN_PUNCH_VOLUME = 2.0
SPIN_PUNCH_RANGE = 64.0
# 冲刺 (accelerateTowardsTarget): 从开始时刻起 15 次, 第一次 0.6, 之后普通拳 0.32 / 转体拳 0.4; 脚底进入目标点 3 格内永久停止
PUNCH_ACCELERATE_DELAY = 16
SWIRL_ACCELERATE_DELAY = 30
ACCELERATE_TICKS = 15
FIRST_ACCELERATION = 0.6
PUNCH_ACCELERATION = 0.32
SWIRL_ACCELERATION = 0.4
ACCELERATE_STOP_DISTANCE = 3.0
# 撞击判定 (whilePunchActive) 从加速开始到此时刻之前 (可取消); 普通拳此刻下发 stopPunch (5)
PUNCH_UNCLENCH_DELAY = 56
# 撞方块: 上一刻速度 > 0.55 时在脚底爆炸, 威力 = 速度 * 配置倍率 (不起火); 转体拳充能时改为配置威力并起火, 之后不再充能
IMPACT_MIN_SPEED = 0.55
NORMAL_EXPLOSION_KEY = "gauntlet.normalPunchExplosionMultiplier"
ENERGIZED_EXPLOSION_KEY = "gauntlet.energizedPunchExplosionSize"
# 撞生物: 实体包围盒 (宽 5, 高 4; 不是方块碰撞箱) 内的生物每 tick tryAttack, 再叠加铁掌速度 * 0.5
IMPACT_BOX_SIZE = (5.0, 4.0)
IMPACT_VELOCITY_SCALE = 0.5

# ---------- 能量护盾 (GauntletClientEnergyShieldHandler.kt, GauntletEnergyRenderer.kt) ----------

# 服务端充能状态变化时下发 (实体, 是否充能); 客户端每 tick 1 个火花, 护盾透明度每 tick +0.1 共 10 次
ENERGY_EVENT = "gauntlet_energized"
ENERGY_QUERY = "query.mod.moon_gauntlet_energy"
ENERGY_ALPHA_STEP = 0.1
ENERGY_FADE_TICKS = 10
# 火花: 眼睛 + (视线 x Y 轴) 绕视线转 range(0, 359) 度; 速度 = 偏移绕视线再转 90 度 * 0.1; SPARKLES, LASER_RED 偏移 0.2,
# 缩放 0.25, 全亮 (gauntlet_revive_sparkles 预设改颜色偏移与缩放)
ENERGY_PARTICLE = "gauntlet_revive_sparkles"
ENERGY_PARTICLE_VARS = {"color_var": 0.2, "scale_rand": 0, "scale_a": 0.25}
ENERGY_PARTICLE_ANGLE = 359
ENERGY_PARTICLE_SPIN = 90.0
ENERGY_PARTICLE_SPEED = 0.1

# ---------- 激光 (LaserAction.kt, GauntletClientLaserHandler.kt, LaserParticleRenderer.kt, GauntletLaserRenderer.kt) ----------

# 出招时播蓄力音 (音量 3, 音高 1, 64 格); EventSeries: T+25 通知客户端开始画光束 (可取消), T+26..T+85 每 tick 记录出招时目标
# 碰撞盒中心 (可取消), 之后一 tick (不可取消, 中途取消时为取消后的下一 tick) 清空历史并下发状态 9
LASER_CHARGE_SOUND = "moon.gauntlet_laser_charge"
LASER_CHARGE_VOLUME = 3.0
LASER_CHARGE_RANGE = 64.0
LASER_START_DELAY = 25
LASER_TICKS = 60
# 目标位置历史 HistoricalData(ZERO, 8): 初始含 (0, 0, 0), 记满 8 条起每 tick 射向最旧的一条 (滞后 7 tick);
# 第 7 次记录时最旧的仍是初始值, 射向世界原点 (原作缺陷)
LASER_HISTORY_SIZE = 8
# 射线 = 眼睛 -> 眼睛 + normalize(目标点 - 眼睛) * 30 (方块碰撞箱, 不含液体)
LASER_LENGTH = 30.0
# 命中方块且实体 age 为偶数时破坏命中点 ±0.1 盒内的方块 (destroyBlocks); 线段上 (命中方块时到命中点为止) 的生物
# 受 攻击力 x 0.75 的伤害 (攻击力临时修饰 -0.25 ADD_MULTIPLIED_BASE, 默认 12)
LASER_BREAK_EXPAND = 0.1
LASER_DAMAGE_SCALE = 0.75
# T+25 下发 (铁掌, 目标); 客户端收到状态 9 时停止 (同 laserTarget 归零), 没收到时 LASER_CLIENT_TIMEOUT tick 后自行停止
LASER_EVENT = "gauntlet_laser"
LASER_CLIENT_TIMEOUT = 62

# 客户端光束 (守卫者光束, 画在铁掌自身的附加模型 gauntlet_beam 上): 长度 (> 0 时渲染) 与世界方向单位向量, 每帧更新
BEAM_LEN_QUERY = "query.mod.moon_gauntlet_beam_len"
BEAM_DIR_QUERIES = ("query.mod.moon_gauntlet_beam_x", "query.mod.moon_gauntlet_beam_y",
                    "query.mod.moon_gauntlet_beam_z")
# 光束粒子 (LaserParticleRenderer, 限 20 帧/秒): 眼睛 + 光束 * random() 处 1 个, 速度 normalize(新终点 - 旧终点) * 0.1;
# 蓄力 (状态 8 后 85 tick, 每 tick 2 个): 偏移 = (视线 x Y 轴) 绕视线转 range(0, 359) 度, 位置 眼睛 + 偏移 + 视线 * 0.5,
# 速度 -normalize(偏移) * 0.07 + 实体速度 * 1.2. 都是 SPARKLES, LASER_RED 颜色偏移 0.2, 全亮, 默认缩放
LASER_PARTICLE = "gauntlet_revive_sparkles"
LASER_PARTICLE_VARS = {"color_var": 0.2}
LASER_PARTICLE_FPS = 20.0
LASER_PARTICLE_SPEED = 0.1
LASER_CHARGE_TICKS = 85
LASER_CHARGE_COUNT = 2
LASER_CHARGE_ANGLE = 359
LASER_CHARGE_FORWARD = 0.5
LASER_CHARGE_INWARD = 0.07
LASER_CHARGE_INHERIT = 1.2

# ---------- 致盲 (BlindnessAction.kt, GauntletBlindnessIndicatorParticles.kt) ----------

# 出招时播施法音 (音量 3, 音高 1, 64 格); T+10 握拳 (可取消), T+43 张手 (不可取消)
CAST_SOUND = "moon.gauntlet_cast"
CAST_VOLUME = 3.0
CAST_RANGE = 64.0
BLINDNESS_FIST_DELAY = 10
BLINDNESS_OPEN_HAND_DELAY = 43
# T+30 (可取消) 选玩家: 脚底在铁掌脚底 ±64 / ±32 / ±64 盒内, 可攻击 (canTarget), 距离 <= max(64 x 被发现距离系数, 2),
# 铁掌眼睛到玩家眼睛无方块遮挡; 有人时通知客户端, 并在回调里加延迟 50 的事件 (实际 T+81, 可取消) 给这些玩家失明 7 秒
BLINDNESS_SELECT_DELAY = 30
BLINDNESS_BOX = (64.0, 32.0, 64.0)
BLINDNESS_MAX_DISTANCE = 64.0
BLINDNESS_MIN_DISTANCE = 2.0
BLINDNESS_EFFECT_DELAY = 50
BLINDNESS_EFFECT = "blindness"
BLINDNESS_SECONDS = 7
# 客户端: 状态 11 后 10 tick 每 tick 4 个灵魂火 (眼睛 + normalize(randVec) * 2, 速度 randVec * 0.05 + (0, 0.05, 0),
# DARK_RED, 缩放 0.25, 寿命 20, 全亮)
CAST_FLAME = "soul_flame"
CAST_FLAME_VARS = {"color0": (0.4, 0.0, 0.0), "color1": (0.4, 0.0, 0.0), "scale_rand": 0, "scale_a": 0.25,
                   "life_min": 20, "life_max": 20}
CAST_FLAME_TICKS = 10
CAST_FLAME_COUNT = 4
CAST_FLAME_RADIUS = 2.0
CAST_FLAME_SPEED = 0.05
CAST_FLAME_RISE = (0.0, 0.05, 0.0)
# 被选中的玩家: 21 个眼睛 (i = 0..20) 绕 脚底 + (0, i * 0.1, 0) 水平转 (半径 1, 2 度/tick, 起始角 nextInt(360)),
# 白 -> LASER_RED, 全亮, 寿命 60..69 (eye_open_gauntlet 预设); 发射器绑在玩家根骨骼上跟随玩家
BLINDNESS_EYE = "eye_open_gauntlet"
BLINDNESS_EYES = 21
BLINDNESS_EYE_STEP = 0.1
BLINDNESS_EYE_RADIUS = 1.0
BLINDNESS_EYE_SPEED = 2.0

# ---------- 封印与唤醒 (GauntletBlackstoneBlock.kt) ----------

BLACKSTONE = "moon:gauntlet_blackstone"
# onBreak 按 EAST, WEST, NORTH, SOUTH 顺序找相邻的雕纹黑石作为中心
SEAL_NEIGHBOR_ORDER = ((1, 0, 0), (-1, 0, 0), (0, 0, -1), (0, 0, 1))
# 铁掌脚底 = 中心方块角 + (0.5, -0.5, 0.5)
SPAWN_OFFSET = (0.5, -0.5, 0.5)
# 第 y 层 (y = -1..4) 的 3x3 在 TimedEvent(10 + y * 5) 拆除, 不掉落
SEAL_LAYERS = (-1, 0, 1, 2, 3, 4)
SEAL_HALF_WIDTH = 1
SEAL_BASE_DELAY = 10
SEAL_LAYER_DELAY = 5

# randomDisplayTick: 方块中心 + randVec().normalize() 处 1 个 SPARKLES, 静止, LASER_RED 颜色偏移 0.2, 全亮.
# 同 gauntlet_revive_sparkles 预设 (LASER_RED, 全亮), 只把颜色偏移改成 0.2
BLACKSTONE_DISPLAY_EVENT = "gauntlet_blackstone_display"
BLACKSTONE_PARTICLE = "gauntlet_revive_sparkles"
BLACKSTONE_PARTICLE_COLOR_VAR = 0.2

# ---------- 死亡 (ServerGauntletDeathHandler.kt, GauntletOverlay.kt) ----------

# 框架自管死亡: 致死当刻播死亡音 (getSoundVolume 2.0, 随机音高, 范围 32), 下发状态 3, 标记变种 1 (客户端白闪计时);
# deathTime == 50 时依次: 爆炸, 下界岩线与箱子, 经验, 移除实体
DEATH_TICKS = 50
DEATH_SOUND = "moon.gauntlet_death"
DEATH_SOUND_VOLUME = 2.0
DEATH_MARK_VARIANT = 1
# createExplosion(null, 脚底, 4.0, MOB): 无来源, 不起火, 受 mobGriefing
DEATH_EXPLOSION_POWER = 4.0
# createLoot: 第 i 条 (i = 0..4) 从脚底沿 randVec().normalize() 长 8 - i, 取 2 x 长 个点 (lineCallback), floor 成方块;
# 末端点放远古残骸, 其余放下界岩 (无条件替换, 后写覆盖先写); 之后脚底方块 +1 放箱子并设战利品表
SPAWN_DEBRIS_KEY = "gauntlet.spawnAncientDebrisOnDeath"
DEBRIS_LINES = 5
DEBRIS_MAX_LENGTH = 8
DEBRIS_LINE_BLOCK = "minecraft:netherrack"
DEBRIS_END_BLOCK = "minecraft:ancient_debris"
LOOT_CHEST = "minecraft:chest"
# Java 默认状态 FACING = NORTH; 基岩 aux 0 的箱子朝南 (实测)
LOOT_CHEST_STATES = {"minecraft:cardinal_direction": "north"}
LOOT_TABLE = "loot_tables/moon/chests/gauntlet.json"
# 世界调度器 TimedEvent(0, 20): 每 tick 在 脚底 + randVec().planeProject(Y) * 2 发 floor(总量 / 20) 经验, 实体移除后继续
EXPERIENCE_DROP_KEY = "gauntlet.experienceDrop"
EXPERIENCE_TICKS = 20
EXPERIENCE_SPREAD = 2.0
# 客户端白闪 (GauntletOverlay): progress = deathTime / 50, flash = sin(progress * 50) * 0.1 + progress * 0.9,
# 白色覆盖 = floor(clamp(flash, 0, 1) * 15) / 15 * 0.75 (原版 OverlayTexture); 公式在 gauntlet.entity.json 的 pre_animation,
# 主渲染控制器的 overlay_color 读 variable.death_white

# ---------- 封印重置 (GauntletStructureRepair.kt) ----------

SEALED_BLACKSTONE = "moon:sealed_blackstone"
# base = 包围盒中心下 10 格; base 起 3x3x5 全放尘封黑石砖, 再在 base 上一格放雕纹黑石十字 (中心与东, 北, 西, 南)
REPAIR_BASE_DOWN = 10
REPAIR_HALF_WIDTH = 1
REPAIR_HEIGHT = 5
# 条件: base 上一格不是雕纹黑石, 且 base (方块角) 100 格内没有铁掌 (含休眠与死亡中的)
REPAIR_BOSS_RANGE_SQ = 100.0 * 100.0
# 服务端粒子: base 上 5 格 (方块角), 100 个, 高斯偏移 3, 速度 0
REPAIR_PARTICLE = "gauntlet_revive_sparkles"
REPAIR_PARTICLE_HEIGHT = 5
REPAIR_PARTICLE_OFFSET = (3.0, 3.0, 3.0)
REPAIR_PARTICLE_COUNT = 100
