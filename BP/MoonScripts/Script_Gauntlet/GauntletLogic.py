# -*- coding: utf-8 -*-
"""下界铁掌的纯逻辑 (不依赖引擎, 可单测): 封印中心, 铁掌出现位置, 封印逐层拆除的时间表, 部件命中盒, 背后爆炸判定,
选招权重, 出拳的冲刺与破坏范围, 能量护盾火花, 激光的瞄准与破坏范围, 致盲选人的范围, 死亡铺的方块, 封印重置的方块."""
import math

from ..Config import Fx as FxConfig
from ..Config import Gauntlet as Config
from ..Script_Common import MathLogic
from ..Script_Worldgen import WorldgenLogic

_FORWARD = (0.0, 0.0, 1.0)


def MoveWeights(healthRatio, history):
    """选招权重 (GauntletMoveLogic.chooseMove), 按原作加入顺序.

    :param float healthRatio: 生命 / 最大生命
    :param list history: 招式历史, 旧到新 (含初始的 0)
    :return: [(权重, 状态字节)]
    """
    last = history[-1]
    laser = 0.0 if last == FxConfig.GAUNTLET_LASER or healthRatio >= Config.LASER_HEALTH_RATIO else Config.LASER_WEIGHT
    swirl = (0.0 if last == FxConfig.GAUNTLET_SWIRL_PUNCH or healthRatio >= Config.SWIRL_PUNCH_HEALTH_RATIO
             else Config.SWIRL_PUNCH_WEIGHT)
    blindness = (0.0 if FxConfig.GAUNTLET_BLINDNESS_ATTACK in history or healthRatio >= Config.BLINDNESS_HEALTH_RATIO
                 else Config.BLINDNESS_WEIGHT)
    return [(Config.PUNCH_WEIGHT, FxConfig.GAUNTLET_PUNCH), (laser, FxConfig.GAUNTLET_LASER),
            (swirl, FxConfig.GAUNTLET_SWIRL_PUNCH), (blindness, FxConfig.GAUNTLET_BLINDNESS_ATTACK)]


def DashTarget(eyePos, aimPos):
    """冲刺目标点: 眼睛 + (瞄准点 - 眼睛) * 1.2."""
    return MathLogic.VecAdd(eyePos, MathLogic.VecMul(MathLogic.VecSub(aimPos, eyePos), Config.DASH_TARGET_SCALE))


def AccelerateTowardsTarget(eyePos, velocity, target, amount):
    """PunchAction.accelerateTowardsTarget 的速度增量: dir = normalize(目标 - 眼睛),
    (dir - (速度 - dir * (速度 . dir))) * amount, 即朝目标加速并抵消垂直于 dir 的速度分量.

    :param tuple eyePos: 眼睛
    :param tuple velocity: 当前速度
    :param tuple target: 冲刺目标点
    :param float amount: 加速量
    :return: tuple
    """
    direction = MathLogic.VecNormalize(MathLogic.VecSub(target, eyePos))
    return MathLogic.VecMul(MathLogic.VecSub(direction, MathLogic.PlaneProject(velocity, direction)), amount)


def PunchBreakBox(pos, look):
    """普通拳破坏方块的盒体 (给 WorldServer.DestroyBlocks): c = floor(脚底 + 视线), 覆盖 c - (1, 1, 1) .. c + (2, 3, 2).

    :param tuple pos: 脚底
    :param tuple look: 视线单位向量
    :return: (minX, minY, minZ, maxX, maxY, maxZ)
    """
    center = [int(math.floor(c)) for c in MathLogic.VecAdd(pos, look)]
    return (tuple(c + d for c, d in zip(center, Config.PUNCH_BREAK_LOW))
            + tuple(c + d for c, d in zip(center, Config.PUNCH_BREAK_HIGH)))


def ImpactBox(pos):
    """撞生物的判定盒: 实体包围盒 (宽 5, 高 4), 脚底居中."""
    half = Config.IMPACT_BOX_SIZE[0] / 2.0
    return (pos[0] - half, pos[1], pos[2] - half, pos[0] + half, pos[1] + Config.IMPACT_BOX_SIZE[1], pos[2] + half)


def EnergyParticle(look, angle):
    """能量护盾火花 (GauntletClientEnergyShieldHandler.spawnParticles): 偏移 = (视线 x Y 轴) 绕视线转 angle 度,
    速度 = 偏移绕视线再转 90 度 * 0.1.

    :param tuple look: 视线单位向量
    :param float angle: 角度 (度)
    :return: (相对眼睛的偏移, 速度)
    """
    offset = MathLogic.RotateVector(MathLogic.VecCross(look, MathLogic.Y_AXIS), look, angle)
    velocity = MathLogic.RotateVector(offset, look, Config.ENERGY_PARTICLE_SPIN)
    return offset, MathLogic.VecMul(velocity, Config.ENERGY_PARTICLE_SPEED)


