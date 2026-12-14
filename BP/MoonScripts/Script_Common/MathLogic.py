# -*- coding: utf-8 -*-
"""向量, 随机, 采样, Bresenham, 盒体与有向盒 / 射线工具 (双端共用, 不依赖引擎; 向量为 (x, y, z) tuple, 盒体为 (minX, minY, minZ, maxX, maxY, maxZ) tuple)."""
import math
import random

Y_AXIS = (0.0, 1.0, 0.0)
ZERO = (0.0, 0.0, 0.0)


def VecAdd(a, b):
    """向量加法.

    :param tuple a: 向量
    :param tuple b: 向量
    :return: a + b
    """
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def VecSub(a, b):
    """向量减法.

    :param tuple a: 向量
    :param tuple b: 向量
    :return: a - b
    """
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def VecMul(v, k):
    """向量数乘.

    :param tuple v: 向量
    :param float k: 标量
    :return: v * k
    """
    return (v[0] * k, v[1] * k, v[2] * k)


def VecDot(a, b):
    """点积.

    :param tuple a: 向量
    :param tuple b: 向量
    :return: float
    """
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def VecCross(a, b):
    """叉积 (同 Vec3d.crossProduct).

    :param tuple a: 向量
    :param tuple b: 向量
    :return: a x b
    """
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def VecLengthSq(v):
    """长度平方.

    :param tuple v: 向量
    :return: float
    """
    return VecDot(v, v)


def VecLength(v):
    """长度.

    :param tuple v: 向量
    :return: float
    """
    return math.sqrt(VecDot(v, v))


def VecDistanceSq(a, b):
    """两点距离平方.

    :param tuple a: 点
    :param tuple b: 点
    :return: float
    """
    return VecLengthSq(VecSub(a, b))


def VecLerp(t, a, b):
    """逐分量线性插值 (MathUtils.kt lerpVec).

    :param float t: 插值系数
    :param tuple a: t = 0 时的向量
    :param tuple b: t = 1 时的向量
    :return: a + t * (b - a)
    """
    return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2]))


def VecNormalize(v):
    """归一化 (同 Vec3d.normalize).

    :param tuple v: 向量
    :return: 单位向量; 长度 < 1e-4 时为零向量
    """
    length = VecLength(v)
    if length < 1e-4:
        return ZERO
    return (v[0] / length, v[1] / length, v[2] / length)


def RotateVector(v, axis, degrees):
    """绕轴旋转, Rodrigues 公式 (VecUtils.kt rotateVector).

    轴会先归一化; 零轴时结果为 v * cos(degrees) (源码公式如此, 0 度时为恒等, 180 度时取反).

    :param tuple v: 被旋转的向量
    :param tuple axis: 旋转轴
    :param float degrees: 角度 (度)
    :return: 旋转后的向量
    """
    theta = math.radians(degrees)
    x, y, z = v
    u, v, w = VecNormalize(axis)
    cos = math.cos(theta)
    sin = math.sin(theta)
    dot = u * x + v * y + w * z
    return (
        u * dot * (1.0 - cos) + x * cos + (-w * y + v * z) * sin,
        v * dot * (1.0 - cos) + y * cos + (w * x - u * z) * sin,
        w * dot * (1.0 - cos) + z * cos + (-v * x + u * y) * sin,
    )


def RotateAroundPos(pos, age, startingRotation, radius, rotationSpeed):
    """绕 pos 在水平面上转动的点 (ModUtils.kt rotateAroundPos): x 轴单位向量绕 Y 轴转 age * rotationSpeed + startingRotation 度, 再乘 radius.

    :param tuple pos: 圆心
    :param int age: 年龄 (tick)
    :param float startingRotation: 起始角度 (度)
    :param float radius: 半径
    :param float rotationSpeed: 每 tick 转过的角度 (度)
    :return: 位置
    """
    offset = RotateVector((1.0, 0.0, 0.0), Y_AXIS, age * rotationSpeed + startingRotation)
    return VecAdd(pos, VecMul(offset, radius))


def PlaneProject(v, planeNormal):
    """投影到法向为 planeNormal 的平面 (VecUtils.kt planeProject, 法向不会被归一化).

    :param tuple v: 向量
    :param tuple planeNormal: 平面法向
    :return: v - planeNormal * (v . planeNormal)
    """
    return VecSub(v, VecMul(planeNormal, VecDot(v, planeNormal)))


