# -*- coding: utf-8 -*-
"""服务端特效通道: 事件 (原作自定义网络包), 状态字节 (原作 sendEntityStatus), 声音, 服务端粒子; 只发给附近的同维度玩家."""
from ..QuModLibs.Server import *
from ..Config import Fx as Config
from . import MathLogic, WorldServer

_CLIENT_EVENT = "Script_Common.FxClient.FxDispatchEvent"
_CLIENT_STATUS = "Script_Common.FxClient.FxDispatchStatus"
_CLIENT_PARTICLE = "Script_Common.FxClient.FxSpawnParticle"
_CLIENT_PARTICLES = "Script_Common.FxClient.FxSpawnParticles"

_commandComp = compFactory.CreateCommand(levelId)


def GetPlayersInRange(pos, dim, radius):
    """
    :param tuple pos: 位置
    :param int dim: 维度
    :param float radius: 半径
    :return: 同维度且与 pos 距离严格小于 radius 的玩家 id 列表 (按脚底位置)
    """
    radiusSq = radius * radius
    players = []
    for playerId in WorldServer.GetPlayersInDimension(dim):
        playerPos = compFactory.CreatePos(playerId).GetFootPos()
        if playerPos is not None and MathLogic.VecDistanceSq(pos, playerPos) < radiusSq:
            players.append(playerId)
    return players


def Send(event, pos, dim, args=(), radius=Config.DEFAULT_RADIUS):
    """把事件发给附近玩家的客户端, 由 FxClient.RegisterHandler 注册的函数处理; 范围内没人时不发.

    :param str event: 事件名 (见 Config/Fx.py)
    :param tuple pos: 事件位置
    :param int dim: 维度
    :param tuple args: 传给客户端处理函数的参数, 需可网络序列化 (tuple 到客户端会变成 list)
    :param float radius: 下发半径
    """
    players = GetPlayersInRange(pos, dim, radius)
    if players:
        MultiClientsCall(players, _CLIENT_EVENT, event, args)


def SendEntityStatus(entityId, identifier, status):
    """以实体位置和维度下发状态字节 (原作 world.sendEntityStatus), 由 FxClient.RegisterStatusHandler 注册的函数处理.

    :param str entityId: 实体 id
    :param str identifier: 实体类型 (客户端按它分发)
    :param int status: 状态字节 (见 Config/Fx.py)
    """
    pos = compFactory.CreatePos(entityId).GetFootPos()
    if pos is None:
        return
    dim = compFactory.CreateDimension(entityId).GetEntityDimensionId()
    players = GetPlayersInRange(pos, dim, Config.DEFAULT_RADIUS)
    if players:
        MultiClientsCall(players, _CLIENT_STATUS, identifier, entityId, status)


def PlaySoundInRange(pos, dim, event, volume=1.0, pitch=None, soundRange=None):
    """只给范围内玩家播放声音 (ModUtils.kt ServerWorld.playSound): 对每个玩家以其为执行者执行 /playsound.

    :param tuple pos: 声源位置
    :param int dim: 维度
    :param str event: 声音事件 (如 "moon.obsidilith_burst")
    :param float volume: 音量; > 1 时只扩大可听范围
    :param float|None pitch: 音高, 默认 MathLogic.RandomPitch()
    :param float|None soundRange: 下发范围, 默认 volume > 1 时 16 * volume, 否则 16
    """
    if pitch is None:
        pitch = MathLogic.RandomPitch()
    if soundRange is None:
        soundRange = 16.0 * volume if volume > 1 else 16.0
    command = "/playsound %s @s %.3f %.3f %.3f %.3f %.3f" % (event, pos[0], pos[1], pos[2], volume, pitch)
    for playerId in GetPlayersInRange(pos, dim, soundRange):
        _commandComp.SetCommand(command, playerId)


def SpawnParticle(name, pos, dim, velOrOffset=MathLogic.ZERO, count=0, speed=0.0):
    """服务端粒子 (ModUtils.kt ServerWorld.spawnParticle), 发给 32 格内玩家, 客户端用 FxClient.SpawnParticle 生成.

    :param str name: 原作粒子名或完整 id
    :param tuple pos: 位置
    :param int dim: 维度
    :param tuple velOrOffset: count = 0 时为速度方向, 否则为各轴高斯散布幅度
    :param int count: 0 时生成 1 个, 速度 = velOrOffset * speed; > 0 时生成 count 个, 位置 = pos + 高斯 * velOrOffset, 速度 = 高斯 * speed
    :param float speed: 速度系数
    """
    players = GetPlayersInRange(pos, dim, Config.PARTICLE_RADIUS)
    if players:
        MultiClientsCall(players, _CLIENT_PARTICLE, name, pos, velOrOffset, count, speed)


def SpawnParticles(name, positions, dim):
    """一批静止的服务端粒子 (多次 SpawnParticle, count = 0, 速度为 0) 合成一条消息下发.

    发给可能离某个粒子 32 格内的玩家, 客户端只生成离本地玩家 32 格内的粒子 (同原作逐个判定).

    :param str name: 原作粒子名或完整 id
    :param list positions: 位置列表
    :param int dim: 维度
    """
    players = _PlayersNearAny(positions, dim)
    if players:
        MultiClientsCall(players, _CLIENT_PARTICLES, name, [c for pos in positions for c in pos])


def SendPositions(event, positions, dim):
    """一批位置合成一条事件下发, 收件人同 SpawnParticles; 客户端处理函数收到展平的 x, y, z 序列,
    用 FxClient.NearbyPositions 只取离本地玩家 32 格内的.

    :param str event: 事件名 (见 Config/Fx.py)
    :param list positions: 位置列表; 为空时不发
    :param int dim: 维度
    """
    players = _PlayersNearAny(positions, dim)
    if players:
        MultiClientsCall(players, _CLIENT_EVENT, event, ([c for pos in positions for c in pos],))


def _PlayersNearAny(positions, dim):
    """可能离某个位置 32 格内的玩家 (按包围盒外接球粗筛)."""
    if not positions:
        return []
    xs, ys, zs = zip(*positions)
    low = (min(xs), min(ys), min(zs))
    high = (max(xs), max(ys), max(zs))
    center = MathLogic.VecMul(MathLogic.VecAdd(low, high), 0.5)
    spread = MathLogic.VecLength(MathLogic.VecSub(high, center))
    return GetPlayersInRange(center, dim, Config.PARTICLE_RADIUS + spread)
