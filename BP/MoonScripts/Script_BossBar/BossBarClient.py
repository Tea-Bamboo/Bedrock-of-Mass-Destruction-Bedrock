# -*- coding: utf-8 -*-
"""Boss 血条换皮 (原作 BossBarHudMixin + NodeBossBarRenderer), 沿用 HC-Settings 的 UHB 血条做法.

显示范围, 叠放, 名字和血量比例都由实体的 minecraft:boss 组件交给引擎. 本模块代理原版 HUD, 每帧读血条格子里的
Boss 名, 与 Config/BossBar.py 的实体名译文比对: 对上就隐藏原版血条, 显示 RP/ui/moon/boss_bar.json 的自绘血条
(着色, 节点或刻度); 起了自定义名的 Boss 对不上, 保留原版血条 (同原作回退原版样式).
节点随血量切换由 JSON 绑定完成, 脚本只在格子里的 Boss 变化时设置一次样式.
"""
from ..QuModLibs.Client import *
from ..Config import BossBar as Config

_ProxyCls = clientApi.GetUIScreenProxyCls()

_GRID_PATH = ("variables_button_mappings_and_controls/safezone_screen_matrix/inner_matrix/safezone_screen_panel"
              "/root_screen_panel/root_panel/boss_health_panel/boss_hud_panel/boss_health_grid")
_NODE_IMAGES = tuple("/nodes/step%d/%s" % (step, part) for step in xrange(5) for part in ("passed", "unreached"))


def _Utf8(text):
    """GetChinese 实测返回 unicode (文档写 str), 标签 GetText 返回 UTF-8 str; 统一成后者再比对."""
    return text.encode("utf-8") if isinstance(text, unicode) else text


class _Cell(object):
    """一个血条格子的控件缓存."""

    __slots__ = ("path", "label", "vanillaBar", "bar", "style")

    def __init__(self, path, label, vanillaBar, bar):
        self.path = path
        self.label = label
        self.vanillaBar = vanillaBar
        self.bar = bar
        # 已套用的样式, None 为显示原版血条; 初值 False 表示未知 (引擎可能复用格子控件), 首次更新必定写一次显隐
        self.style = False


class BossBarProxy(_ProxyCls):

    def __init__(self, screenName, screenNode):
        _ProxyCls.__init__(self, screenName, screenNode)
        self._screen = screenNode
        self._gridPath = _GRID_PATH
        # 实体名译文 (UTF-8) -> 样式
        self._styles = {}
        # 格子名 -> _Cell; 网格重排时清空
        self._cells = {}

    def OnCreate(self):
        self._styles = dict((_Utf8(GameComp.GetChinese(key)), style) for key, style in Config.STYLES.items())
        ListenForEvent("GridComponentSizeChangedClientEvent", self, self._OnGridSizeChanged)

    def OnDestroy(self):
        UnListenForEvent("GridComponentSizeChangedClientEvent", self, self._OnGridSizeChanged)

    def OnTick(self):
        for name in self._screen.GetChildrenName(self._gridPath):
            cell = self._cells.get(name) or self._BindCell(name)
            if cell is not None:
                self._UpdateCell(cell)

    def _OnGridSizeChanged(self, args):
        path = args["path"]
        if path.endswith("/boss_health_grid"):
            # 事件路径从 UI 根节点算起, 比 GetBaseUIControl 用的路径多前两段
            self._gridPath = "/".join(path.split("/")[2:])
            self._cells.clear()

    def _BindCell(self, name):
        path = self._gridPath + "/" + name
        label = self._screen.GetBaseUIControl(path + "/boss_name/boss_name")
        vanillaBar = self._screen.GetBaseUIControl(path + "/progress_bar_for_collections")
        bar = self._screen.GetBaseUIControl(path + "/moon_bar")
        if label is None or vanillaBar is None or bar is None:
            return None
        cell = self._cells[name] = _Cell(path + "/moon_bar", label.asLabel(), vanillaBar, bar)
        return cell

    def _UpdateCell(self, cell):
        style = self._styles.get(cell.label.GetText())
        if style is None:
            if cell.style is not None:
                cell.style = None
                cell.bar.SetVisible(False)
                cell.vanillaBar.SetVisible(True)
            return
        # 每帧检查: 其他换皮模组 (如 HC-Settings) 可能把原版血条重新显示
        if cell.vanillaBar.GetVisible():
            cell.vanillaBar.SetVisible(False)
        if cell.style is not style:
            cell.style = style
            self._ApplyStyle(cell.path, style)
            cell.bar.SetVisible(True)

    def _ApplyStyle(self, barPath, style):
        screen = self._screen
        for part in ("/background", "/progress"):
            screen.GetBaseUIControl(barPath + part).asImage().SetSpriteColor(style["color"])
        screen.GetBaseUIControl(barPath + "/notches").SetVisible(style["notched"])
        dividers = style["dividers"]
        screen.GetBaseUIControl(barPath + "/nodes").SetVisible(dividers is not None)
        if dividers is not None:
            for part in _NODE_IMAGES:
                screen.GetBaseUIControl(barPath + part).asImage().SetSprite(dividers)


clientApi.GetNativeScreenManagerCls().instance().RegisterScreenProxy("hud.hud_screen", __name__ + ".BossBarProxy")