def UnsignedAngle(a, b):
    """两向量夹角 (VecUtils.kt unsignedAngle).

    :param tuple a: 向量
    :param tuple b: 向量
    :return: 角度 (度), [0, 180]; 任一为零向量时为 0
    """
    lengths = VecLength(a) * VecLength(b)
    if lengths == 0.0:
        return 0.0
    cos = max(-1.0, min(1.0, VecDot(a, b) / lengths))
    return math.degrees(math.acos(cos))


def WrapDegrees(d):
    """角度折算到 [-180, 180) (同 MathHelper.wrapDegrees).

    :param float d: 角度 (度)
    :return: float
    """
    d = math.fmod(d, 360.0)
    if d >= 180.0:
        d -= 360.0
    if d < -180.0:
        d += 360.0
    return d


def RoundedStep(n, steps, floor=False):
    """取 n 所在的档位 (MathUtils.kt roundedStep).

    :param float n: 数值
    :param list steps: 档位值
    :param bool floor: False 时取升序第一个严格大于 n 的档, 没有则取 steps 最后一项; True 时取降序第一个 <= n 的档, 没有则取 steps 第一项
    :return: float
    """
    if floor:
        candidates = [s for s in sorted(steps, reverse=True) if s <= n]
        return candidates[0] if candidates else steps[0]
    candidates = [s for s in sorted(steps) if s > n]
    return candidates[0] if candidates else steps[-1]


def RatioLerp(time, ratio, maxAge, partialTicks):
    """前 ratio 段保持 0, 其后线性升到 1 (MathUtils.kt ratioLerp).

    :param float time: 当前年龄 (tick)
    :param float ratio: 起始比例, [0, 1)
    :param float maxAge: 总时长 (tick), > 0
    :param float partialTicks: 帧间插值
    :return: float, [0, 1]
    """
    currentTime = max(0.0, min(1.0, (time + partialTicks) / float(maxAge)))
    return max(0.0, currentTime - ratio) / (1.0 - ratio)


def ConsecutiveSum(a, b):
    """a..b 的连续整数和 (MathUtils.kt consecutiveSum).

    :param int a: 首项
    :param int b: 末项
    :return: int
    """
    return int((b - a + 1) * ((a + b) * 0.5))


def AxisOffset(direction, offset):
    """以 direction 为前方的局部坐标偏移 (MathUtils.kt axisOffset).

    :param tuple direction: 前方向
    :param tuple offset: (前, 上, 侧) 偏移, 对应局部 x / y / z
    :return: 世界坐标偏移向量
    """
    forward = VecNormalize(direction)
    side = VecNormalize(VecCross(forward, Y_AXIS))
    up = VecNormalize(VecCross(side, forward))
    return VecAdd(VecAdd(VecMul(forward, offset[0]), VecMul(side, offset[2])), VecMul(up, offset[1]))


def DirectionToYaw(v):
    """方向转偏航 (MathUtils.kt directionToYaw): deg(atan2(z, x)).

    :param tuple v: 方向
    :return: 角度 (度)
    """
    return math.degrees(math.atan2(v[2], v[0]))


def DirectionToPitch(v):
    """方向转俯仰 (MathUtils.kt directionToPitch): deg(-atan2(y, hypot(x, z))).

    :param tuple v: 方向
    :return: 角度 (度)
    """
    return math.degrees(-math.atan2(v[1], math.hypot(v[0], v[2])))


def WithinDistance(a, b, d):
    """两点距离严格小于 d (MathUtils.kt withinDistance).

    :param tuple a: 点
    :param tuple b: 点
    :param float d: 距离, 不能为负
    :return: bool
    """
    if d < 0:
        raise ValueError("Distance cannot be negative")
    return VecDistanceSq(a, b) < d * d


def MovingTowards(center, pos, direction):
    """从 pos 沿 direction 是否在靠近 center (MathUtils.kt movingTowards).

    :param tuple center: 目标点
    :param tuple pos: 当前点
    :param tuple direction: 运动方向
    :return: bool
    """
    return VecDot(direction, VecSub(center, pos)) > 0


def FacingSameDirection(a, b):
    """两方向点积为正 (MathUtils.kt facingSameDirection).

    :param tuple a: 方向
    :param tuple b: 方向
    :return: bool
    """
    return VecDot(a, b) > 0