def LaserAim(history):
    """激光本 tick 的瞄准点 (LaserAction.applyLaser): 历史记满时取最旧的一条 (滞后 7 tick).

    :param BossLogic.HistoricalData history: 目标位置历史, 初始含 (0, 0, 0), 容量 8
    :return: 瞄准点; 还没记满时为 None (本 tick 不发射)
    """
    entries = history.GetAll()
    return entries[0] if len(entries) == history.maxHistory else None


def ExtendLaser(eyePos, targetPos):
    """LaserAction.extendLaser: 眼睛 + normalize(瞄准点 - 眼睛) * 30; 瞄准点与眼睛重合时为眼睛."""
    direction = MathLogic.VecNormalize(MathLogic.VecSub(targetPos, eyePos))
    return MathLogic.VecAdd(eyePos, MathLogic.VecMul(direction, Config.LASER_LENGTH))


def LaserBreakBox(hitPos):
    """命中点 ±0.1 的盒体 (给 WorldServer.DestroyBlocks): 命中面两侧, 贴近棱角时相邻的方块都在内."""
    e = Config.LASER_BREAK_EXPAND
    return tuple(c - e for c in hitPos) + tuple(c + e for c in hitPos)


def LaserChargeParticle(look, angle, velocity):
    """激光蓄力火花 (GauntletClientLaserHandler.handleClientStatus): 偏移 = (视线 x Y 轴) 绕视线转 angle 度.

    :param tuple look: 视线单位向量
    :param float angle: 角度 (度)
    :param tuple velocity: 铁掌速度 (格/tick)
    :return: (相对眼睛的位置 偏移 + 视线 * 0.5, 速度 -normalize(偏移) * 0.07 + 铁掌速度 * 1.2)
    """
    offset = MathLogic.RotateVector(MathLogic.VecCross(look, MathLogic.Y_AXIS), look, angle)
    position = MathLogic.VecAdd(offset, MathLogic.VecMul(look, Config.LASER_CHARGE_FORWARD))
    speed = MathLogic.VecAdd(MathLogic.VecMul(MathLogic.VecNormalize(offset), -Config.LASER_CHARGE_INWARD),
                             MathLogic.VecMul(velocity, Config.LASER_CHARGE_INHERIT))
    return position, speed


def InBlindnessRange(pos, playerPos, scale):
    """致盲选人的范围部分 (BlindnessAction: getPlayers 的盒子与 TargetPredicate 的距离): 玩家脚底在铁掌脚底
    ±64 / ±32 / ±64 的盒内 (Box.contains, 上界不含), 且距离 <= max(64 x 被发现距离系数, 2).

    :param tuple pos: 铁掌脚底
    :param tuple playerPos: 玩家脚底
    :param float scale: 被发现距离系数 (WorldLogic.AttackDistanceScale)
    :return: bool
    """
    for axis in xrange(3):
        if not -Config.BLINDNESS_BOX[axis] <= playerPos[axis] - pos[axis] < Config.BLINDNESS_BOX[axis]:
            return False
    maxDistance = max(Config.BLINDNESS_MAX_DISTANCE * scale, Config.BLINDNESS_MIN_DISTANCE)
    return MathLogic.VecDistanceSq(pos, playerPos) <= maxDistance * maxDistance


def LookDirection(yaw, pitch):
    """视线单位向量 (Entity.rotationVector): 局部 +Z 先绕 X 俯仰, 再绕 Y 轴 -yaw (与部件盒同一坐标系).

    :param float yaw: 偏航 (度)
    :param float pitch: 俯仰 (度, 正值低头)
    :return: tuple
    """
    return MathLogic.MatVec(MathLogic.MatMul(MathLogic.RotationY(-yaw), MathLogic.RotationX(pitch)), _FORWARD)


def PartObbs(hitbox, origin, yaw, pitch):
    """姿态各部件的世界有向盒 (GauntletHitboxes.updatePosition: rootYaw 绕 Y 转 -yaw, rootPitch / rootFist 转实体俯仰,
    手指等子部件带固定倾角). 尺寸为 0 的根部件 (只用来带偏航) 不参与判定, 不返回.

    :param int hitbox: Config.HITBOX_OPEN_HAND / HITBOX_FIST
    :param tuple origin: 实体脚底
    :param float yaw: 偏航 (度)
    :param float pitch: 俯仰 (度)
    :return: list of (部件名, 有向盒)
    """
    parts = [(name, size, offset, parent, MathLogic.RotationX(pitch if fixed is None else fixed), pivot)
             for name, size, offset, parent, fixed, pivot in Config.HITBOX_PARTS[hitbox]]
    return [(name, obb) for name, obb in MathLogic.PartObbs(parts, origin, MathLogic.RotationY(-yaw)) if any(obb[2])]


