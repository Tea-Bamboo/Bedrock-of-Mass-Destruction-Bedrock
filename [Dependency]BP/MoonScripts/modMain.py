# -*- coding: utf-8 -*-

from .QuModLibs.QuMod import *

from . import nuoyanlib
nuoyanlib.run(globals())  # 启动 nuoyanlib

MOD = EasyMod()

""" 服务端工作作用域 """
MOD.Server("Script_Settings.SettingsServer")  # 世界配置: 存档, 读取, 权限修改, 同步, 设置页的读取与保存请求
MOD.Server("Script_Common.BossServer")  # Boss 共用框架: 实例生命周期, 逐 tick 驱动, 伤害管线, 换目标, 空闲回血
MOD.Server("Script_Worldgen.WorldgenServer")  # 结构生成: 按原作分布放置 Boss 结构, 登记包围盒, 定位, 包围盒内禁刷怪物
MOD.Server("Script_Obsidilith.ObsidilithServer")  # 黑曜巨石柱: 接入 Boss 框架, 出场音, 选招, 五种招式, 符文登记与护盾, 死亡柱与战利品
MOD.Server("Script_Obsidilith.SummonServer")  # 黑曜石祭坛: 末影之眼放入祭坛, 5 秒后生成黑曜巨石柱
MOD.Server("Script_VoidBlossom.VoidBlossomServer")  # 虚空之花: 接入 Boss 框架, 出场音, 看向目标, 姿态命中盒与部位判定, 部位反伤, 接触荆棘, 发光
MOD.Server("Script_VoidBlossom.SpawnerServer")  # 虚空之花刷怪笼: 玩家进入 40 格范围时生成虚空之花并移除自身
MOD.Server("Script_VoidBlossom.LilyServer")  # 虚空百合: 定位最近的虚空之花洞窟并缓存方向, 随机下发花粉事件
MOD.Server("Script_VoidBlossom.BlossomBlockServer")  # 回复花与灌木禁壁: 每 64 tick 给附近的虚空之花封顶回血, 失去支撑, 破坏后禁壁逐层剥落, 禁壁连接
MOD.Server("Script_Lich.TowerServer")  # 巫妖塔: 刷怪笼骷髅穿装备并按原作概率掉落, 塔内挖冰不留水
MOD.Server("Script_Lich.SoulStarServer")  # 灵魂之星: 击杀亡灵计数掉落, 对空气使用时飞向最近的巫妖塔, 指路实体飞行
MOD.Server("Script_Lich.AltarServer")  # 雕纹石头祭坛: 灵魂之星点亮, 第 4 个点亮后拆祭坛召唤巫妖, 环境粒子触发
MOD.Server("Script_Lich.LichServer")  # 暗夜巫妖: 接入 Boss 框架, 飞行移动与游荡, 看向, 永夜, 选招调度, 击退, 坠星, 霜星, 传送, 召唤幻翼, 暴走三招
MOD.Server("Script_Gauntlet.BlackstoneServer")  # 远古雕纹黑石: 玩家破坏时唤醒下界铁掌并逐层拆除封印柱, 环境粒子触发
MOD.Server("Script_Gauntlet.GauntletServer")  # 下界铁掌: 接入 Boss 框架, 休眠 (不动, 不索敌, 不封顶回血) 与被真正打伤后激活, 激活后飞行移动与看向, 选招与四种招式, 50 tick 死亡流程
MOD.Server("Script_Items.EarthdiveSpearServer")  # 遁地尖矛: 蓄力满后指示粒子, 松开时穿墙传送, 使用 / 近战 / 挖掘的耐久损耗
MOD.Server("Script_Items.ChargedEnderPearlServer")  # 充能末影珍珠: 抛出不消耗, 9 秒冷却, 落地传送主人, 抗性与缓降, 击退周围生物
MOD.Server("Script_Items.BrimstoneNectarServer")  # 硫磺花蜜: 站在需要重置的 Boss 结构内使用, 30 tick 后重置结构, 4 秒冷却
MOD.Server("Script_Blocks.MultiBlockServer")  # 镇压之杖与爆裂激化器共用: 放置检查与补齐各段, 缺段级联拆除只掉 1 个, 创造不掉落, 位置缓存登记
MOD.Server("Script_Blocks.MobWardServer")  # 镇压之杖: 64 格立方内取消自然生成, 杖顶粒子触发
MOD.Server("Script_Blocks.MonolithServer")  # 爆裂激化器: 64 格立方内的原版爆炸按 1.3 倍威力重放, 记录闪电苦力怕
MOD.Server("Script_Blocks.LevitationServer")  # 升腾台座: 生效柱内的玩家获得飞行能力, 离开或台座被拆后收回, 位置缓存登记

""" 客户端工作作用域 """
MOD.Client("Script_Settings.SettingsClient")  # 世界配置: 服务端下发的只读副本
MOD.Client("Script_Settings.SettingsScreenClient")  # 游戏内设置页: 原生模组设置入口, 分类浏览与修改世界配置, 房主 / OP 保存
MOD.Client("Script_Common.FxClient")  # 特效通道: 接收服务端下发的事件, 状态字节与粒子并分发
MOD.Client("Script_BossBar.BossBarClient")  # Boss 血条: 按 Boss 名把原版血条换成自绘的节点 / 刻度血条
MOD.Client("Script_Obsidilith.ObsidilithClient")  # 黑曜巨石柱: 攻击状态驱动符文骨骼着色与蓄力粒子, 死亡与竞技场重置的圆环粒子
MOD.Client("Script_Obsidilith.SummonClient")  # 黑曜石祭坛: 使用者的召唤符文粒子, 放眼烟雾
MOD.Client("Script_VoidBlossom.VoidBlossomClient")  # 虚空之花: 状态字节驱动动画控制器 (各招式动画, 停止回待机)
MOD.Client("Script_VoidBlossom.LilyClient")  # 虚空百合: 沿缓存方向飘出并侧摆的花粉粒子
MOD.Client("Script_VoidBlossom.BlossomBlockClient")  # 回复花: 放置花瓣, 治疗螺旋与蓄力, 本地玩家破坏时的线条粒子
MOD.Client("Script_Lich.SoulStarClient")  # 灵魂之星: 指路实体的螺旋拖尾
MOD.Client("Script_Lich.AltarClient")  # 雕纹石头祭坛: 点亮蓝火圈, 环境粒子, 巫妖与幻翼的生成烟雾
MOD.Client("Script_Lich.LichClient")  # 暗夜巫妖: 状态字节驱动动画控制器, 待机蓝火, 血量阶段蓝火, 各招式粒子
MOD.Client("Script_Gauntlet.BlackstoneClient")  # 远古雕纹黑石: 红色火花环境粒子
MOD.Client("Script_Gauntlet.GauntletClient")  # 下界铁掌: 状态字节驱动动画控制器, 受伤贴图, 能量护盾, 激光光束, 致盲眼睛, 死亡白闪
MOD.Client("Script_Items.EarthdiveSpearClient")  # 遁地尖矛: 使用中第三人称右臂举起, 矛反握
MOD.Client("Script_Items.ChargedEnderPearlClient")  # 充能末影珍珠: 落点旋转雾气与四层光柱粒子
MOD.Client("Script_Items.BrimstoneNectarClient")  # 硫磺花蜜: 使用者脚下三圈光杆与红白旋转符文圆
MOD.Client("Script_Blocks.MobWardClient")  # 镇压之杖: 杖顶螺旋上升的蓝色魂火
MOD.Client("Script_Blocks.LevitationClient")  # 升腾台座: 生效柱内玩家身旁柱边的青色线条粒子
