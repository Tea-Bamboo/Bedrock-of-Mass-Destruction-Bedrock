# -*- coding: utf-8 -*-
"""结构生成参数 (原作 worldgen/structure, structure_set, template_pool), 供 Script_Worldgen 使用."""

OBSIDILITH_ARENA = "obsidilith_arena"
GAUNTLET_ARENA = "gauntlet_arena"
LICH_TOWER = "lich_tower"
VOID_BLOSSOM = "void_blossom"

_OVERWORLD = 0
_NETHER = 1
_END = 2

# 每种结构:
#   dim: 维度; spacing / separation / salt: random_spread 放置参数 (区块)
#   startHeight: 拼图 start_height (absolute); projectToSurface: 是否加上地表高度 (WORLD_SURFACE_WG 的首个空位)
#   biomes: 允许的基岩群系名 (None 为不限); outerEndOnly: 只在末地外岛 (原作 in_end 四个群系, 不含主岛)
#   start: 起始结构 (结构名, 尺寸, 拼图方块坐标); top: 接在起始结构拼图方块上方的结构 (rollable 随机旋转)
#   caverns: 虚空之花洞窟的离线变体 (结构名列表, 共用尺寸, 原点偏移, 原作结构包围盒); 有它时不用 start / startHeight
STRUCTURES = {
    OBSIDILITH_ARENA: {
        "dim": _END, "spacing": 64, "separation": 32, "salt": 499672,
        "startHeight": 90, "projectToSurface": False, "biomes": None, "outerEndOnly": True,
        "start": {"name": "moon:obsidilith_arena", "size": (33, 47, 33)},
    },
    GAUNTLET_ARENA: {
        "dim": _NETHER, "spacing": 32, "separation": 16, "salt": 499672,
        "startHeight": 15, "projectToSurface": False, "biomes": None, "outerEndOnly": False,
        "start": {"name": "moon:gauntlet_arena", "size": (47, 26, 47)},
    },
    LICH_TOWER: {
        "dim": _OVERWORLD, "spacing": 100, "separation": 50, "salt": 1230784,
        "startHeight": -8, "projectToSurface": True, "outerEndOnly": False,
        # Java collections/cold 的 7 个群系, 另含 Java 1.18 已并入它们的基岩旧变种
        "biomes": frozenset([
            "cold_taiga", "cold_taiga_hills", "cold_taiga_mutated",  # snowy_taiga
            "ice_plains", "ice_mountains",  # snowy_plains
            "snowy_slopes",
            "ice_plains_spikes",  # ice_spikes
            "frozen_peaks",
            "cold_beach",  # snowy_beach
            "frozen_ocean", "legacy_frozen_ocean",
        ]),
        "start": {"name": "moon:lich_tower_bottom", "size": (30, 48, 30), "jigsaw": (16, 47, 14)},
        "top": {"name": "moon:lich_tower_top", "size": (30, 31, 30), "jigsaw": (16, 0, 14)},
    },
    VOID_BLOSSOM: {
        "dim": _OVERWORLD, "spacing": 64, "separation": 24, "salt": 574839,
        "projectToSurface": False, "outerEndOnly": False,
        # Java #has_structure/void_blossom (1.21.1 的 is_ocean / is_river / is_beach / is_mountain / is_hill / is_taiga /
        # is_jungle / is_forest 加 14 个单列群系) 的基岩对应, 另含 Java 1.18 已并入它们的旧变种; 即主世界除恶地与深暗之域外全部.
        # pale_garden 是 Java 1.21.4 的 is_forest, 原作 1.21.1 没有, 按森林算
        "biomes": frozenset([
            "ocean", "deep_ocean", "frozen_ocean", "legacy_frozen_ocean", "deep_frozen_ocean", "cold_ocean",
            "deep_cold_ocean", "lukewarm_ocean", "deep_lukewarm_ocean", "warm_ocean", "deep_warm_ocean",
            "river", "frozen_river",
            "beach", "cold_beach",
            "meadow", "frozen_peaks", "jagged_peaks", "stony_peaks", "snowy_slopes", "cherry_grove",
            "extreme_hills", "extreme_hills_edge", "extreme_hills_plus_trees", "extreme_hills_mutated",
            "extreme_hills_plus_trees_mutated",
            "taiga", "taiga_hills", "taiga_mutated", "cold_taiga", "cold_taiga_hills", "cold_taiga_mutated",
            "mega_taiga", "mega_taiga_hills", "redwood_taiga_mutated", "redwood_taiga_hills_mutated",
            "jungle", "jungle_hills", "jungle_mutated", "jungle_edge", "jungle_edge_mutated",
            "bamboo_jungle", "bamboo_jungle_hills",
            "forest", "forest_hills", "flower_forest", "birch_forest", "birch_forest_hills", "birch_forest_mutated",
            "birch_forest_hills_mutated", "roofed_forest", "roofed_forest_mutated", "grove", "pale_garden",
            "stone_beach",  # stony_shore
            "mushroom_island", "mushroom_island_shore",  # mushroom_fields
            "ice_plains_spikes",  # ice_spikes
            "savanna_mutated", "savanna_plateau_mutated",  # windswept_savanna
            "desert", "desert_hills", "desert_mutated",
            "savanna", "savanna_plateau",
            "ice_plains", "ice_mountains",  # snowy_plains
            "plains", "sunflower_plains",
            "swampland", "swampland_mutated", "mangrove_swamp",
            "dripstone_caves", "lush_caves",
        ]),
        # P16 离线生成的洞窟变体 (.AGENT/tools/gen_void_blossom_cavern.py), 共用尺寸与原点, 不旋转;
        # 原点 = (起点区块角 x + origin[0], origin[1], 起点区块角 z + origin[2])
        # box: 原作结构包围盒 BlockBox(起点区块角 x, 35 + 维度最低 y, z).expand(32), x / z 相对起点区块角, y 为绝对值;
        # 登记, 禁刷, 硫磺花蜜都按它判定
        "caverns": {
            "names": ("moon:void_blossom_cavern_1", "moon:void_blossom_cavern_2", "moon:void_blossom_cavern_3",
                      "moon:void_blossom_cavern_4", "moon:void_blossom_cavern_5", "moon:void_blossom_cavern_6",
                      "moon:void_blossom_cavern_7", "moon:void_blossom_cavern_8"),
            "size": (64, 24, 63), "origin": (-27, -60, -27),
            "box": (-32, -61, -32, 32, 3, 32),
        },
    },
}

