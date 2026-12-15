# -*- coding: utf-8 -*-
"""游戏内设置页 (替代原作 ModMenu 配置界面), 界面见 RP/ui/moon/settings.json.

- 入口: 网易原生模组设置里注册一页, 页内按钮打开本界面;
- 左侧 5 个分类, 右侧按 Config.ITEMS 顺序用 CreateChildControl 生成当前分类的行;
  布尔为滑块开关, SLIDER_KEYS 为滑条, 其余数值为输入框 (编辑完成时校验), 实体列表为勾选框加 "添加";
- 同类控件共用一个绑定名, 回调里按当前页的行逐个读控件状态, 与草稿比对;
- 打开时向服务端要全量配置与本人能否修改; 只读时控件锁定, 不显示保存按钮;
- 保存把草稿里改过的项一次发给服务端, 服务端逐项经 SettingsServer.Set 提交并回复失败的键;
- 有未保存的修改时关闭 (含 Esc / 返回键) 先弹窗确认.
"""
from ..QuModLibs.Client import *
from ..QuModLibs.UI import ScreenNodeWrapper
from ..Config import Settings as Config
from . import SettingsClient
from .SettingsLogic import SettingsDraft, ParseInput, FormatValue, RangeHint, SliderSteps, SliderValue
from .OreCustomUI.ControlAnimations import OreControlAnimations
from .OreCustomUI import DialogScreen

ViewBinder = clientApi.GetViewBinderCls()

_SERVER_OPEN = "SettingsOpen"
_SERVER_SAVE = "SettingsSave"
_SETTING_NAMESPACE = "moon_bosses_of_mass_destruction"
_SETTING_ICON = "textures/items/moon/soul_star"
_SETTING_BUTTON = "open_settings"
_SCROLL_PATH = "/panel/body/content/scroll"
_STATUS_PATH = "/panel/footer/status"
_SAVE_PATH = "/panel/footer/save"
_ITEMS = dict((item["key"], item) for item in Config.ITEMS)


def _Text(key, *args):
    """lang 译文 (UTF-8 str), 带参数时按 % 格式化."""
    text = GameComp.GetChinese(key) or key
    if isinstance(text, unicode):
        text = text.encode("utf-8")
    return text % args if args else text


def _RowSpecs(category, draft, canEdit):
    """当前分类的行: [(行模板, 行类型, 配置键或实体 id), ...]."""
    specs = []
    group = None
    for item in Config.ITEMS:
        if item["category"] != category:
            continue
        key = item["key"]
        prefix = key.rsplit(".", 1)[0]
        if prefix in Config.GROUPS and prefix != group:
            specs.append(("group_row", "group", prefix))
        group = prefix
        if key == Config.ENTITY_LIST_KEY:
            specs.append(("title_row", "title", key))
            specs.extend(("checkbox_row", "entity", entityId) for entityId, checked in draft.EntityRows())
            if canEdit:
                specs.append(("entity_add_row", "add", key))
        elif item["type"] == "bool":
            specs.append(("toggle_row", "toggle", key))
        elif key in Config.SLIDER_KEYS:
            specs.append(("slider_row", "slider", key))
        else:
            specs.append(("input_row", "input", key))
    return specs


