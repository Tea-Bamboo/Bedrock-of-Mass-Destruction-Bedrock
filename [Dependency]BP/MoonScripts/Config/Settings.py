# -*- coding: utf-8 -*-
"""世界配置项 (原作 ModConfig, 顺序即设置页展示顺序).

每项字段:
    key: 点号路径, 首段为分类, 末段为原作字段名
    category: 分类键, 见 CATEGORIES
    type: "bool" / "int" / "float" / "list" (字符串列表)
    default: 原作默认值
    min, max: 仅 int / float 项; None 为无界, 边界值本身合法
    minExclusive: 可选, 为 True 时下限本身不合法 (须 > min)
设置页文字在 zh_CN.lang: 分类 moon.settings.category.<分类键>, 分组 moon.settings.group.<键前缀>,
配置项 moon.settings.option.<key> (取原作 text.autoconfig.* 文案).
"""

# 分类键, 按展示顺序 (设置页导航按钮 nav_<键> 见 RP/ui/moon/settings.json)
CATEGORIES = ("general", "lich", "obsidilith", "gauntlet", "voidBlossom")

# 子分组的键前缀
GROUPS = ("lich.missile", "lich.comet", "lich.summonMechanic")

# 设置页用滑条的数值项, 其余数值项用输入框
SLIDER_KEYS = ("general.tableOfElevationRadius", "lich.missile.statusEffectPotency")

# Boss 属性类: 下一次生成 Boss 时生效
BOSS_ATTRIBUTE_KEYS = (
    "lich.health", "lich.missile.damage",
    "obsidilith.health", "obsidilith.armor", "obsidilith.attack",
    "gauntlet.health", "gauntlet.armor", "gauntlet.attack",
    "voidBlossom.health", "voidBlossom.armor", "voidBlossom.attack",
)

# 实体 id 列表项, 设置页用勾选框列表
ENTITY_LIST_KEY = "lich.summonMechanic.entitiesThatCountToSummonCounter"

ITEMS = (
    {"key": "general.tableOfElevationRadius", "category": "general", "type": "int", "default": 3, "min": 1, "max": 32},

    {"key": "lich.eternalNighttime", "category": "lich", "type": "bool", "default": True},
    {"key": "lich.experienceDrop", "category": "lich", "type": "int", "default": 1500, "min": 0, "max": 10000},
    {"key": "lich.idleHealingPerTick", "category": "lich", "type": "float", "default": 0.2, "min": 0.0, "max": None},
    {"key": "lich.health", "category": "lich", "type": "float", "default": 300.0, "min": 0.0, "max": None, "minExclusive": True},
    {"key": "lich.missile.statusEffectDuration", "category": "lich", "type": "int", "default": 100, "min": 0, "max": 1000},
    {"key": "lich.missile.statusEffectPotency", "category": "lich", "type": "int", "default": 2, "min": 0, "max": 4},
    {"key": "lich.missile.damage", "category": "lich", "type": "float", "default": 9.0, "min": 0.0, "max": None},
    {"key": "lich.comet.explosionStrength", "category": "lich", "type": "float", "default": 4.0, "min": 0.0, "max": None},
    {"key": "lich.summonMechanic.isEnabled", "category": "lich", "type": "bool", "default": True},
    {"key": "lich.summonMechanic.entitiesThatCountToSummonCounter", "category": "lich", "type": "list", "default": [
        "minecraft:zombie",
        "minecraft:skeleton",
        "minecraft:drowned",
        "minecraft:husk",
        "minecraft:phantom",
        "minecraft:skeleton_horse",
        "minecraft:stray",
        "minecraft:wither",
        "minecraft:wither_skeleton",
        "minecraft:zoglin",
        "minecraft:zombie_horse",
        "minecraft:zombie_villager",
        "minecraft:zombie_villager_v2",
        "minecraft:zombie_pigman",
    ]},
    {"key": "lich.summonMechanic.numEntitiesKilledToDropSoulStar", "category": "lich", "type": "int", "default": 50, "min": 1, "max": 1000},

    {"key": "obsidilith.health", "category": "obsidilith", "type": "float", "default": 300.0, "min": 0.0, "max": None, "minExclusive": True},
    {"key": "obsidilith.armor", "category": "obsidilith", "type": "float", "default": 14.0, "min": 0.0, "max": None},
    {"key": "obsidilith.attack", "category": "obsidilith", "type": "float", "default": 16.0, "min": 0.0, "max": None},
    {"key": "obsidilith.idleHealingPerTick", "category": "obsidilith", "type": "float", "default": 0.5, "min": 0.0, "max": None},
    {"key": "obsidilith.experienceDrop", "category": "obsidilith", "type": "int", "default": 1000, "min": 0, "max": 10000},
    {"key": "obsidilith.spawnPillarOnDeath", "category": "obsidilith", "type": "bool", "default": True},
    {"key": "obsidilith.anvilAttackExplosionStrength", "category": "obsidilith", "type": "float", "default": 4.0, "min": 0.0, "max": None},

    {"key": "gauntlet.health", "category": "gauntlet", "type": "float", "default": 250.0, "min": 0.0, "max": None, "minExclusive": True},
    {"key": "gauntlet.armor", "category": "gauntlet", "type": "float", "default": 8.0, "min": 0.0, "max": None},
    {"key": "gauntlet.attack", "category": "gauntlet", "type": "float", "default": 16.0, "min": 0.0, "max": None},
    {"key": "gauntlet.idleHealingPerTick", "category": "gauntlet", "type": "float", "default": 0.5, "min": 0.0, "max": None},
    {"key": "gauntlet.experienceDrop", "category": "gauntlet", "type": "int", "default": 1000, "min": 0, "max": 10000},
    {"key": "gauntlet.spawnAncientDebrisOnDeath", "category": "gauntlet", "type": "bool", "default": True},
    {"key": "gauntlet.energizedPunchExplosionSize", "category": "gauntlet", "type": "float", "default": 4.5, "min": 0.0, "max": None},
    {"key": "gauntlet.normalPunchExplosionMultiplier", "category": "gauntlet", "type": "float", "default": 1.5, "min": 0.0, "max": None},

    {"key": "voidBlossom.health", "category": "voidBlossom", "type": "float", "default": 350.0, "min": 0.0, "max": None, "minExclusive": True},
    {"key": "voidBlossom.armor", "category": "voidBlossom", "type": "float", "default": 4.0, "min": 0.0, "max": None},
    {"key": "voidBlossom.attack", "category": "voidBlossom", "type": "float", "default": 12.0, "min": 0.0, "max": None},
    {"key": "voidBlossom.idleHealingPerTick", "category": "voidBlossom", "type": "float", "default": 0.5, "min": 0.0, "max": None},
    {"key": "voidBlossom.experienceDrop", "category": "voidBlossom", "type": "int", "default": 1000, "min": 0, "max": 10000},
)
