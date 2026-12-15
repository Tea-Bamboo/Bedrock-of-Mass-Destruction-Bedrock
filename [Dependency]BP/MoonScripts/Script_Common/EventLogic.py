# -*- coding: utf-8 -*-
"""事件调度器 (双端共用, 不依赖引擎), 逐行对应原作 maelstrom/general/event/; 另有游戏刻分频与限帧器."""
import time


class EventScheduler(object):
    """可取消的定时事件调度器 (EventScheduler.kt). 不持久化."""

    def __init__(self):
        self.ticks = 0
        self.eventQueue = []
        self.eventsToAdd = []

    def AddEvent(self, event):
        """加入事件; 下一次 UpdateEvents 才入队 (待加入集合按对象去重, 保序).

        :param event: TimedEvent / Event / EventSeries 等实现了事件方法的对象
        """
        if event not in self.eventsToAdd:
            self.eventsToAdd.append(event)

    def UpdateEvents(self):
        """推进 1 tick: 并入待加入事件, 执行到期事件, 移除已完成事件."""
        self.eventQueue.extend(self.eventsToAdd)
        self.eventsToAdd = []
        for event in self.eventQueue:
            if self.ticks % event.TickSize() == 0 and event.ShouldDoEvent():
                event.DoEvent()
        self.eventQueue[:] = [event for event in self.eventQueue if not event.ShouldRemoveEvent()]
        self.ticks += 1

    def IsEmpty(self):
        """队列和待加入集合是否都为空.

        :return: bool
        """
        return not self.eventQueue and not self.eventsToAdd


def _Never():
    return False


class TimedEvent(object):
    """延迟 delay 次更新后连续触发 duration 次 (TimedEvent.kt)."""

    def __init__(self, callback, delay, duration=1, shouldCancel=None):
        """
        :param callback: 无参回调
        :param int delay: 延迟 (从加入后的第一次更新起计, 0 表示第一次更新就触发)
        :param int duration: 连续触发次数
        :param shouldCancel: 无参函数, 返回 True 时不再触发并移除
        """
        self.callback = callback
        self.delay = delay
        self.duration = duration
        self.shouldCancel = shouldCancel or _Never
        self.age = 0

    def ShouldDoEvent(self):
        """age++ >= delay && !shouldCancel(); 每次被询问 age 都自增."""
        reached = self.age >= self.delay
        self.age += 1
        return reached and not self.shouldCancel()

    def DoEvent(self):
        self.callback()

    def ShouldRemoveEvent(self):
        return self.shouldCancel() or self.age >= self.delay + self.duration

    def TickSize(self):
        return 1


class Event(object):
    """条件满足时每 tickSize 个调度器 tick 触发一次, 直到 shouldCancel (Event.kt)."""

    def __init__(self, condition, callback, shouldCancel=None, tickSize=1):
        """
        :param condition: 无参函数, 返回 True 时本次触发
        :param callback: 无参回调
        :param shouldCancel: 无参函数, 返回 True 时移除
        :param int tickSize: 只在调度器 ticks % tickSize == 0 时检查
        """
        self.condition = condition
        self.callback = callback
        self.shouldCancel = shouldCancel or _Never
        self.tickSize = tickSize

    def ShouldDoEvent(self):
        return self.condition()

    def DoEvent(self):
        self.callback()

    def ShouldRemoveEvent(self):
        return self.shouldCancel()

    def TickSize(self):
        return self.tickSize


class EventSeries(object):
    """顺序执行多个事件, 上一个移除的那次更新里切换到下一个 (EventSeries.kt)."""

    def __init__(self, *events):
        """
        :param events: 至少一个事件, 否则抛 ValueError
        """
        if not events:
            raise ValueError("Must have at least one event")
        self.iterator = iter(events[1:])
        self.currentEvent = events[0]

    def ShouldDoEvent(self):
        return self.currentEvent.ShouldDoEvent()

    def DoEvent(self):
        self.currentEvent.DoEvent()

    def ShouldRemoveEvent(self):
        while self.currentEvent.ShouldRemoveEvent():
            nextEvent = next(self.iterator, None)
            if nextEvent is None:
                return True
            self.currentEvent = nextEvent
        return False

    def TickSize(self):
        return self.currentEvent.TickSize()


class GameTicker(object):
    """游戏刻回调表: 20 次/秒 (同原作服务端 tick), 由 30 次/秒的脚本刻每 3 次执行 2 次得到.

    第一个回调注册时才开始监听脚本刻, 最后一个移除时取消监听.
    """

    def __init__(self, startListening, stopListening):
        """
        :param startListening: 无参函数, 开始监听脚本刻 (脚本刻回调里调用 OnScriptTick)
        :param stopListening: 无参函数, 取消监听
        """
        self._startListening = startListening
        self._stopListening = stopListening
        self._funcs = []
        self._scriptTickCount = 0

    def Add(self, func):
        """注册游戏刻回调.

        :param func: 无参函数; 已注册时忽略
        """
        if func in self._funcs:
            return
        if not self._funcs:
            self._startListening()
        self._funcs.append(func)

    def Remove(self, func):
        """取消游戏刻回调; 未注册时忽略.

        :param func: Add 注册过的函数
        """
        if func not in self._funcs:
            return
        self._funcs.remove(func)
        if not self._funcs:
            self._stopListening()

    def OnScriptTick(self):
        """每个脚本刻调用一次."""
        self._scriptTickCount = (self._scriptTickCount + 1) % 3
        if not self._scriptTickCount:
            return
        # 回调里新注册的回调本刻也执行 (原作世界调度器每 tick 都在实体之后更新, 实体当 tick 加的事件当 tick 计时);
        # 回调里移除的回调本刻不再执行
        ran = []
        while True:
            func = next((f for f in self._funcs if f not in ran), None)
            if func is None:
                return
            ran.append(func)
            func()


class FrameLimiter(object):
    """限制每单位时间最多放行的帧数 (FrameLimiter.kt). 原作计时器在游戏暂停时冻结, 这里不冻结."""

    def __init__(self, framesPerUnit, timer=time.time):
        """
        :param float framesPerUnit: 每单位时间最多帧数
        :param timer: 无参取时函数, 默认 time.time (秒)
        """
        self.minimumFrameDelta = 1.0 / framesPerUnit
        self.previousTime = 0.0
        self._timer = timer

    def CanDoFrame(self):
        """距上次放行已过 1 / framesPerUnit 时放行, 并记下当前时间.

        :return: bool
        """
        currentTime = self._timer()
        if currentTime - self.previousTime >= self.minimumFrameDelta:
            self.previousTime = currentTime
            return True
        return False
