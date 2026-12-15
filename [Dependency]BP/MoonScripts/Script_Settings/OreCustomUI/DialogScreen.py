# -*- coding: utf-8 -*-
"""
通用 OreUI 弹窗表单 (控件模板 ui_common.dialog_panel, 界面 moon_ore_dialog.main).

- ShowDialog(标题, 正文, 按钮, 布局, 回调) 弹出, 标题与正文为原生文字 (正文单行);
- 按钮为 (文案, 样式) 列表, 样式取 primary / normal / destructive;
  布局 vertical 最多 4 个各占一行,
  horizontal 恰好 2 个同行二等分;
- 弹出时面板缩放回弹并淡入, 关闭时下移淡出, 播完再 PopScreen 并回调结果:
  点击按钮为按钮序号, × / Esc / 手柄返回为 DialogConfig.CLOSE_RESULT;
- 同一时间只显示一个弹窗, 已有弹窗时 ShowDialog 返回 False.
"""
from ...QuModLibs.Client import *
from . import modConfig
from .modConfig import OreDialogConfig as Config

ViewBinder = clientApi.GetViewBinderCls()
_gameComp = clientApi.GetEngineCompFactory().CreateGame(levelId)
ScreenNode = clientApi.GetScreenNodeCls()


class DialogState(object):
    registered = False
    opening = False
    node = None


