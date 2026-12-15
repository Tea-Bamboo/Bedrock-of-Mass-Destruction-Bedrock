# -*- coding: utf-8 -*-
"""飞行 Boss 的共用服务端移动 (巫妖, 下界铁掌): VanillaCopies.travel, VelocitySteering, ValidatedTargetSelector,
CanMoveThrough, InDesiredRange, lookAtTarget.

飞行由引擎移动与碰撞: 实体无重力, 脚本按原作公式维护速度, 每个脚本刻 (30 次/秒) 把本游戏刻的位移量写成引擎速度.
引擎每刻按速度移动后会把水平速度乘 0.546 或 0.91 (实测), 脚本刻每刻重写一次即可保证每个引擎刻都按原作位移移动
(实测逐刻位移与公式一致到 1e-4); 被方块挡住的轴引擎速度归零, 脚本读到后同样把该轴速度清零 (同原作 move()).

子类用法: 声明 SIZE, EYE_HEIGHT, FLYING_SPEED, MASS, AIR_FRICTION, REACTION_DISTANCE, TOO_CLOSE_DISTANCE,
TOO_FAR_DISTANCE, MAX_LOOK_YAW_CHANGE, MAX_LOOK_PITCH_CHANGE; 在 MovementTick 里先 _CheckBlocked, 用 _SteerBySelector
得到加速度, 最后 _Travel. 覆盖 OnRemove 时要调用父类."""
import math

from ..QuModLibs.Server import *
from ..Config import Boss as Config
from . import BossLogic, BossServer, MathLogic, WorldServer

_SPECTATOR = enum.GameType.Spectator
_PLAYER = "minecraft:player"
_blockInfo = compFactory.CreateBlockInfo(levelId)

# 每个脚本刻重写引擎速度的实例
_flyers = set()


