# -*- coding: utf-8 -*-
"""方块分类常量 (基岩 1.21.130 方块 id), 供 WorldServer 的方块判定使用."""

AIR = "minecraft:air"
# Java destroyBlocks 只跳过普通火 (Blocks.FIRE), 灵魂火照常破坏
FIRE = "minecraft:fire"
# 纯液体: Java breakBlock 把它放回自身流体, 等于没有破坏
LIQUIDS = frozenset(("minecraft:water", "minecraft:flowing_water", "minecraft:lava", "minecraft:flowing_lava"))

_LIGHT_BLOCKS = ["minecraft:light_block_%d" % level for level in xrange(16)]

# Java #minecraft:wither_immune (1.21.1); moving_piston 对应 moving_block, light 对应 light_block_0..15;
# 另加基岩独有的同类管理方块 (隐形基岩, 边界, 允许 / 拒绝方块)
WITHER_IMMUNE = frozenset([
    "minecraft:barrier",
    "minecraft:bedrock",
    "minecraft:end_portal",
    "minecraft:end_portal_frame",
    "minecraft:end_gateway",
    "minecraft:command_block",
    "minecraft:repeating_command_block",
    "minecraft:chain_command_block",
    "minecraft:structure_block",
    "minecraft:jigsaw",
    "minecraft:moving_block",
    "minecraft:reinforced_deepslate",
    "minecraft:invisible_bedrock",
    "minecraft:border_block",
    "minecraft:allow",
    "minecraft:deny",
] + _LIGHT_BLOCKS)

# IsOpenBlock: Java canReplace (手持为空时等于方块设置了 replaceable()) 的基岩对应;
# 雪层另判: 只有 1 层 (基岩 height == 0) 时可替换, 见 SNOW_LAYER
REPLACEABLE = frozenset([
    AIR,
    "minecraft:water",
    "minecraft:flowing_water",
    "minecraft:lava",
    "minecraft:flowing_lava",
    "minecraft:short_grass",
    "minecraft:fern",
    "minecraft:tall_grass",
    "minecraft:large_fern",
    "minecraft:deadbush",
    "minecraft:seagrass",
    FIRE,
    "minecraft:soul_fire",
    "minecraft:vine",
    "minecraft:glow_lichen",
    "minecraft:sculk_vein",
    "minecraft:structure_void",
    "minecraft:warped_roots",
    "minecraft:crimson_roots",
    "minecraft:nether_sprouts",
    "minecraft:hanging_roots",
    "minecraft:bubble_column",
    # 1.21.1 之后的新植物, 按新版 Java 的设定算可替换
    "minecraft:leaf_litter",
    "minecraft:short_dry_grass",
    "minecraft:tall_dry_grass",
    "minecraft:bush",
] + _LIGHT_BLOCKS)
SNOW_LAYER = "minecraft:snow_layer"

# IsTopSolid 以碰撞外接盒为主 (x, z 覆盖整格且顶到 y + 1), 以下修正与 Java isSideSolid(UP, FULL) 不一致的常见方块;
# 楼梯另按 upside_down_bit 判定 (外接盒总是整格, 只有倒放的顶面完整)
# 碰撞不满一格, 但 Java 顶面算完整
TOP_SOLID = frozenset(("minecraft:soul_sand", "minecraft:mud"))
# 外接盒是整格, 但 Java 顶面不完整
TOP_NOT_SOLID = frozenset([
    "minecraft:cauldron",
    "minecraft:composter",
    "minecraft:hopper",
    "minecraft:oak_leaves",
    "minecraft:spruce_leaves",
    "minecraft:birch_leaves",
    "minecraft:jungle_leaves",
    "minecraft:acacia_leaves",
    "minecraft:dark_oak_leaves",
    "minecraft:mangrove_leaves",
    "minecraft:cherry_leaves",
    "minecraft:pale_oak_leaves",
    "minecraft:azalea_leaves",
    "minecraft:azalea_leaves_flowered",
])

# 玻璃板式方块的连接 (Java PaneBlock.connectsTo): 玻璃板, 铁栏杆 (PaneBlock) 与墙 (#walls) 总是连接 (按名称后缀匹配);
# 其他方块要对面完整实心, 且不属于 Block.cannotConnect (潜影盒, 树叶, 屏障, 南瓜类, 西瓜)
PANE_CONNECT = frozenset(("minecraft:iron_bars",))
PANE_CONNECT_SUFFIXES = ("glass_pane", "_wall")
CANNOT_CONNECT = frozenset(("minecraft:barrier", "minecraft:carved_pumpkin", "minecraft:lit_pumpkin",
                            "minecraft:pumpkin", "minecraft:melon_block"))
CANNOT_CONNECT_SUFFIXES = ("shulker_box", "leaves", "leaves_flowered")

# 高度图 MOTION_BLOCKING_NO_LEAVES 跳过的树叶 (按名称后缀)
LEAVES_SUFFIXES = ("leaves", "leaves_flowered")