class DialogScreen(ScreenNode):

    def __init__(self, namespace, name, param):
        ScreenNode.__init__(self, namespace, name, param)
        param = param or {}
        self.title = param.get("title")
        self.body = param.get("body")
        self.buttons = list(param.get("buttons", ()))
        self.layout = param.get("layout", "vertical")
        self.callback = param.get("callback")
        self.result = None  # 非 None 表示正在收起
        self.closeTimer = None
        self.animNamespace = "%s_%x" % (Config.ANIM_NAMESPACE, id(self))
        self.animNames = ()

    def Create(self):
        ScreenNode.Create(self)
        DialogState.node = self
        DialogState.opening = False
        for path, text in ((Config.TITLE_PATH, self.title), (Config.BODY_TEXT_PATH, self.body)):
            control = self.GetBaseUIControl(path)
            if control is not None:
                control.SetVisible(text is not None)
                if text is not None:
                    control.asLabel().SetText(text)
        bodyHeight = (Config.BODY_TEXT_HEIGHT if self.body is not None else 0) + Config.BODY_PADDING * 2
        # 按钮槽位: 选中布局, 依次显示对应样式并写入文案, 其余槽位隐藏.
        slots = Config.LAYOUTS[self.layout]
        for layout in Config.LAYOUTS:
            container = self.GetBaseUIControl(Config.FOOTER_PATH + "/" + layout)
            if container is not None:
                container.SetVisible(layout == self.layout)
        for index in range(slots):
            slotPath = "%s/%s/slot%d" % (Config.FOOTER_PATH, self.layout, index)
            slot = self.GetBaseUIControl(slotPath)
            if slot is not None:
                visible = index < len(self.buttons)
                slot.SetVisible(visible)
                caption, style = self.buttons[index] if visible else ("", None)
                self.SetButtonCaption(slotPath, caption, style)
        rows = min(len(self.buttons), slots) if self.layout == "vertical" else 1
        footerHeight = (rows * Config.BUTTON_HEIGHT + max(0, rows - 1) * Config.BUTTON_GAP
                        + Config.FOOTER_PADDING * 2) if self.buttons else 0
        for path, height in ((Config.BODY_PATH, bodyHeight), (Config.FOOTER_PATH, footerHeight)):
            control = self.GetBaseUIControl(path)
            if control is not None:
                control.SetFullSize("y", {"absoluteValue": height})
        self.PlayOpen((Config.WIDTH, Config.HEADER_HEIGHT + bodyHeight + footerHeight))

    def SetButtonCaption(self, slotPath, caption, style):
        for name in Config.BUTTON_STYLES:
            path = slotPath + "/" + name
            button = self.GetBaseUIControl(path)
            if button is not None:
                button.SetVisible(name == style)
            if name == style:
                for state in Config.BUTTON_STATES:
                    control = self.GetBaseUIControl(path + "/" + state + "/caption")
                    if control is not None:
                        control.asLabel().SetText(caption)

    def Destroy(self):
        if self.closeTimer is not None:
            _gameComp.CancelTimer(self.closeTimer)
            self.closeTimer = None
        for animName in self.animNames:
            clientApi.UnregisterUIAnimation(self.animNamespace, animName)
        if DialogState.node is self:
            DialogState.node = None
        callback, self.callback = self.callback, None
        ScreenNode.Destroy(self)
        if callback is not None:
            callback(self.result if self.result is not None else Config.CLOSE_RESULT)

    # ------------------------------------------------------------------
    # 动画
    # ------------------------------------------------------------------
    def PlayOpen(self, size):
        """面板放大过冲后回弹到最终尺寸, 面板与遮罩同时淡入; 注册失败时直接显示最终状态."""
        width, height = size
        start = [width * Config.OPEN_SCALES[0], height * Config.OPEN_SCALES[0]]
        peak = [width * Config.OPEN_SCALES[1], height * Config.OPEN_SCALES[1]]
        namespace = self.animNamespace
        grow = dict(Config.OPEN_GROW, anim_type="size", to=peak, next="@%s.open_settle" % namespace)
        grow["from"] = start
        settle = dict(Config.OPEN_SETTLE, anim_type="size", to=[width, height])
        settle["from"] = peak
        animations = {
            "namespace": namespace,
            "open_grow": grow,
            "open_settle": settle,
            "open_fade": {"anim_type": "alpha", "duration": Config.OPEN_FADE, "easing": "linear",
                          "from": 0.0, "to": 1.0},
            "open_mask": {"anim_type": "alpha", "duration": Config.OPEN_FADE, "easing": "linear",
                          "from": 0.0, "to": Config.MASK_ALPHA},
            "close_slide": {"anim_type": "offset", "duration": Config.CLOSE_DURATION,
                            "easing": Config.CLOSE_EASING, "from": [0, 0], "to": [0, Config.CLOSE_OFFSET]},
            "close_fade": {"anim_type": "alpha", "duration": Config.CLOSE_DURATION,
                           "easing": Config.CLOSE_EASING, "from": 1.0, "to": 0.0},
            "close_mask": {"anim_type": "alpha", "duration": Config.CLOSE_DURATION,
                           "easing": Config.CLOSE_EASING, "from": Config.MASK_ALPHA, "to": 0.0},
        }
        self.animNames = tuple(name for name in animations if name != "namespace")
        played = clientApi.RegisterUIAnimations(animations, True) and self.PlayAnimations(
            (("size", "open_grow"), ("alpha", "open_fade")), (("alpha", "open_mask"),))
        if not played:
            panel = self.GetBaseUIControl(Config.PANEL_PATH)
            mask = self.GetBaseUIControl(Config.MASK_PATH)
            if panel is not None:
                panel.SetFullSize("x", {"absoluteValue": width})
                panel.SetFullSize("y", {"absoluteValue": height})
                panel.SetAlpha(1.0)
            if mask is not None:
                mask.SetAlpha(Config.MASK_ALPHA)

    def PlayAnimations(self, panelAnims, maskAnims):
        """替换面板与遮罩上的同名属性动画并播放, 全部成功返回 True."""
        success = True
        for path, anims in ((Config.PANEL_PATH, panelAnims), (Config.MASK_PATH, maskAnims)):
            control = self.GetBaseUIControl(path)
            if control is None:
                success = False
            else:
                for propertyName, animName in anims:
                    control.RemoveAnimation(propertyName)
                    added = control.SetAnimation(propertyName, self.animNamespace, animName, False)
                    success = bool(added and control.PlayAnimation(propertyName)) and success
        return success

    def Close(self, result):
        """收起动画播完后出栈, 再回调结果, 便于回调中打开其他界面; 重复关闭忽略."""
        if self.result is None:
            self.result = result
            played = self.PlayAnimations((("offset", "close_slide"), ("alpha", "close_fade")),
                                         (("alpha", "close_mask"),))
            if played:
                self.closeTimer = _gameComp.AddTimer(Config.CLOSE_DURATION, self.FinishClose)
            else:
                self.FinishClose()

    def FinishClose(self):
        self.closeTimer = None
        callback = self.callback
        self.callback = None
        clientApi.PopScreen()
        if callback is not None:
            callback(self.result)

    # ------------------------------------------------------------------
    # 按钮
    # ------------------------------------------------------------------
    @ViewBinder.binding(ViewBinder.BF_ButtonClickUp, "#moon_ore_dialog.action")
    def OnActionClick(self, args):
        # 按钮路径为 .../slot<序号>/<样式>
        slotName = args["ButtonPath"].rsplit("/", 2)[-2]
        self.Close(int(slotName[4:]))

    @ViewBinder.binding(ViewBinder.BF_ButtonClickUp, "#moon_ore_dialog.close")
    def OnCloseClick(self, args):
        self.Close(Config.CLOSE_RESULT)


def ShowDialog(title, body, buttons, layout="vertical", callback=None):
    """
    弹出通用弹窗. title / body 为文字 (UTF-8 str) 或 None;
    buttons 为 [(文案, 样式), ...];
    callback(result) 在弹窗关闭后调用, result 为按钮序号或 DialogConfig.CLOSE_RESULT.
    """
    if layout not in Config.LAYOUTS or len(buttons) > Config.LAYOUTS[layout]:
        raise ValueError("Dialog layout %s cannot hold %d buttons" % (layout, len(buttons)))
    if any(style not in Config.BUTTON_STYLES for text, style in buttons):
        raise ValueError("Unknown dialog button style in %r" % (buttons,))
    shown = False
    if DialogState.registered and DialogState.node is None and not DialogState.opening:
        DialogState.opening = True
        shown = clientApi.PushScreen(modConfig.ModName, Config.UI_KEY,
                                     {"title": title, "body": body, "buttons": buttons,
                                      "layout": layout, "callback": callback}) is not None
        if not shown:
            DialogState.opening = False
    return shown


def RegisterDialog():
    if not DialogState.registered:
        DialogState.registered = clientApi.RegisterUI(
            modConfig.ModName, Config.UI_KEY,
            __name__ + '.DialogScreen', Config.SCREEN_DEF)