@ScreenNodeWrapper.autoRegister("moon_settings.main")
class SettingsScreen(ScreenNodeWrapper):

    def __init__(self, namespace, name, param):
        ScreenNodeWrapper.__init__(self, namespace, name, param)
        self.draft = SettingsDraft(dict((key, SettingsClient.Get(key)) for key in _ITEMS))
        self.canEdit = False
        self.category = Config.CATEGORIES[0]
        self.animations = None
        self.contentPath = None
        # 当前页的行: [(行类型, 配置键或实体 id, 控件路径), ...] 与生成它们的规格
        self.rows = []
        self.rowSpecs = None
        self.buildCount = 0
        # 最近一次提交保存的键
        self.savedKeys = set()
        # SetToggleState 会同步触发 BF_ToggleChanged, 写入控件期间忽略控件回调
        self.applying = False

    def Create(self):
        ScreenNodeWrapper.Create(self)
        self.animations = OreControlAnimations(self)
        # GetAllChildrenPath 返回的路径不含查询路径的第一段
        for path in self.GetAllChildrenPath(_SCROLL_PATH):
            if path.endswith("/scrolling_content"):
                self.contentPath = _SCROLL_PATH[:_SCROLL_PATH.index("/", 1)] + path
                break
        self.BuildRows()
        Call(_SERVER_OPEN)

    def Destroy(self):
        self.animations.Destroy()
        ScreenNodeWrapper.Destroy(self)

    # ---------- 行的生成与刷新 ----------

    def BuildRows(self, keepScroll=True):
        """按当前分类与草稿生成行; 行规格没变时只刷新控件的值.

        :param bool keepScroll: 重新生成时保留滚动位置 (切换分类时回到顶部)
        """
        specs = _RowSpecs(self.category, self.draft, self.canEdit)
        if specs != self.rowSpecs:
            scrollView = self.GetBaseUIControl(_SCROLL_PATH).asScrollView()
            scrollPos = scrollView.GetScrollViewPos() if keepScroll else 0
            content = self.GetBaseUIControl(self.contentPath)
            for kind, target, path in self.rows:
                control = self.GetBaseUIControl(path)
                if control is not None:
                    self.RemoveChildControl(control)
            self.buildCount += 1
            self.rows = []
            for index, (template, kind, target) in enumerate(specs):
                name = "row%d_%d" % (self.buildCount, index)
                self.CreateChildControl("moon_settings." + template, name, content, False)
                self.rows.append((kind, target, self.contentPath + "/" + name))
            self.UpdateScreen(True)
            self.rowSpecs = specs
            self.SetRowTexts()
            scrollView.SetScrollViewPos(scrollPos)
        self.RefreshRows(False)

    def SetRowTexts(self):
        for kind, target, path in self.rows:
            if kind == "group":
                self.SetLabel(path + "/text", _Text("moon.settings.group." + target))
            elif kind == "entity":
                # 有译名时显示译名, 否则显示 id
                nameKey = "entity.%s.name" % (target[10:] if target.startswith("minecraft:") else target)
                name = _Text(nameKey)
                self.SetRowText(path + "/text", target if name == nameKey else name, target)
            elif kind != "add":
                hint = RangeHint(target) if kind in ("input", "slider") else None
                description = _Text("moon.settings.range." + hint[0], *hint[1:]) if hint else ""
                self.SetRowText(path if kind == "slider" else path + "/text",
                                _Text("moon.settings.option." + target), description)

    def SetRowText(self, path, title, description):
        self.SetLabel(path + "/title", title)
        self.SetLabel(path + "/description", description)
        # 竖排里隐藏的空说明不占行高, 标题居中
        self.GetBaseUIControl(path + "/description").SetVisible(bool(description))

    def SetLabel(self, path, text):
        control = self.GetBaseUIControl(path)
        if control is not None:
            control.asLabel().SetText(text)

    def RefreshRows(self, animate):
        """把草稿的值写进当前页的控件."""
        self.applying = True
        values = self.draft.values
        entities = values[Config.ENTITY_LIST_KEY]
        for kind, target, path in self.rows:
            if kind == "toggle":
                self.GetBaseUIControl(path + "/toggle").asSwitchToggle().SetToggleState(values[target])
                self.animations.SetToggle(path + "/toggle", values[target], animate)
            elif kind == "entity":
                self.GetBaseUIControl(path + "/checkbox").asSwitchToggle().SetToggleState(target in entities, "")
            elif kind == "slider":
                ratio = (values[target] - _ITEMS[target]["min"]) / float(SliderSteps(target))
                self.animations.SetSlider(path + "/slider", ratio, animate)
            elif kind == "input":
                self.GetBaseUIControl(path + "/field/edit_box").asTextEditBox().SetEditText(
                    FormatValue(target, values[target]))
        self.applying = False

    def RowsOf(self, kind):
        return [(target, path) for rowKind, target, path in self.rows if rowKind == kind]

    def SetStatus(self, text):
        self.SetLabel(_STATUS_PATH, text)

    def OnDraftChanged(self):
        self.SetStatus("")

    # ---------- 服务端回复 ----------

    def OnServerState(self, values, canEdit):
        self.canEdit = canEdit
        self.draft.Rebase(values)
        self.GetBaseUIControl(_SAVE_PATH).SetVisible(canEdit)
        self.SetStatus("" if canEdit else _Text("moon.settings.status.readonly"))
        self.BuildRows()

    def OnServerSaved(self, values, failed, canEdit):
        self.OnServerState(values, canEdit)
        if not canEdit:
            self.SetStatus(_Text("moon.settings.status.denied"))
        elif failed:
            names = ", ".join(_Text("moon.settings.option." + key) for key in failed)
            self.SetStatus(_Text("moon.settings.status.failed", names))
        elif self.savedKeys & set(Config.BOSS_ATTRIBUTE_KEYS):
            self.SetStatus(_Text("moon.settings.status.savedBoss"))
        else:
            self.SetStatus(_Text("moon.settings.status.saved"))

    # ---------- 按钮 ----------

    @ViewBinder.binding(ViewBinder.BF_ButtonClickUp, "#moon_settings.action")
    def OnActionClick(self, args):
        name = args["ButtonPath"].rsplit("/", 1)[-1]
        if name.startswith("nav_") and name[4:] in Config.CATEGORIES:
            if self.canEdit:
                self.CommitInputs()
            self.category = name[4:]
            self.BuildRows(False)
        elif name == "save":
            # 有不合法的输入时先不保存, 留着提示
            if not self.canEdit or self.CommitInputs():
                self.Save()
        elif name == "add":
            self.AddEntity()

    @ViewBinder.binding(ViewBinder.BF_ButtonClickUp, "#moon_settings.close")
    def OnCloseClick(self, args):
        if not self.draft.IsDirty():
            self.popScreen()
        elif not DialogScreen.DialogState.node:
            DialogScreen.ShowDialog(
                _Text("moon.settings.discard.title"), _Text("moon.settings.discard.body"),
                [(_Text("moon.settings.discard.confirm"), "destructive"),
                 (_Text("moon.settings.discard.cancel"), "normal")],
                "horizontal", self.OnDiscardDialog)

    def OnDiscardDialog(self, result):
        if result == 0:
            self.popScreen()

    def Save(self):
        changes = self.draft.Changes()
        if not self.canEdit:
            self.SetStatus(_Text("moon.settings.status.denied"))
        elif not changes:
            self.SetStatus(_Text("moon.settings.status.noChanges"))
        else:
            self.savedKeys = set(changes)
            self.SetStatus(_Text("moon.settings.status.saving"))
            Call(_SERVER_SAVE, changes)

    def AddEntity(self):
        for target, path in self.RowsOf("add"):
            editBox = self.GetBaseUIControl(path + "/field/edit_box").asTextEditBox()
            if self.draft.AddEntity(editBox.GetEditText()) is None:
                self.SetStatus(_Text("moon.settings.status.entityInvalid"))
            else:
                editBox.SetEditText("")
                self.OnDraftChanged()
                self.BuildRows()

    # ---------- 控件回调: 同类控件共用绑定名, 按当前页的行比对 ----------

    @ViewBinder.binding(ViewBinder.BF_ToggleChanged, "#moon_settings.toggle")
    def OnToggleChanged(self, args):
        if self.applying:
            return
        for key, path in self.RowsOf("toggle"):
            state = self.GetBaseUIControl(path + "/toggle").asSwitchToggle().GetToggleState()
            if state != self.draft.values[key] and self.draft.Set(key, state):
                self.animations.SetToggle(path + "/toggle", state, True)
                self.OnDraftChanged()
        entities = self.draft.values[Config.ENTITY_LIST_KEY]
        for entityId, path in self.RowsOf("entity"):
            state = self.GetBaseUIControl(path + "/checkbox").asSwitchToggle().GetToggleState("")
            if state != (entityId in entities):
                self.draft.SetEntity(entityId, state)
                entities = self.draft.values[Config.ENTITY_LIST_KEY]
                self.OnDraftChanged()

    @ViewBinder.binding(ViewBinder.BF_EditFinished, "#moon_settings.input")
    def OnInputFinished(self, args):
        if not self.applying:
            self.CommitInputs()

    def CommitInputs(self):
        """把当前页输入框里的文字收进草稿 (保存, 切换分类前也调: 此时输入框可能还没触发编辑完成).

        :return: 是否全部合法; 不合法的恢复原值并提示
        """
        valid = True
        for key, path in self.RowsOf("input"):
            editBox = self.GetBaseUIControl(path + "/field/edit_box").asTextEditBox()
            text = editBox.GetEditText()
            current = FormatValue(key, self.draft.values[key])
            if text == current:
                continue
            value = ParseInput(key, text)
            if value is not None and self.draft.Set(key, value):
                self.OnDraftChanged()
            else:
                valid = False
                self.SetStatus(_Text("moon.settings.status.invalid", _Text("moon.settings.option." + key)))
            editBox.SetEditText(FormatValue(key, self.draft.values[key]))
        return valid

    @ViewBinder.binding(ViewBinder.BF_SliderChanged | ViewBinder.BF_SliderFinished, "#moon_settings.slider")
    def OnSliderChanged(self, index, isFinish, unused):
        for key, path in self.RowsOf("slider"):
            value = SliderValue(key, index)
            if value != self.draft.values[key] and self.canEdit and self.draft.Set(key, value):
                self.OnDraftChanged()
            ratio = (self.draft.values[key] - _ITEMS[key]["min"]) / float(SliderSteps(key))
            self.animations.SetSlider(path + "/slider", ratio, True, not isFinish)

    def _SliderKey(self):
        rows = self.RowsOf("slider")
        return rows[0][0] if rows else None

    @ViewBinder.binding(ViewBinder.BF_BindFloat, "#moon_settings.slider_value")
    def GetSliderValue(self):
        key = self._SliderKey()
        return float(self.draft.values[key] - _ITEMS[key]["min"]) if key else 0.0

    @ViewBinder.binding(ViewBinder.BF_BindInt, "#moon_settings.slider_steps")
    def GetSliderSteps(self):
        key = self._SliderKey()
        return SliderSteps(key) + 1 if key else 2

    @ViewBinder.binding(ViewBinder.BF_BindString, "#moon_settings.slider_text")
    def GetSliderText(self):
        key = self._SliderKey()
        return FormatValue(key, self.draft.values[key]) if key else ""

    @ViewBinder.binding(ViewBinder.BF_BindBool, "#moon_settings.editable")
    def GetEditable(self):
        return self.canEdit

    @ViewBinder.binding(ViewBinder.BF_BindBool, "#moon_settings.nav_general")
    def GetNavGeneral(self):
        return self.category == "general"

    @ViewBinder.binding(ViewBinder.BF_BindBool, "#moon_settings.nav_lich")
    def GetNavLich(self):
        return self.category == "lich"

    @ViewBinder.binding(ViewBinder.BF_BindBool, "#moon_settings.nav_obsidilith")
    def GetNavObsidilith(self):
        return self.category == "obsidilith"

    @ViewBinder.binding(ViewBinder.BF_BindBool, "#moon_settings.nav_gauntlet")
    def GetNavGauntlet(self):
        return self.category == "gauntlet"

    @ViewBinder.binding(ViewBinder.BF_BindBool, "#moon_settings.nav_voidBlossom")
    def GetNavVoidBlossom(self):
        return self.category == "voidBlossom"