def ExplosionFromBehind(eyePos, explosionPos, direction):
    """爆炸点在眼睛所在平面的背后 (GauntletHitboxes.shouldDamage): (眼睛 - 爆炸点) · 视线 > 0, 与距离无关.

    :param tuple eyePos: 铁掌眼睛 (脚底 + 1.6)
    :param tuple explosionPos: 爆炸中心
    :param tuple direction: 视线 (LookDirection)
    :return: bool
    """
    return MathLogic.FacingSameDirection(MathLogic.VecSub(eyePos, explosionPos), direction)


def FindSealCenter(brokenPos, isBlackstone):
    """被破坏的雕纹黑石按 E, W, N, S 顺序第一个是雕纹黑石的邻居 (GauntletBlackstoneBlock.onBreak).

    破坏十字中心块时命中东臂, 中心偏东 1 格 (原作缺陷, 保留).

    :param tuple brokenPos: 被破坏的方块坐标
    :param isBlackstone: isBlackstone(方块坐标) -> bool
    :return: 中心方块坐标; 4 个邻居都不是时为 None (不唤醒)
    """
    for offset in Config.SEAL_NEIGHBOR_ORDER:
        pos = MathLogic.VecAdd(brokenPos, offset)
        if isBlackstone(pos):
            return pos
    return None


def SpawnPos(center):
    """铁掌脚底位置 (spawnGauntlet): 中心方块角 + (0.5, -0.5, 0.5)."""
    return MathLogic.VecAdd(center, Config.SPAWN_OFFSET)


def SealLayers(center):
    """封印逐层拆除 (spawnGauntlet): 第 y 层 (y = -1..4) 在 TimedEvent(10 + y * 5) 拆中心 + (x, y, z), x / z = -1..1.

    :param tuple center: 中心方块坐标
    :return: [(延迟, [方块坐标])], 按 y 从低到高; 每层内 x 外层, z 内层
    """
    r = Config.SEAL_HALF_WIDTH
    return [(Config.SEAL_BASE_DELAY + y * Config.SEAL_LAYER_DELAY,
             [(center[0] + x, center[1] + y, center[2] + z) for x in xrange(-r, r + 1) for z in xrange(-r, r + 1)])
            for y in Config.SEAL_LAYERS]


def DebrisBlocks(pos, directions):
    """死亡时铺的方块 (ServerGauntletDeathHandler.createLoot), 按写入顺序, 后写覆盖先写: 第 i 条从 pos 沿 directions[i]
    长 8 - i, 取 2 x 长 个点 (lineCallback, 含两端), floor 成方块; 末端点为远古残骸, 其余为下界岩.

    :param tuple pos: 铁掌脚底
    :param list directions: 每条线的方向 (randVec().normalize(), 可为零向量)
    :return: [(方块坐标, 方块名)]
    """
    blocks = []
    for i, direction in enumerate(directions):
        length = Config.DEBRIS_MAX_LENGTH - i
        points = MathLogic.LinePoints(pos, MathLogic.VecAdd(pos, MathLogic.VecMul(direction, length)), length * 2)
        for j, point in enumerate(points):
            name = Config.DEBRIS_END_BLOCK if j == len(points) - 1 else Config.DEBRIS_LINE_BLOCK
            blocks.append((tuple(int(math.floor(c)) for c in point), name))
    return blocks


def RepairBase(box):
    """封印重置的基点 (GauntletStructureRepair.runeCenter): 包围盒中心下 10 格; 封印中心 (雕纹黑石十字的中心) 在其上一格."""
    x, y, z = WorldgenLogic.BoxCenter(box)
    return x, y - Config.REPAIR_BASE_DOWN, z


def RepairBlocks(base):
    """封印重置的方块 (spawnBlocks), 按写入顺序: base 起 3x3x5 尘封黑石砖, 再把 base 上一格的十字 (中心, 东, 北, 西, 南)
    换成雕纹黑石; 最终 40 格尘封黑石砖, 5 格雕纹黑石.

    :param tuple base: RepairBase 的结果
    :return: [(方块坐标, 方块名)]
    """
    r = Config.REPAIR_HALF_WIDTH
    blocks = [((base[0] + x, base[1] + y, base[2] + z), Config.SEALED_BLACKSTONE)
              for x in xrange(-r, r + 1) for z in xrange(-r, r + 1) for y in xrange(Config.REPAIR_HEIGHT)]
    up = (base[0], base[1] + 1, base[2])
    for offset in ((0, 0, 0), (1, 0, 0), (0, 0, -1), (-1, 0, 0), (0, 0, 1)):
        blocks.append((MathLogic.VecAdd(up, offset), Config.BLACKSTONE))
    return blocks