# 不掉落地破坏时, 内容物由脚本放回 (Java 破坏容器总会散落内容物); 只列 GetContainerItem 支持的容器.
# 潜影盒不列: Java 不掉落时内容物随潜影盒一起消失
SCATTER_CONTAINERS = frozenset((
    "minecraft:chest",
    "minecraft:trapped_chest",
    "minecraft:barrel",
    "minecraft:hopper",
    "minecraft:dispenser",
    "minecraft:dropper",
))

# CanSpawn: floor(pos) 处为这些方块时不能生成 (Java SpawnHelper.isClearForSpawn, 按不防火的实体):
# 铁轨 (#prevent_mob_spawning_inside), 非整格的红石信号源, 凋零玫瑰, 甜浆果丛, 仙人掌, 细雪, 火, 岩浆, 岩浆块, 营火.
# 整格方块 (含整格的信号源) 已由碰撞检测排除
# shortcut: 熄灭的营火也算 (Java 只算点燃的), 需要时读 extinguished 状态
SPAWN_FORBIDDEN = frozenset([
    "minecraft:rail",
    "minecraft:golden_rail",
    "minecraft:detector_rail",
    "minecraft:activator_rail",
    "minecraft:lever",
    "minecraft:wooden_button",
    "minecraft:spruce_button",
    "minecraft:birch_button",
    "minecraft:jungle_button",
    "minecraft:acacia_button",
    "minecraft:dark_oak_button",
    "minecraft:mangrove_button",
    "minecraft:cherry_button",
    "minecraft:bamboo_button",
    "minecraft:pale_oak_button",
    "minecraft:crimson_button",
    "minecraft:warped_button",
    "minecraft:stone_button",
    "minecraft:polished_blackstone_button",
    "minecraft:wooden_pressure_plate",
    "minecraft:spruce_pressure_plate",
    "minecraft:birch_pressure_plate",
    "minecraft:jungle_pressure_plate",
    "minecraft:acacia_pressure_plate",
    "minecraft:dark_oak_pressure_plate",
    "minecraft:mangrove_pressure_plate",
    "minecraft:cherry_pressure_plate",
    "minecraft:bamboo_pressure_plate",
    "minecraft:pale_oak_pressure_plate",
    "minecraft:crimson_pressure_plate",
    "minecraft:warped_pressure_plate",
    "minecraft:stone_pressure_plate",
    "minecraft:polished_blackstone_pressure_plate",
    "minecraft:light_weighted_pressure_plate",
    "minecraft:heavy_weighted_pressure_plate",
    "minecraft:tripwire_hook",
    "minecraft:daylight_detector",
    "minecraft:daylight_detector_inverted",
    "minecraft:redstone_torch",
    "minecraft:unlit_redstone_torch",
    "minecraft:unpowered_repeater",
    "minecraft:powered_repeater",
    "minecraft:unpowered_comparator",
    "minecraft:powered_comparator",
    "minecraft:redstone_wire",
    "minecraft:trapped_chest",
    "minecraft:lectern",
    "minecraft:sculk_sensor",
    "minecraft:calibrated_sculk_sensor",
    "minecraft:lightning_rod",
    "minecraft:exposed_lightning_rod",
    "minecraft:weathered_lightning_rod",
    "minecraft:oxidized_lightning_rod",
    "minecraft:waxed_lightning_rod",
    "minecraft:waxed_exposed_lightning_rod",
    "minecraft:waxed_weathered_lightning_rod",
    "minecraft:waxed_oxidized_lightning_rod",
    "minecraft:wither_rose",
    "minecraft:sweet_berry_bush",
    "minecraft:cactus",
    "minecraft:powder_snow",
    FIRE,
    "minecraft:soul_fire",
    "minecraft:lava",
    "minecraft:flowing_lava",
    "minecraft:magma",
    "minecraft:campfire",
    "minecraft:soul_campfire",
])

# randomDisplayTick 的模拟 (用户选定方块实体 tick): 每 tick 触发概率按原版 667 次 / 32 格立方取样估算; 祭坛, 雕纹黑石共用
RANDOM_DISPLAY_CHANCE = 667.0 / 32768.0

# 各维度最低建筑高度 (findGroundBelow 的 bottomY), 其他维度按 0
MIN_BUILD_HEIGHT = {0: -64, 1: 0, 2: 0}
# 各维度建筑高度上限 (不含)
MAX_BUILD_HEIGHT = {0: 320, 1: 128, 2: 256}

# IsSolidBlock (Java isSolidBlock): 碰撞外接盒为整格, 再排除 Java 设了 solidBlock(Blocks::never) 的常见整格方块
# shortcut: 只列玻璃, 树叶, 冰, 红石块, 侦测器, 信标 (按原版设置回忆, 未逐个核对 1.21.1 源码), 发现遗漏再补
NOT_SOLID_BLOCK = frozenset([
    "minecraft:glass",
    "minecraft:tinted_glass",
    "minecraft:ice",
    "minecraft:frosted_ice",
    "minecraft:redstone_block",
    "minecraft:observer",
    "minecraft:beacon",
])
NOT_SOLID_BLOCK_SUFFIXES = ("stained_glass", "leaves", "leaves_flowered")