def OpenSettingsScreen(*_):
    """原生模组设置页的按钮回调: 关掉原生设置页再打开本界面 (已打开时不叠加)."""
    if SettingsScreen.getUiNode() is None:
        compFactory.CreateNeteaseWindow(levelId).CloseSettingUI()
        SettingsScreen.pushScreen()


@AllowCall
def OnSettingsState(values, canEdit):
    """服务端回复: 全量配置与本人能否修改."""
    screen = SettingsScreen.getUiNode()
    if screen is not None:
        screen.OnServerState(values, canEdit)


@AllowCall
def OnSettingsSaved(values, failed, canEdit):
    """服务端回复保存结果: 全量配置, 未保存成功的键, 本人能否修改."""
    screen = SettingsScreen.getUiNode()
    if screen is not None:
        screen.OnServerSaved(values, failed, canEdit)


@Listen("UiInitFinished")
def UiInitFinished(args={}):
    DialogScreen.RegisterDialog()
    settingInst = compFactory.CreateNeteaseWindow(levelId).RegisterSettingInst(
        _SETTING_NAMESPACE, _Text("moon.settings.title"), _SETTING_ICON)
    if settingInst is not None:
        settingInst.AddButton(_SETTING_BUTTON, _Text("moon.settings.entry"), _Text("moon.settings.open"),
                              OpenSettingsScreen)
