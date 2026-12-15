# -*- coding: utf-8 -*-
"""特效通道常量: 下发半径, 原作网络包对应的事件名, 各 Boss 的状态字节 (原作 sendEntityStatus)."""

# 事件与状态字节只发给同维度此半径内的玩家 (原作发给实体 / 位置的追踪者)
DEFAULT_RADIUS = 64.0
# 服务端粒子只发给此半径内的玩家 (ServerWorld.spawnParticles)
PARTICLE_RADIUS = 32.0
# 性能 (P46): 一批服务端粒子 (SpawnParticles) 在客户端每个渲染帧最多生成这么多个, 多出的排到之后的帧 (刺浪第 2, 3 圈预警)
PARTICLES_PER_FRAME = 400

# ---------- 原作 S2C 网络包 -> 事件名 (值为原作包 id) ----------

CHANGE_HITBOX = "change_hitbox"
GAUNTLET_BLINDNESS = "gauntlet_blindness"
VOID_BLOSSOM_SPIKES = "void_blossom_spikes"
VOID_BLOSSOM_HEAL = "void_blossom_heal"
VOID_BLOSSOM_PLACE = "void_blossom_place"
VOID_BLOSSOM_REVIVE = "void_blossom_revive"
OBSIDILITH_REVIVE = "obsidilith_revive"
VOID_LILY_POLLEN = "void_lily_pollen"
CHARGED_ENDER_PEARL_IMPACT = "charged_ender_pearl_impact"
# 原作 Vec3dPacket, 目前只有硫磺花蜜使用
CLIENT_VEC3D = "client_vec3d"
# player_velocity 不设事件: 由服务端 WorldServer.SendVelocity 直接设置玩家运动
# client_test 不移植: 原作开发测试用

# ---------- 状态字节 ----------

# LichActions.kt:25-34; 原作取消攻击时 (LichActions.kt:14) 实际发送的是 GAUNTLET_STOP_ATTACK (6), 不是 LICH_STOP_ATTACK
LICH_STOP_ATTACK = 4
LICH_COMET = 5
LICH_VOLLEY = 6
LICH_MINION = 7
LICH_MINION_RAGE = 8
LICH_TELEPORT = 9
LICH_END_TELEPORT = 10
LICH_VOLLEY_RAGE = 11
LICH_COMET_RAGE = 12
LICH_HP_BELOW_THRESHOLD = 13
# 原版的死亡状态 (onDeath), 客户端据此播死亡蓝火并切回 idle
LICH_DEATH = 3

# GauntletAttacks.kt:35-42
GAUNTLET_PUNCH = 4
GAUNTLET_STOP_PUNCH = 5
GAUNTLET_STOP_ATTACK = 6
GAUNTLET_STOP_POUND = 7
GAUNTLET_LASER = 8
GAUNTLET_LASER_STOP = 9
GAUNTLET_SWIRL_PUNCH = 10
GAUNTLET_BLINDNESS_ATTACK = 11
# 原版的死亡状态 (onDeath), 客户端切 death 动画, 受伤贴图并清掉能量护盾
GAUNTLET_DEATH = 3

# ObsidilithUtils.kt:26-31; 3 是原版的死亡状态
OBSIDILITH_DEATH = 3
OBSIDILITH_BURST = 5
OBSIDILITH_WAVE = 6
OBSIDILITH_SPIKE = 7
OBSIDILITH_ANVIL = 8
OBSIDILITH_PILLAR_DEFENSE = 9

# VoidBlossomAttacks.kt:33-39
VOID_BLOSSOM_SPIKE = 4
VOID_BLOSSOM_SPIKE_WAVE = 5
VOID_BLOSSOM_STOP_ATTACK = 6
VOID_BLOSSOM_SPORE = 7
VOID_BLOSSOM_BLADE = 8
VOID_BLOSSOM_BLOSSOM = 9
VOID_BLOSSOM_SPAWN = 10
# 原版的死亡状态 (onDeath), 客户端据此播死亡烟雾 (ClientDeathEffectHandler.kt)
VOID_BLOSSOM_DEATH = 3
# 原版 ADD_DEATH_PARTICLES, 死亡结束移除实体时发送 (LightBlockRemover.kt:29)
VOID_BLOSSOM_DEATH_PARTICLES = 60

# SporeBallProjectile.kt:47: 孢子球落地
SPORE_BALL_LAND = 5
