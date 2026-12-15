# -*- coding: utf-8 -*-
"""客户端特效通道: 粒子生成接口 (P03 粒子库, 粒子 JSON 由 .AGENT/tools/build_particles.py 生成),
FxServer 下发的事件 / 状态字节 / 服务端粒子的分发, 客户端世界级调度器."""
import random

from ..QuModLibs.Client import *
from ..Config import Fx as FxConfig
from .. import clientUtil
from . import MathLogic
from .EventLogic import EventScheduler

_RENDER_TICK = "GameRenderTickEvent"
_NO_ROTATION = (0, 0, 0)

_handlers = {}
_statusHandlers = {}
_worldEvents = EventScheduler()
_particleSystem = compFactory.CreateParticleSystem(None)
# RunOverFrames 排到后续渲染帧的任务, 每帧取一个
_frameJobs = []


def SpawnParticle(name, pos, vel=None, **vars):
    """在世界坐标生成一个 moon 粒子 (每次 1 个粒子).

    :param str name: 原作粒子名 (如 "soul_flame") 或完整 id (如 "moon:soul_flame")
    :param tuple pos: 世界坐标
    :param tuple|None vel: 初速度, 单位 格/tick (同原作); None 为静止
    :param vars: 覆盖粒子注册默认值的 Molang 变量 (不带 "variable." 前缀), 不传则用原作注册默认值:
        life_min, life_max: 寿命, 含端点整数 tick 范围
        color0, color1: 起止色 (r, g, b), 按 ageRatio 线性渐变; 也可分量传 color0_r 等
        color_var: 颜色偏移量, 每粒子每通道一次均匀 [-0.5, 0.5] * color_var, 结果夹到 [0, 1]
        scale_rand: 随机基础缩放 0.1~0.2 的倍数 (原作 scale(k)); 用公式缩放时设 0
        scale_a, scale_b, scale_sin: 公式缩放 scale_a + scale_b*t + scale_sin*sin(t*pi), t = ageRatio
            (downsparkle_pillar 预设的 sin 项为 sin(t*pi/2), 见 build_particles.py 的 sin_deg)
        rot_rand: 1 时初始旋转随机 0..359 度; rot_rate: 每 tick 旋转度数, 方向随机正负
    :return: 粒子发射器 id, 失败为 0
    """
    if vel is not None:
        vars["vel"] = vel
    return EmitParticle(name, pos, _VarItems(vars))


def SpawnParticles(name, positions, **vars):
    """同一种粒子, 同一组变量, 在多个位置各生成一个 (批量版 SpawnParticle, 粒子名与变量只转换一次).

    :param str name: 原作粒子名或完整 id
    :param positions: 世界坐标序列
    :param vars: 同 SpawnParticle (不含 vel)
    """
    fullName = _FullName(name)
    items = _VarItems(vars)
    for pos in positions:
        EmitParticle(fullName, pos, items)


def VarItems(**vars):
    """把 SpawnParticle 的变量参数转换成 EmitParticle 用的 [(完整变量名, 值)], 同一组变量多次生成时只转换一次."""
    return _VarItems(vars)


def EmitParticle(name, pos, varItems):
    """生成一个 moon 粒子 (SpawnParticle 的底层): 创建发射器, 逐个设变量, 手动发射.

    :param str name: 原作粒子名或完整 id
    :param tuple pos: 世界坐标
    :param list varItems: VarItems 的返回值
    :return: 粒子发射器 id, 失败为 0
    """
    parId = _particleSystem.Create(_FullName(name), pos, _NO_ROTATION)
    for key, value in varItems:
        _particleSystem.SetVariable(parId, key, value)
    _particleSystem.EmitManually(parId)
    return parId


def SpawnBoundParticle(name, entityId, offset, **vars):
    """生成一个绑在实体根骨骼上的 moon 粒子 (发射器跟随实体; 预设带 emitter_local_space 时粒子也跟随).

    :param str name: 原作粒子名或完整 id
    :param str entityId: 实体 id
    :param tuple offset: 相对根骨骼的偏移 (格)
    :param vars: 同 SpawnParticle
    :return: 粒子发射器 id, 失败为 0. 发射器在 active_time 后失效, 已发射的粒子照常存活并继续跟随实体 (实测)
    """
    parId = _particleSystem.CreateBindEntityNew(_FullName(name), entityId, "", offset, (0, 0, 0))
    if not parId:
        return 0
    for key, value in _VarItems(vars):
        _particleSystem.SetVariable(parId, key, value)
    _particleSystem.EmitManually(parId)
    return parId


def _FullName(name):
    return name if ":" in name else "moon:" + name


