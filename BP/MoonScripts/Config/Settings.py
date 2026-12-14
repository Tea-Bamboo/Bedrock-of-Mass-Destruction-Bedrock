# -*- coding: utf-8 -*-
"""世界配置项 (原作 ModConfig, 顺序即设置页展示顺序).

每项字段:
    key: 点号路径, 首段为分类, 末段为原作字段名
    category: 分类键, 见 CATEGORIES
    type: "bool" / "int" / "float" / "list" (字符串列表)
    default: 原作默认值
    min, max: 仅 int / float 项; None 为无界, 边界值本身合法
    minExclusive: 可选, 为 True 时下限本身不合法 (须 > min)
    name: 原作中文名 (text.autoconfig.*)
"""

# 分类 (键, 中文名), 按展示顺序
CATEGORIES = (
    ("general", "通用"),
    ("lich", "巫妖"),
    ("obsidilith", "黑曜巨石柱"),
    ("gauntlet", "下界铁掌"),
    ("voidBlossom", "虚空之花"),
)

# 子分组 (键前缀, 中文名)
GROUPS = (
    ("lich.missile", "霜星"),
    ("lich.comet", "坠星"),
    ("lich.summonMechanic", "灵魂之星掉落"),
)

ITEMS = (
    {"key": "general.tableOfElevationRadius", "category": "general", "type": "int", "default": 3, "min": 1, "max": 32, "name": "升腾台座的生效范围"},

    {"key": "lich.eternalNighttime", "category": "lich", "type": "bool", "default": True, "name": "开启永夜"},
    {"key": "lich.experienceDrop", "category": "lich", "type": "int", "default": 1500, "min": 0, "max": 10000, "name": "经验掉落量"},
    {"key": "lich.idleHealingPerTick", "category": "lich", "type": "float", "default": 0.2, "min": 0.0, "max": None, "name": "脱战状态每刻的自愈量"},
    {"key": "lich.health", "category": "lich", "type": "float", "default": 300.0, "min": 0.0, "max": None, "minExclusive": True, "name": "生命值"},
    {"key": "lich.missile.statusEffectDuration", "category": "lich", "type": "int", "default": 100, "min": 0, "max": 1000, "name": "状态效果持续时间"},
    {"key": "lich.missile.statusEffectPotency", "category": "lich", "type": "int", "default": 2, "min": 0, "max": 4, "name": "状态效果强度"},
    {"key": "lich.missile.damage", "category": "lich", "type": "float", "default": 9.0, "min": 0.0, "max": None, "name": "攻击力"},
    {"key": "lich.comet.explosionStrength", "category": "lich", "type": "float", "default": 4.0, "min": 0.0, "max": None, "name": "爆炸强度"},
    {"key": "lich.summonMechanic.isEnabled", "category": "lich", "type": "bool", "default": True, "name": "启用"},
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
    ], "name": "可掉落的生物"},
    {"key": "lich.summonMechanic.numEntitiesKilledToDropSoulStar", "category": "lich", "type": "int", "default": 50, "min": 1, "max": 1000, "name": "每颗掉落所需的击杀数"},

    {"key": "obsidilith.health", "category": "obsidilith", "type": "float", "default": 300.0, "min": 0.0, "max": None, "minExclusive": True, "name": "生命值"},
    {"key": "obsidilith.armor", "category": "obsidilith", "type": "float", "default": 14.0, "min": 0.0, "max": None, "name": "护甲值"},
    {"key": "obsidilith.attack", "category": "obsidilith", "type": "float", "default": 16.0, "min": 0.0, "max": None, "name": "攻击力"},
    {"key": "obsidilith.idleHealingPerTick", "category": "obsidilith", "type": "float", "default": 0.5, "min": 0.0, "max": None, "name": "脱战状态每刻的自愈量"},
    {"key": "obsidilith.experienceDrop", "category": "obsidilith", "type": "int", "default": 1000, "min": 0, "max": 10000, "name": "经验掉落量"},
    {"key": "obsidilith.spawnPillarOnDeath", "category": "obsidilith", "type": "bool", "default": True, "name": "死亡生成柱体"},
    {"key": "obsidilith.anvilAttackExplosionStrength", "category": "obsidilith", "type": "float", "default": 4.0, "min": 0.0, "max": None, "name": "铁砧攻击爆炸强度"},

    {"key": "gauntlet.health", "category": "gauntlet", "type": "float", "default": 250.0, "min": 0.0, "max": None, "minExclusive": True, "name": "生命值"},
    {"key": "gauntlet.armor", "category": "gauntlet", "type": "float", "default": 8.0, "min": 0.0, "max": None, "name": "护甲值"},
    {"key": "gauntlet.attack", "category": "gauntlet", "type": "float", "default": 16.0, "min": 0.0, "max": None, "name": "攻击力"},
    {"key": "gauntlet.idleHealingPerTick", "category": "gauntlet", "type": "float", "default": 0.5, "min": 0.0, "max": None, "name": "脱战状态每刻的自愈量"},
    {"key": "gauntlet.experienceDrop", "category": "gauntlet", "type": "int", "default": 1000, "min": 0, "max": 10000, "name": "经验掉落量"},
    {"key": "gauntlet.spawnAncientDebrisOnDeath", "category": "gauntlet", "type": "bool", "default": True, "name": "死亡后生成下界残骸"},
    {"key": "gauntlet.energizedPunchExplosionSize", "category": "gauntlet", "type": "float", "default": 4.5, "min": 0.0, "max": None, "name": "充能攻击爆炸强度"},
    {"key": "gauntlet.normalPunchExplosionMultiplier", "category": "gauntlet", "type": "float", "default": 1.5, "min": 0.0, "max": None, "name": "普通攻击爆炸倍率"},

    {"key": "voidBlossom.health", "category": "voidBlossom", "type": "float", "default": 350.0, "min": 0.0, "max": None, "minExclusive": True, "name": "生命值"},
    {"key": "voidBlossom.armor", "category": "voidBlossom", "type": "float", "default": 4.0, "min": 0.0, "max": None, "name": "护甲值"},
    {"key": "voidBlossom.attack", "category": "voidBlossom", "type": "float", "default": 12.0, "min": 0.0, "max": None, "name": "攻击力"},
    {"key": "voidBlossom.idleHealingPerTick", "category": "voidBlossom", "type": "float", "default": 0.5, "min": 0.0, "max": None, "name": "脱战状态下每刻的生命值回复量"},
    {"key": "voidBlossom.experienceDrop", "category": "voidBlossom", "type": "int", "default": 1000, "min": 0, "max": 10000, "name": "经验掉落量"},
)
