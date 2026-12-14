# -*- coding: utf-8 -*-
"""巫妖塔塔内内容: 刷怪笼骷髅的装备与掉落, 塔内挖冰不留水.

原作刷怪笼的 SpawnData 自带骷髅装备; 基岩刷怪笼方块实体带不了装备, 骷髅出现在塔内刷怪笼的生成范围里时由脚本穿上,
并在实体 ExtraData 打标记 (重进存档不重穿). 脚本穿上的装备引擎约按 26% 掉落 (实测), 原作为 8.5%:
死亡时删掉引擎掉出的这几件, 再按原作规则重新掉落.
"""
import math
import random

from ..QuModLibs.Server import *
from ..Config import Blocks as BlocksConfig
from ..Config import Lich as Config
from ..Config import Worldgen as WorldgenConfig
from ..Script_Common import WorldServer
from ..Script_Worldgen import WorldgenLogic, WorldgenServer

_MARK_KEY = "moon_tower_gear"
_AIR_BLOCK = {"name": BlocksConfig.AIR, "aux": 0}
_SPAWNER_PIECE = WorldgenConfig.STRUCTURES[WorldgenConfig.LICH_TOWER]["start"]["name"]

_blockInfo = compFactory.CreateBlockInfo(levelId)
_itemComp = compFactory.CreateItem(levelId)


def _GearKey(name, enchantData):
    """物品名加附魔, 用来认出原装备 (骷髅捡来的同名物品附魔不同)."""
    return name, frozenset(tuple(enchant) for enchant in enchantData or ())


def _BuildGear():
    """[(ItemPosType, 槽位, 物品信息字典, 最大耐久, 识别键)]."""
    gear = []
    for posType, slot, name, enchants in Config.TOWER_SKELETON_GEAR:
        enchantData = [(getattr(enum.EnchantType, enchant), level) for enchant, level in enchants]
        item = {"itemName": name, "count": 1, "auxValue": 0, "enchantData": enchantData}
        gear.append((getattr(enum.ItemPosType, posType), slot, item,
                     _itemComp.GetItemBasicInfo(name)["maxDurability"], _GearKey(name, enchantData)))
    return gear


_gear = _BuildGear()
_gearKeys = frozenset(entry[4] for entry in _gear)
# 实体 id -> 死亡时引擎掉出并已删掉的原装备识别键; 引擎在 MobDieEvent 之前掉装备, 并清空掉出的槽位
_removedDrops = {}


def _NearTowerSpawner(pos, dim):
    """坐标是否在某座巫妖塔刷怪笼的生成范围内."""
    record = WorldgenServer.GetStructureAt(WorldgenConfig.LICH_TOWER, dim, pos)
    if record is None:
        return False
    r = Config.TOWER_SPAWN_RANGE
    footY = int(math.floor(pos[1]))
    for name, origin, rotation, _ in record["pieces"]:
        if name != _SPAWNER_PIECE:
            continue
        for local in Config.TOWER_SPAWNERS:
            x, y, z = WorldgenLogic.LocalToWorld(origin, rotation, local)
            if (abs(pos[0] - x - 0.5) <= r and abs(pos[2] - z - 0.5) <= r
                    and Config.TOWER_SPAWN_MIN_DY <= footY - y <= Config.TOWER_SPAWN_MAX_DY):
                return True
    return False


def _IsTowerSkeleton(entityId):
    return bool(compFactory.CreateExtraData(entityId).GetExtraData(_MARK_KEY))


def _HeldEnchantLevel(playerId, enchantType):
    """玩家主手物品上某种附魔的等级, 没有为 0."""
    item = compFactory.CreateItem(playerId).GetPlayerItem(enum.ItemPosType.CARRIED, 0)
    levels = [level for enchant, level in (item or {}).get("enchantData") or () if enchant == enchantType]
    return max(levels) if levels else 0


@Listen(Events.AddEntityServerEvent)
def AddEntityServerEvent(args):
    """刷怪笼刷出的骷髅: 穿上原作 SpawnData 的装备 (替换引擎发的弓)."""
    if args["engineTypeStr"] != Config.TOWER_SKELETON:
        return
    entityId = args["id"]
    if not _NearTowerSpawner((args["posX"], args["posY"], args["posZ"]), args["dimensionId"]) \
            or _IsTowerSkeleton(entityId):
        return
    itemComp = compFactory.CreateItem(entityId)
    for posType, slot, item, _, _ in _gear:
        itemComp.SetEntityItem(posType, item, slot)
    compFactory.CreateExtraData(entityId).SetExtraData(_MARK_KEY, True)


@Listen(Events.EntityDroppedItemServerEvent)
def EntityDroppedItemServerEvent(args):
    """删掉引擎在死亡时掉出的原装备 (活着时换装扔下的, 捡来的同名物品都不管)."""
    item = args["itemDict"]
    key = _GearKey(item.get("newItemName"), item.get("enchantData"))
    entityId = args["entityId"]
    if (key not in _gearKeys or not _IsTowerSkeleton(entityId)
            or compFactory.CreateAttr(entityId).GetAttrValue(enum.AttrType.HEALTH) > 0):
        return
    DestroyEntity(args["itemEntityId"])
    _removedDrops.setdefault(entityId, set()).add(key)


@Listen(Events.MobDieEvent)
def MobDieEvent(args):
    """MobEntity.dropEquipment: 仍穿着的原装备各按 0.085 + 0.01 x 抢夺 掉落, 耐久随机; mobLoot 关闭时不掉.

    shortcut: 原作只要 5 秒内被玩家打过就掉, 这里要求击杀者是玩家; 被玩家打伤后摔死等情况不掉.
    """
    entityId = args["id"]
    removed = _removedDrops.pop(entityId, ())
    attacker = args["attacker"]
    if attacker not in serverApi.GetPlayerList() or not WorldServer.MobLoot() or not _IsTowerSkeleton(entityId):
        return
    chance = Config.GEAR_DROP_CHANCE + Config.GEAR_DROP_CHANCE_PER_LOOTING * _HeldEnchantLevel(
        attacker, enum.EnchantType.WeaponLoot)
    itemComp = compFactory.CreateItem(entityId)
    pos = compFactory.CreatePos(entityId).GetFootPos()
    dim = compFactory.CreateDimension(entityId).GetEntityDimensionId()
    for posType, slot, item, maxDamage, key in _gear:
        worn = itemComp.GetEntityItem(posType, slot)
        if (key in removed or (worn and _GearKey(worn["newItemName"], worn["enchantData"]) == key)) \
                and random.random() < chance:
            drop = dict(item)
            # Java: setDamage(maxDamage - nextInt(1 + nextInt(max(maxDamage - 3, 1)))), 即剩余耐久
            drop["durability"] = random.randrange(1 + random.randrange(max(maxDamage - 3, 1)))
            System.CreateEngineItemEntity(drop, dim, pos)


@Listen(Events.DestroyBlockEvent)
def DestroyBlockEvent(args):
    """IceBlockMixin: 巫妖塔包围盒内不用精准采集挖掉的冰不留水."""
    if args["fullName"] not in Config.TOWER_ICE:
        return
    pos = (args["x"], args["y"], args["z"])
    dim = args["dimensionId"]
    if (WorldgenServer.GetStructureAt(WorldgenConfig.LICH_TOWER, dim, pos) is None
            or _HeldEnchantLevel(args["playerId"], enum.EnchantType.MiningSilkTouch) > 0):
        return
    if _blockInfo.GetBlockNew(pos, dim)["name"] != BlocksConfig.AIR:
        _blockInfo.SetBlockNew(pos, _AIR_BLOCK, 0, dim)