# IsUnbreakable: Java 硬度 < 0 的方块 (strength(-1)); light 对应 light_block_0..15, moving_piston 对应 moving_block;
# 另加基岩独有的同类管理方块, 以及原作 copy(BEDROCK) / copy(END_PORTAL_FRAME) 的模组方块
UNBREAKABLE = frozenset([
    "minecraft:bedrock",
    "minecraft:barrier",
    "minecraft:end_portal",
    "minecraft:end_portal_frame",
    "minecraft:end_gateway",
    "minecraft:portal",
    "minecraft:command_block",
    "minecraft:repeating_command_block",
    "minecraft:chain_command_block",
    "minecraft:structure_block",
    "minecraft:jigsaw",
    "minecraft:moving_block",
    "minecraft:invisible_bedrock",
    "minecraft:border_block",
    "minecraft:allow",
    "minecraft:deny",
    "moon:obsidilith_end_frame",
    "moon:sealed_blackstone",
    "moon:chiseled_stone_altar",
    "moon:void_blossom_block",
] + _LIGHT_BLOCKS)

# ---------- 多段功能方块: 镇压之杖 (P41), 爆裂激化器 (P42) ----------

MOB_WARD = "moon:mob_ward"
MONOLITH = "moon:monolith_block"
PART_STATE = "moon:part"
FACING_STATE = "moon:facing"
# 自下而上的各段 (TripleBlockPart / DoubleBlockHalf); 方块 JSON 里状态的第一个值同为底段 (默认状态)
MULTI_BLOCK_PARTS = {MOB_WARD: ("bottom", "middle", "top"), MONOLITH: ("lower", "upper")}
# MonolithBlock.getPlacementState 写死 y < 255, 不随维度高度
MULTI_BLOCK_MAX_BASE_Y = {MONOLITH: 255}
# ChunkCacheBlockEntity 的判定: 三轴距离都 < 64 (原作遍历周围 9x9 区块, 与此等价)
BLOCK_CACHE_RANGE = 64
# 杖顶粒子: randomDisplayTick 里再 nextInt(3) == 0
MOB_WARD_TOP = "top"
MOB_WARD_PARTICLE_ODDS = 3
MOB_WARD_DISPLAY_EVENT = "mob_ward_display"
# 镇压之杖不拦的自然生成: Java 幻翼由 PhantomSpawner 生成, 不经 SpawnHelper.canSpawn (基岩同样上报 ServerSpawnMobEvent, 实测)
MOB_WARD_IGNORED_SPAWNS = frozenset(("minecraft:phantom",))
MOB_WARD_PARTICLE = "soul_flame_mob_ward"

# MonolithBlock.getExplosionPower: 范围内有激化器时威力 x 1.3, 不叠加
MONOLITH_POWER_SCALE = 1.3
# 原版爆炸的来源实体 -> (基岩威力, 是否起火, 是否破坏方块受 mobGriefing 控制); 认不出来源的爆炸 (床, 重生锚, 风弹等) 不放大
VANILLA_EXPLOSIONS = {
    "minecraft:tnt": (4.0, False, False),
    # 未核实: Java 为 4 + 随速度增加的随机量, 按基岩固定 4
    "minecraft:tnt_minecart": (4.0, False, False),
    "minecraft:creeper": (3.0, False, True),
    # 基岩末影水晶爆炸不起火 (实测, 同 Java)
    "minecraft:ender_crystal": (6.0, False, False),
    "minecraft:fireball": (1.0, True, True),
    "minecraft:wither_skull": (1.0, False, True),
    "minecraft:wither_skull_dangerous": (1.0, False, True),
    # 未核实: 凋灵生成时的爆炸
    "minecraft:wither": (7.0, False, True),
}
CREEPER = "minecraft:creeper"
CHARGED_CREEPER_POWER = 6.0
# 原版苦力怕被闪电击中时触发的实体事件; 收到后在实体 ExtraData 记下 (实体事件不能查询)
CREEPER_CHARGE_EVENT = "minecraft:become_charged"
CHARGED_CREEPER_KEY = "moon_charged"
# ExplosionServerEvent 的 sourceId 为 None 时 (TNT, 苦力怕), 在爆炸点这个距离内找最近的来源实体 (TNT 爆炸点比脚底高 0.06)
EXPLOSION_SOURCE_RADIUS = 2.0

# ---------- 升腾台座 (P43) ----------

LEVITATION = "moon:levitation_block"
LEVITATION_RADIUS_KEY = "general.tableOfElevationRadius"
# LevitationBlockEntity.tickFlight: 只查以玩家所在区块为中心 5x5 区块里的台座
LEVITATION_CHUNK_RANGE = 2
# getAffectingBox 的 y 上界为 Java world.height (维度总高度, 不是建筑上限); 下界为 MIN_BUILD_HEIGHT
LEVITATION_MAX_Y = {0: 384, 1: 256, 2: 256}
LEVITATION_DEFAULT_MAX_Y = 256
LEVITATION_PARTICLE = "line_levitation_block"
