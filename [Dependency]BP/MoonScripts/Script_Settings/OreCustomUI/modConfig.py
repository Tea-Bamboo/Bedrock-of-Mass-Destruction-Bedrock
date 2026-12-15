# -*- coding: utf-8 -*-
ModName = "MoonScripts"


class OreDialogConfig(object):
    SCREEN_DEF = 'moon_ore_dialog.main'
    UI_KEY = 'moon_ore_dialog'
    PANEL_PATH = '/panel'
    MASK_PATH = '/mask'
    TITLE_PATH = '/panel/header/title'
    BODY_PATH = '/panel/body'
    BODY_TEXT_PATH = '/panel/body/text'
    FOOTER_PATH = '/panel/footer'
    WIDTH = 240
    HEADER_HEIGHT = 30
    # 正文为单行原生文字
    BODY_TEXT_HEIGHT = 10
    BODY_PADDING = 8
    FOOTER_PADDING = 9
    BUTTON_HEIGHT = 26
    BUTTON_GAP = 4
    LAYOUTS = {'vertical': 4, 'horizontal': 2}
    BUTTON_STYLES = ('primary', 'normal', 'destructive')
    BUTTON_STATES = ('default', 'hover', 'pressed', 'locked')
    CLOSE_RESULT = -1
    ANIM_NAMESPACE = 'moon_ore_dialog_dynamic'
    MASK_ALPHA = 0.55
    OPEN_SCALES = (0.8, 1.05)
    OPEN_GROW = {'duration': 0.16, 'easing': 'out_cubic'}
    OPEN_SETTLE = {'duration': 0.09, 'easing': 'in_out_sine'}
    OPEN_FADE = 0.15
    CLOSE_OFFSET = 40
    CLOSE_DURATION = 0.15
    CLOSE_EASING = 'in_cubic'