class FlyingBoss(BossServer.BossBase):
    # 碰撞盒 (宽, 高), 用于方向校验与液体判定
    SIZE = None
    EYE_HEIGHT = 0.0
    # VelocitySteering(flying_speed, 质量)
    FLYING_SPEED = None
    MASS = None
    # VanillaCopies.travel 的空气摩擦
    AIR_FRICTION = None
    # CanMoveThrough 的前探距离; InDesiredRange 的距离带
    REACTION_DISTANCE = None
    TOO_CLOSE_DISTANCE = None
    TOO_FAR_DISTANCE = None
    MAX_LOOK_YAW_CHANGE = None
    MAX_LOOK_PITCH_CHANGE = None
    # 抵消引擎每刻把俯仰转回水平 (见 _SetRot); 模型俯仰跟随实体俯仰时要开
    COMPENSATE_PITCH_RESET = False

    def __init__(self, entityId):
        self.velocity = MathLogic.ZERO
        # 本游戏刻的位移量 (原作 travel 里 move() 用的速度); None 为不控制引擎速度
        self._movement = None
        # 上一 tick 交给引擎的移动是否被方块挡住 (原作 horizontalCollision || verticalCollision), 以及那次移动前的速度
        # (不含当刻的转向加速度, 即原作 whilePunchActive 记下的 previousSpeed). 引擎在脚本之后才移动, 本 tick 的移动要到
        # 下一 tick 的 _Travel 才知道
        self.lastMoveBlocked = False
        self.lastMoveSpeed = 0.0
        self._blocked = False
        self._moveSpeed = 0.0
        self._motionComp = compFactory.CreateActorMotion(entityId)
        self._rotComp = compFactory.CreateRot(entityId)
        # 俯仰补偿后每个脚本刻重写的朝向 (pitch, yaw); None 为不重写
        self._lookRot = None
        self._attackSelector = BossLogic.ValidatedTargetSelector(self._IsValidAttackDirection)
        # 方向校验期间的位置, 目标脚底, 方块 / 实体缓存
        self._tickPos = None
        self._targetPos = None
        self._shapes = None
        self._entityBoxes = None
        super(FlyingBoss, self).__init__(entityId)
        _Track(self, True)

    def OnRemove(self):
        _Track(self, False)

    def GetEyePos(self):
        """眼睛位置; 实体不存在时为 None."""
        pos = self.GetPos()
        return None if pos is None else (pos[0], pos[1] + self.EYE_HEIGHT, pos[2])

    def GetRot(self):
        """客户端看到的朝向 (pitch, yaw): 开了俯仰补偿时去掉预先多转的 10 度 (见 _SetRot); 实体不存在时为 None."""
        if self._lookRot is None:
            return self._rotComp.GetRot()
        pitch, yaw = self._lookRot
        return pitch - math.copysign(Config.ENGINE_PITCH_RESET, pitch), yaw

    def CollidesWith(self, entityId):
        """原作 collidesWith: 默认只与 isCollidable 的实体 (船, 矿车, 潜影贝, 黑曜巨石柱) 碰撞; 旁观者另行排除."""
        return compFactory.CreateEngineType(entityId).GetEngineTypeStr() in Config.COLLIDABLE_ENTITIES

    # ---------- 转向与看向 ----------

    def _SteerBySelector(self, selector, pos):
        """用 selector 选本 tick 的移动目标点并返回转向加速度 (VelocityGoal.tick); 各候选方向共用一份方块 / 实体缓存."""
        self._tickPos = pos
        self._shapes = WorldServer.BlockShapes(self.GetDimension())
        self._entityBoxes = None
        accel = BossLogic.SteeringAccel(pos, self.velocity, selector.GetTarget(pos), self.FLYING_SPEED, self.MASS)
        self._shapes = None
        self._entityBoxes = None
        return accel

    def _LookAt(self, pos, target):
        """lookAtTarget / lookAtEntity: 从眼睛看向 target, 每 tick 偏航最多 MAX_LOOK_YAW_CHANGE, 俯仰 MAX_LOOK_PITCH_CHANGE."""
        rot = self._rotComp.GetRot()
        if rot is None:
            return
        yaw, pitch = BossLogic.LookAtAngles((pos[0], pos[1] + self.EYE_HEIGHT, pos[2]), target, rot[1], rot[0],
                                            self.MAX_LOOK_YAW_CHANGE, self.MAX_LOOK_PITCH_CHANGE)
        self._SetRot(pitch, yaw)

    def _SetRot(self, pitch, yaw):
        """设置朝向. COMPENSATE_PITCH_RESET 时: 引擎每个引擎刻把俯仰朝 0 转 10 度, 客户端收到的是转过之后的值 (实测),
        这里预先多转 10 度, 并在每个脚本刻重写 (脚本刻比引擎刻密, 每个引擎刻之前都写过一次), 客户端收到的正好是 pitch."""
        if self.COMPENSATE_PITCH_RESET:
            if pitch != 0.0:
                pitch += math.copysign(Config.ENGINE_PITCH_RESET, pitch)
            self._lookRot = (pitch, yaw) if pitch != 0.0 else None
        self._rotComp.SetRot((pitch, yaw))

    # ---------- 移动 (VanillaCopies.travel 与引擎速度) ----------

    def _Travel(self, movement, liquid):
        """本 tick 按 movement 移动 (交给引擎), 之后速度乘摩擦 (水中 0.8, 岩浆 0.5, 其余 AIR_FRICTION);
        先把上一次移动的结果记到 lastMoveBlocked / lastMoveSpeed.

        :param tuple movement: 本 tick 的位移量 (self.velocity 加本 tick 的加速度)
        :param str|None liquid: _InLiquid 的结果
        """
        friction = BossLogic.TravelFactors(self.AIR_FRICTION, liquid == "water", liquid == "lava")[1]
        self.lastMoveBlocked, self.lastMoveSpeed = self._blocked, self._moveSpeed
        self._blocked = False
        self._moveSpeed = MathLogic.VecLength(self.velocity)
        self._movement = movement
        self._motionComp.SetMotion(movement)
        self.velocity = MathLogic.VecMul(movement, friction)

    def RefreshMotion(self):
        """每个脚本刻: 重写俯仰补偿后的朝向 (见 _SetRot); 先记下被方块挡住的轴, 再把本游戏刻的位移量写回引擎
        (引擎移动后会衰减速度)."""
        if self._lookRot is not None:
            self._rotComp.SetRot(self._lookRot)
        if self._movement is None:
            return
        self._CheckBlocked()
        self._motionComp.SetMotion(self._movement)

    def _CheckBlocked(self):
        """引擎移动时被挡住的轴速度归零 (实测); 读到时原作同样把该轴速度清零 (Entity.move)."""
        if self._movement is None:
            return
        motion = self._motionComp.GetMotion()
        if motion is None:
            return
        blocked = [abs(m) > Config.BLOCKED_EPSILON and engine == 0.0 for m, engine in zip(self._movement, motion)]
        if any(blocked):
            self._blocked = True
            self.velocity = tuple(0.0 if b else v for v, b in zip(self.velocity, blocked))
            self._movement = tuple(0.0 if b else m for m, b in zip(self._movement, blocked))

    def _InLiquid(self, pos):
        """碰撞盒中心列经过的格里是否有液体 (原作 isTouchingWater / isInLava).

        :return: "water" / "lava" / None
        """
        # shortcut: 只查碰撞盒中心那一列; 需要精确时按碰撞盒覆盖的全部格与液面高度判断
        dim = self.GetDimension()
        x, z = int(math.floor(pos[0])), int(math.floor(pos[2]))
        for y in xrange(int(math.floor(pos[1])), int(math.floor(pos[1] + self.SIZE[1])) + 1):
            liquid = _blockInfo.GetLiquidBlock((x, y, z), dim)
            if liquid is not None:
                return "lava" if "lava" in liquid["name"] else "water"
        return None

    # ---------- 方向校验 (CanMoveThrough, InDesiredRange) ----------

    def _IsValidAttackDirection(self, direction):
        """前方 REACTION_DISTANCE 处与目标 (脚底) 的距离保持在 TOO_CLOSE..TOO_FAR, 且路径不碰撞."""
        return (BossLogic.KeepsTargetDistance(self._tickPos, direction, self._targetPos, self.REACTION_DISTANCE,
                                              self.TOO_CLOSE_DISTANCE, self.TOO_FAR_DISTANCE)
                and self._CanMoveThrough(direction))

    def _CanMoveThrough(self, direction):
        """沿 方向 * REACTION_DISTANCE + 速度 平移碰撞盒途中不碰方块和实体, 且 前方 1 格 -> 终点 的射线不碰方块与液体."""
        pos = self._tickPos
        reaction = MathLogic.VecAdd(MathLogic.VecMul(direction, self.REACTION_DISTANCE), self.velocity)
        if not MathLogic.WillBoxFit(self._Box(pos), reaction, self._BoxCollides):
            return False
        start = MathLogic.VecAdd(pos, MathLogic.VecMul(direction, Config.RAY_START_DISTANCE))
        return not WorldServer.SegmentBlocked(start, MathLogic.VecAdd(pos, reaction), self._shapes, True)

    def _BoxCollides(self, box):
        if WorldServer.BoxHitsBlocks(box, self._shapes):
            return True
        return any(MathLogic.BoxIntersects(box, other) for other in self._EntityBoxes())

    def _EntityBoxes(self):
        """本 tick 所有候选路径可能碰到的实体碰撞盒 (World.isSpaceEmpty 的实体部分: 非旁观者且 CollidesWith), 每 tick 只查一次."""
        if self._entityBoxes is None:
            reach = self.REACTION_DISTANCE + MathLogic.VecLength(self.velocity)
            box = self._Box(self._tickPos)
            start = tuple(int(math.floor(c - reach)) for c in box[:3])
            end = tuple(int(math.ceil(c + reach)) for c in box[3:])
            boxes = []
            for entityId in GameComp.GetEntitiesInSquareArea(None, start, end, self.GetDimension()):
                if entityId == self.entityId or _IsSpectator(entityId) or not self.CollidesWith(entityId):
                    continue
                box = WorldServer.GetEntityBox(entityId)
                if box is not None:
                    boxes.append(box)
            self._entityBoxes = boxes
        return self._entityBoxes

    def _Box(self, pos):
        half = self.SIZE[0] / 2.0
        return (pos[0] - half, pos[1], pos[2] - half, pos[0] + half, pos[1] + self.SIZE[1], pos[2] + half)


def _IsSpectator(entityId):
    return (compFactory.CreateEngineType(entityId).GetEngineTypeStr() == _PLAYER
            and GameComp.GetPlayerGameType(entityId) == _SPECTATOR)


def _FlyerScriptTick(_=None):
    for boss in list(_flyers):
        boss.RefreshMotion()


def _Track(boss, add):
    """维护需要每个脚本刻重写引擎速度的实例; 第一个加入时开始监听脚本刻, 最后一个移除时取消."""
    if add:
        if not _flyers:
            ListenForEvent(TickEvent, None, _FlyerScriptTick)
        _flyers.add(boss)
    elif boss in _flyers:
        _flyers.discard(boss)
        if not _flyers:
            UnListenForEvent(TickEvent, None, _FlyerScriptTick)
