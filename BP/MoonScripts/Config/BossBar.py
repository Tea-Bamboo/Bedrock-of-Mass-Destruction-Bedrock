# -*- coding: utf-8 -*-
"""Boss 血条样式 (原作 ServerBossBar 的颜色与样式, BossBarHudMixin 的节点贴图)."""

# Java BossBar.Color 的血条主色 (0~1), 着色在基岩原版白色血条贴图上
BLUE = (0.0, 183 / 255.0, 236 / 255.0)
PURPLE = (123 / 255.0, 0.0, 236 / 255.0)
RED = (236 / 255.0, 53 / 255.0, 0.0)
GREEN = (29 / 255.0, 236 / 255.0, 0.0)

_DIVIDERS = "textures/ui/moon/%s_boss_bar_dividers"

# 实体名 lang 键 -> 样式. 血条上显示的名字等于该键的译文时才换皮 (起了自定义名则保留原版血条, 同原作)
#   color: 血条颜色
#   dividers: 25 / 50 / 75% 节点贴图 (第一行已通过, 第二行未到达), None 为不画节点
#   notched: 是否叠六等分刻度 (原作 NOTCHED_6)
STYLES = {
    "entity.moon:lich.name": {"color": BLUE, "dividers": _DIVIDERS % "lich", "notched": False},
    "entity.moon:obsidilith.name": {"color": PURPLE, "dividers": _DIVIDERS % "obsidilith", "notched": False},
    "entity.moon:void_blossom.name": {"color": GREEN, "dividers": _DIVIDERS % "void_blossom", "notched": False},
    "entity.moon:gauntlet.name": {"color": RED, "dividers": None, "notched": True},
}