def ThrowDirection(start, target, gravityCompensation=0.2):
    """投掷方向 (ProjectileThrower.kt): 指向 target, 竖直分量再加 水平距离 * gravityCompensation, 散度 0.
    速度 = 方向 * 力度 (ProjectileEntity.setVelocity).

    :param tuple start: 投射物出生点
    :param tuple target: 目标点
    :param float gravityCompensation: 重力补偿系数, 原作默认 0.2
    :return: 单位向量; start 与 target 重合时为零向量
    """
    dx, dy, dz = VecSub(target, start)
    return VecNormalize((dx, dy + math.hypot(dx, dz) * gravityCompensation, dz))


def LinePoints(start, end, n):
    """start 到 end 的 n 个等距点, 含两端 (MathUtils.kt lineCallback, 点逐个累加步长).

    :param tuple start: 起点
    :param tuple end: 终点
    :param int n: 点数; 1 时只有起点, <= 0 时为空
    :return: list
    """
    step = VecMul(VecSub(end, start), 1.0 / (n - 1)) if n != 1 else ZERO
    points = []
    pos = start
    for _ in xrange(n):
        points.append(pos)
        pos = VecAdd(pos, step)
    return points


def CirclePoints(radius, n, axis):
    """以原点为圆心, 垂直于 axis 的圆上 n 个点 (MathUtils.kt circleCallback / circlePoints).

    :param float radius: 半径
    :param int n: 点数
    :param tuple axis: 圆的法向
    :return: list
    """
    angleStep = math.pi * 2 / n
    axisYaw = DirectionToYaw(axis)
    rotatorAngle = UnsignedAngle(Y_AXIS, axis)
    rotatorAxis = VecCross(Y_AXIS, axis)
    points = []
    for i in xrange(n):
        radians = i * angleStep
        offset = RotateVector(VecMul((math.sin(radians), 0.0, math.cos(radians)), radius), Y_AXIS, -axisYaw)
        points.append(RotateVector(offset, rotatorAxis, rotatorAngle))
    return points


def BuildBlockCircle(r):
    """半径 r 内的整数格点 (MathUtils.kt buildBlockCircle), x 外层 z 内层.

    :param float r: 半径
    :return: list of (x, 0, z) int tuple, 满足 x^2 + z^2 <= r^2
    """
    intRadius = int(r)
    radiusSq = r * r
    points = []
    for x in xrange(-intRadius, intRadius + 1):
        for z in xrange(-intRadius, intRadius + 1):
            if x * x + z * z <= radiusSq:
                points.append((x, 0, z))
    return points


def GetBlocksInLine(start, end):
    """3D Bresenham 连线经过的方块, 含两端 (MathUtils.kt getBlocksInLine), 主轴优先 x, 再 y, 再 z.

    :param tuple start: 起点方块 (int)
    :param tuple end: 终点方块 (int)
    :return: list of (x, y, z) int tuple
    """
    x1, y1, z1 = start
    x2, y2, z2 = end
    points = [(x1, y1, z1)]
    dx = abs(x2 - x1)
    dy = abs(y2 - y1)
    dz = abs(z2 - z1)
    xs = 1 if x2 > x1 else -1
    ys = 1 if y2 > y1 else -1
    zs = 1 if z2 > z1 else -1
    if dx >= dy and dx >= dz:
        p1 = 2 * dy - dx
        p2 = 2 * dz - dx
        while x1 != x2:
            x1 += xs
            if p1 >= 0:
                y1 += ys
                p1 -= 2 * dx
            if p2 >= 0:
                z1 += zs
                p2 -= 2 * dx
            p1 += 2 * dy
            p2 += 2 * dz
            points.append((x1, y1, z1))
    elif dy >= dx and dy >= dz:
        p1 = 2 * dx - dy
        p2 = 2 * dz - dy
        while y1 != y2:
            y1 += ys
            if p1 >= 0:
                x1 += xs
                p1 -= 2 * dy
            if p2 >= 0:
                z1 += zs
                p2 -= 2 * dy
            p1 += 2 * dx
            p2 += 2 * dz
            points.append((x1, y1, z1))
    else:
        p1 = 2 * dy - dz
        p2 = 2 * dx - dz
        while z1 != z2:
            z1 += zs
            if p1 >= 0:
                y1 += ys
                p1 -= 2 * dz
            if p2 >= 0:
                x1 += xs
                p2 -= 2 * dz
            p1 += 2 * dy
            p2 += 2 * dx
            points.append((x1, y1, z1))
    return points