# Java TheEndBiomeSource: 区块坐标平方和 <= 4096 为主岛 the_end
END_MAIN_ISLAND_CHUNK_DIST_SQ = 4096

# 结构占地离起点区块不超过的区块数 (最大 47 格加旋转, 3 个区块), 用来判断新区块属于哪些区域的结构
FOOTPRINT_REACH_CHUNKS = 4

# shortcut: 原作半径 100 / 50 环可达上万个区域, 每查一个新区域的群系约 1 ms; 一次定位最多查这么多个, 超出视为找不到.
# 附近一直没有对应群系的种子才会触及; 要放宽时调大. 灵魂之星用完后不算找不到, 之后逐刻续查 (Lich.LOCATE_TICK_EVALUATIONS)
LOCATE_MAX_EVALUATIONS = 256

# ---------- 近似 WORLD_SURFACE_WG (巫妖塔贴地) ----------

# 自最高方块向下跳过的装饰方块 (另跳过无碰撞的非液体方块, 即花草等)
SURFACE_SKIP_SUFFIXES = ("_leaves", "_log", "_wood")
SURFACE_SKIP = frozenset(["minecraft:snow_layer", "minecraft:vine"])
# 冰刺与冰山是特征, 只在所在群系里跳过 (冰封山峰的浮冰, 冰刺之地的雪块是地表)
_ICEBERG_BLOCKS = frozenset(["minecraft:packed_ice", "minecraft:blue_ice", "minecraft:snow"])
ICE_FEATURE_BLOCKS = {
    "ice_plains_spikes": frozenset(["minecraft:packed_ice"]),
    "frozen_ocean": _ICEBERG_BLOCKS,
    "legacy_frozen_ocean": _ICEBERG_BLOCKS,
}
# 冰山会伸到水下; 在这些群系里跳到海面以下时取海面 (Java WG 的海洋地表即最高的水)
ICEBERG_BIOMES = frozenset(["frozen_ocean", "legacy_frozen_ocean"])
SEA_SURFACE_Y = 62

# ---------- 结构包围盒内禁止自然生成 ----------

# Java 1.21.1 MobCategory.MONSTER 的基岩 id; 去掉不经 NaturalSpawner 生成的幻翼 (失眠), 掠夺者 (巡逻队),
# 恼鬼 (唤魔者召唤), 凋灵 (方块组合召唤), 末影龙. Java 的巨人, 幻术师基岩没有
NO_SPAWN_MONSTERS = frozenset([
    "minecraft:blaze", "minecraft:bogged", "minecraft:breeze", "minecraft:cave_spider", "minecraft:creeper",
    "minecraft:drowned", "minecraft:elder_guardian", "minecraft:enderman",
    "minecraft:endermite", "minecraft:evocation_illager", "minecraft:ghast", "minecraft:guardian",
    "minecraft:hoglin", "minecraft:husk", "minecraft:magma_cube", "minecraft:piglin", "minecraft:piglin_brute",
    "minecraft:ravager", "minecraft:shulker", "minecraft:silverfish", "minecraft:skeleton", "minecraft:slime",
    "minecraft:spider", "minecraft:stray", "minecraft:vindicator", "minecraft:warden", "minecraft:witch",
    "minecraft:wither_skeleton", "minecraft:zoglin", "minecraft:zombie",
    "minecraft:zombie_pigman", "minecraft:zombie_villager", "minecraft:zombie_villager_v2",
])