def _VarItems(vars):
    items = []
    for key, value in vars.iteritems():
        if isinstance(value, (tuple, list)):
            suffixes = ("_x", "_y", "_z") if key == "vel" else ("_r", "_g", "_b")
            for suffix, component in zip(suffixes, value):
                items.append(("variable." + key + suffix, float(component)))
        else:
            items.append(("variable." + key, float(value)))
    return items


def RegisterHandler(event, func):
    """注册 FxServer.Send 事件的处理函数; 同一事件名再次注册时覆盖旧的 (脚本热重载会重新注册).

    :param str event: 事件名 (见 Config/Fx.py)
    :param func: func(*args), args 为服务端 Send 传入的参数 (tuple 到这里已变成 list)
    """
    _handlers[event] = func


def RegisterStatusHandler(identifier, func):
    """注册某类实体的状态字节处理函数; 同一 identifier 再次注册时覆盖旧的.

    :param str identifier: 实体类型, 如 "moon:obsidilith"
    :param func: func(entityId, status)
    """
    _statusHandlers[identifier] = func


@AllowCall
def FxDispatchEvent(event, args):
    """FxServer.Send 的入口; 没有处理函数的事件忽略."""
    handler = _handlers.get(event)
    if handler is not None:
        handler(*args)


@AllowCall
def FxDispatchStatus(identifier, entityId, status):
    """FxServer.SendEntityStatus 的入口; 没有处理函数的实体类型忽略."""
    handler = _statusHandlers.get(identifier)
    if handler is not None:
        handler(entityId, status)


@AllowCall
def FxSpawnParticle(name, pos, velOrOffset, count, speed):
    """FxServer.SpawnParticle 的入口, 随机部分照搬原版 ClientPlayNetworkHandler.onParticle."""
    if count == 0:
        SpawnParticle(name, pos, MathLogic.VecMul(velOrOffset, speed))
        return
    for _ in xrange(count):
        offset = tuple(random.gauss(0.0, 1.0) * component for component in velOrOffset)
        vel = (random.gauss(0.0, 1.0) * speed, random.gauss(0.0, 1.0) * speed, random.gauss(0.0, 1.0) * speed)
        SpawnParticle(name, MathLogic.VecAdd(pos, offset), vel)


@AllowCall
def FxSpawnParticles(name, coords):
    """FxServer.SpawnParticles 的入口: coords 为展平的 x, y, z 序列, 只生成离本地玩家 32 格内的;
    多于 PARTICLES_PER_FRAME 个时拆到连续几个渲染帧 (RunOverFrames)."""
    positions = NearbyPositions(coords)
    size = FxConfig.PARTICLES_PER_FRAME
    RunOverFrames([lambda chunk=positions[i:i + size]: SpawnParticles(name, chunk)
                   for i in xrange(0, len(positions), size)])


def NearbyPositions(coords):
    """展平的 x, y, z 序列里离本地玩家 32 格内的位置 (同原作服务端粒子逐个判定).

    :param list coords: x, y, z 交替的序列
    :return: list of tuple; 取不到本地玩家位置时为空
    """
    playerPos = compFactory.CreatePos(playerId).GetFootPos()
    if playerPos is None:
        return []
    radiusSq = FxConfig.PARTICLE_RADIUS * FxConfig.PARTICLE_RADIUS
    positions = ((coords[i], coords[i + 1], coords[i + 2]) for i in xrange(0, len(coords), 3))
    return [pos for pos in positions if MathLogic.VecDistanceSq(pos, playerPos) < radiusSq]


def AddWorldEvent(event):
    """加入客户端世界级事件 (原作 WorldEventScheduler 的客户端侧, 不持久化); 队列非空时才挂游戏刻.

    :param event: TimedEvent / Event / EventSeries 等
    """
    _worldEvents.AddEvent(event)
    clientUtil.AddGameTick(_FxWorldGameTick)


def _FxWorldGameTick():
    _worldEvents.UpdateEvents()
    if _worldEvents.IsEmpty():
        clientUtil.RemoveGameTick(_FxWorldGameTick)


def RunOverFrames(jobs):
    """把一批开销大的生成拆到连续几个渲染帧: 第一个任务立即执行, 其余排在之后的渲染帧 (GameRenderTickEvent),
    每帧执行一个, 先排先做.

    :param list jobs: 无参函数
    """
    if not jobs:
        return
    if len(jobs) > 1:
        if not _frameJobs:
            ListenForEvent(_RENDER_TICK, None, _FrameJobTick)
        _frameJobs.extend(jobs[1:])
    jobs[0]()


def _FrameJobTick(_=None):
    job = _frameJobs.pop(0)
    if not _frameJobs:
        UnListenForEvent(_RENDER_TICK, None, _FrameJobTick)
    job()