def BoxOffset(box, v):
    """平移盒体 (同 Box.offset).

    :param tuple box: 盒体
    :param tuple v: 平移量
    :return: 盒体
    """
    return (box[0] + v[0], box[1] + v[1], box[2] + v[2], box[3] + v[0], box[4] + v[1], box[5] + v[2])


def BoxCorners(box):
    """盒体 8 个顶点, 顺序同 MathUtils.kt Box.corners().

    :param tuple box: 盒体
    :return: list
    """
    minX, minY, minZ, maxX, maxY, maxZ = box
    return [
        (minX, maxY, minZ), (maxX, maxY, minZ), (minX, maxY, maxZ), (maxX, maxY, maxZ),
        (minX, minY, minZ), (maxX, minY, minZ), (minX, minY, maxZ), (maxX, minY, maxZ),
    ]


def BoxIntersects(a, b):
    """两盒体是否重叠, 表面相接不算 (同 Box.intersects).

    :param tuple a: 盒体
    :param tuple b: 盒体
    :return: bool
    """
    return a[0] < b[3] and a[3] > b[0] and a[1] < b[4] and a[4] > b[1] and a[2] < b[5] and a[5] > b[2]


def WillBoxFit(box, movement, collides):
    """盒体沿 movement 移动途中是否都不碰撞 (MathUtils.kt willBoxFit).

    采样点数 = ceil(|movement| / 平均边长): 0 时不检查直接返回 True, 1 时只检查原位置.

    :param tuple box: 盒体
    :param tuple movement: 位移
    :param collides: collides(box) -> bool
    :return: bool
    """
    averageSideLength = (box[3] - box[0] + box[4] - box[1] + box[5] - box[2]) / 3.0
    points = int(math.ceil(VecLength(movement) / averageSideLength))
    collided = False
    for offset in LinePoints(ZERO, movement, points):
        if collides(BoxOffset(box, offset)):
            collided = True
    return not collided


def SegmentIntersectsBox(start, end, box):
    """线段是否从外部射入盒体 (同原版 Box.raycast 是否命中, 起点在盒内或盒面上不算).

    :param tuple start: 起点
    :param tuple end: 终点
    :param tuple box: 盒体
    :return: bool
    """
    delta = VecSub(end, start)
    for axis in xrange(3):
        d = delta[axis]
        if d > 1e-7:
            plane = box[axis]
        elif d < -1e-7:
            plane = box[axis + 3]
        else:
            continue
        t = (plane - start[axis]) / d
        if not 0.0 < t < 1.0:
            continue
        inside = True
        for other in ((axis + 1) % 3, (axis + 2) % 3):
            value = start[other] + t * delta[other]
            if not box[other] - 1e-7 < value < box[other + 3] + 1e-7:
                inside = False
        if inside:
            return True
    return False


def SegmentHitsBox(start, end, box):
    """线段是否碰到盒体, 起点在盒内也算 (同原版 VoxelShape.raycast).

    :param tuple start: 起点
    :param tuple end: 终点
    :param tuple box: 盒体
    :return: bool
    """
    inside = all(box[axis] < start[axis] < box[axis + 3] for axis in xrange(3))
    return inside or SegmentIntersectsBox(start, end, box)


def SegmentBoxEntry(start, end, box):
    """线段碰到盒体的位置参数 (同原版 VoxelShape.raycast 的命中点): 起点在盒内为 0.0, 从外部射入时为进入面的 t.

    :param tuple start: 起点
    :param tuple end: 终点
    :param tuple box: 盒体
    :return: t, 命中点 = start + (end - start) * t; 碰不到为 None
    """
    if all(box[axis] < start[axis] < box[axis + 3] for axis in xrange(3)):
        return 0.0
    near, far = 0.0, 1.0
    for axis in xrange(3):
        d = end[axis] - start[axis]
        if abs(d) < 1e-9:
            if not box[axis] <= start[axis] <= box[axis + 3]:
                return None
            continue
        t1 = (box[axis] - start[axis]) / d
        t2 = (box[axis + 3] - start[axis]) / d
        near = max(near, min(t1, t2))
        far = min(far, max(t1, t2))
        if near > far:
            return None
    return near if near > 0.0 else None


def RaycastBoxes(start, end, getBox):
    """沿线段逐格 (SegmentVoxels 顺序) 找最先碰到的方块碰撞盒 (world.raycast 的 COLLIDER).

    :param tuple start: 起点
    :param tuple end: 终点
    :param getBox: getBox(方块坐标) -> 碰撞盒或 None
    :return: 命中点; 没碰到为 None
    """
    for cell in SegmentVoxels(start, end):
        box = getBox(cell)
        if box is not None:
            t = SegmentBoxEntry(start, end, box)
            if t is not None:
                return VecLerp(t, start, end)
    return None


def SegmentVoxels(start, end):
    """线段依次经过的方块格, 含起点与终点所在格 (同原版 BlockView.raycast 的遍历顺序).

    :param tuple start: 起点
    :param tuple end: 终点
    :return: list of (x, y, z) int tuple
    """
    cell = [int(math.floor(c)) for c in start]
    voxels = [tuple(cell)]
    step = [0, 0, 0]
    tMax = [float("inf")] * 3
    tDelta = [float("inf")] * 3
    for axis in xrange(3):
        d = end[axis] - start[axis]
        if d > 0:
            step[axis] = 1
            tMax[axis] = (cell[axis] + 1 - start[axis]) / d
            tDelta[axis] = 1.0 / d
        elif d < 0:
            step[axis] = -1
            tMax[axis] = (cell[axis] - start[axis]) / d
            tDelta[axis] = -1.0 / d
    while True:
        axis = tMax.index(min(tMax))
        if tMax[axis] > 1.0:
            return voxels
        cell[axis] += step[axis]
        tMax[axis] += tDelta[axis]
        voxels.append(tuple(cell))


# ---------- 旋转矩阵与有向盒 (OBB) ----------
# 矩阵为 3 行 tuple, 列向量约定 (MatVec(m, v) = m * v); 有向盒为 (center, rotation, halfExtents),
# rotation 的第 i 列是盒子局部第 i 轴在世界中的方向

IDENTITY = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))


def MatMul(a, b):
    """矩阵乘法 a * b (先作用 b, 再作用 a).

    :param tuple a: 矩阵
    :param tuple b: 矩阵
    :return: 矩阵
    """
    return tuple(tuple(a[i][0] * b[0][j] + a[i][1] * b[1][j] + a[i][2] * b[2][j] for j in xrange(3))
                 for i in xrange(3))


def MatVec(m, v):
    """矩阵乘向量.

    :param tuple m: 矩阵
    :param tuple v: 向量
    :return: m * v
    """
    return (VecDot(m[0], v), VecDot(m[1], v), VecDot(m[2], v))


def RotationX(degrees):
    """绕 X 轴右手旋转 (同 JOML rotateX): 正角度把 +Z 转向 -Y, 即 Minecraft 俯仰角的正向 (低头).

    :param float degrees: 角度 (度)
    :return: 矩阵
    """
    c = math.cos(math.radians(degrees))
    s = math.sin(math.radians(degrees))
    return ((1.0, 0.0, 0.0), (0.0, c, -s), (0.0, s, c))


def RotationY(degrees):
    """绕 Y 轴右手旋转 (同 JOML rotateY): RotationY(-yaw) 把局部 +Z 转到 Minecraft 偏航 yaw 的朝向.

    :param float degrees: 角度 (度)
    :return: 矩阵
    """
    c = math.cos(math.radians(degrees))
    s = math.sin(math.radians(degrees))
    return ((c, 0.0, s), (0.0, 1.0, 0.0), (-s, 0.0, c))


def PartObbs(parts, origin, rootRotation=IDENTITY):
    """把部件树展开成世界坐标的有向盒 (multipart 库 EntityBounds 的部件布局).

    父坐标系: 根部件为 (origin, rootRotation), 子部件为父部件的 (中心, 世界旋转).
    中心 = 父中心 + 父旋转 * (偏移 - 枢轴 + 自身旋转 * 枢轴): 部件绕 "偏移 - 枢轴" 处旋转, 没有枢轴时绕自身中心;
    世界旋转 = 父旋转 * 自身旋转.

    :param list parts: [(名称, 全尺寸 (x, y, z), 偏移, 父部件名或 None, 自身旋转矩阵[, 枢轴])], 父部件在前;
        枢轴为旋转点指向盒心的向量, 省略为 0
    :param tuple origin: 根部件偏移的参照点 (实体脚底)
    :param tuple rootRotation: 根部件的父旋转 (实体朝向)
    :return: list of (名称, 有向盒), 顺序同 parts
    """
    frames = {}
    obbs = []
    for part in parts:
        name, size, offset, parent, rotation = part[:5]
        parentCenter, parentRotation = (origin, rootRotation) if parent is None else frames[parent]
        local = offset
        if len(part) > 5:
            local = VecAdd(VecSub(offset, part[5]), MatVec(rotation, part[5]))
        center = VecAdd(parentCenter, MatVec(parentRotation, local))
        world = MatMul(parentRotation, rotation)
        frames[name] = (center, world)
        obbs.append((name, (center, world, VecMul(size, 0.5))))
    return obbs


def ObbCorners(obb):
    """有向盒的 8 个顶点.

    :param tuple obb: 有向盒
    :return: list
    """
    center, rotation, half = obb
    return [VecAdd(center, MatVec(rotation, (sx * half[0], sy * half[1], sz * half[2])))
            for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]


def RayObb(origin, direction, obb):
    """射线与有向盒的首个交点 (slab 法).

    :param tuple origin: 射线起点
    :param tuple direction: 射线方向, 不必归一化
    :param tuple obb: 有向盒
    :return: 交点参数 t >= 0 (交点 = origin + direction * t); 起点在盒内或盒面上为 0.0; 不相交为 None
    """
    center, rotation, half = obb
    relative = VecSub(origin, center)
    near = 0.0
    far = float("inf")
    for i in xrange(3):
        axis = (rotation[0][i], rotation[1][i], rotation[2][i])
        start = VecDot(axis, relative)
        speed = VecDot(axis, direction)
        if abs(speed) < 1e-9:
            if abs(start) > half[i]:
                return None
            continue
        t1 = (-half[i] - start) / speed
        t2 = (half[i] - start) / speed
        near = max(near, min(t1, t2))
        far = min(far, max(t1, t2))
        if near > far:
            return None
    return near


def RayFirstObb(origin, direction, obbs):
    """射线最先碰到的有向盒 (原作射线命中部位).

    :param tuple origin: 射线起点
    :param tuple direction: 射线方向
    :param list obbs: [(键, 有向盒)]
    :return: 最近交点的键, 距离相同取先出现的; 都不相交为 None
    """
    best = None
    bestT = None
    for key, obb in obbs:
        t = RayObb(origin, direction, obb)
        if t is not None and (bestT is None or t < bestT):
            best = key
            bestT = t
    return best


def RandDouble(r):
    """均匀 [-r, r) (RandomUtils.kt double).

    :param float r: 范围
    :return: float
    """
    return (random.random() - 0.5) * 2 * r


def RandRange(minValue, maxValue):
    """整数均匀 [minValue, maxValue) (RandomUtils.kt range(Int, Int)).

    :param int minValue: 下界 (含)
    :param int maxValue: 上界 (不含); 不大于 minValue 时抛 ValueError (原作 min == max 时 nextInt(0) 同样抛异常)
    :return: int
    """
    if minValue > maxValue:
        raise ValueError("Minimum is greater than maximum")
    return random.randrange(minValue, maxValue)


def RandRangeFloat(minValue, maxValue):
    """均匀 [minValue, maxValue) (RandomUtils.kt range(Double, Double)).

    :param float minValue: 下界
    :param float maxValue: 上界, 小于 minValue 时抛 ValueError
    :return: float
    """
    if minValue > maxValue:
        raise ValueError("Minimum is greater than maximum")
    return minValue + random.random() * (maxValue - minValue)


def RandVec():
    """每分量独立均匀 [-0.5, 0.5) 的立方体采样 (RandomUtils.kt randVec), 不是球面均匀.

    :return: tuple
    """
    return (random.random() - 0.5, random.random() - 0.5, random.random() - 0.5)


def RandSign():
    """等概率 1 或 -1 (RandomUtils.kt randSign).

    :return: int
    """
    return 1 if random.randrange(2) == 0 else -1


def RandomPitch():
    """音高, 三角分布 0.8..1.2 (ModUtils.kt randomPitch).

    :return: float
    """
    return (random.random() - random.random()) * 0.2 + 1.0
