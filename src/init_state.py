"""
初期化処理用モジュール

- Pyxelに依存しないクラスの初期化
- 各種管理系クラスのサービスロケータ登録

"""

import logging

# from setup_log import setup_logging
import service_locater as di

# from const import APP_FPS
# from gameutils.base.file.file_system import check_file, read_json
# from gameutils.base.input.input_system import initialize_input, load_keyconfig
# from gameutils.base.sound.sound_manager import (
#     SoundManager,
#     BGM_CHANNELS,
#     SE_INSTANT_CH,
#     SE_SUSTAIN_CH,
# )
# from gameutils.base.text.text_manager import FontManager
# from wiring_window_input import wire_window_input_from_input_system
# from config import ApplicationConfig, CONF_VOLUME  # , CONF_DISP_SIZE, CONF_TEXT_SPEED
# from assets.asset_map import AssetMap, AssetID
from flag import FlagManager

# from scene.scene_manager import SceneManager
# from field_map import MapGraph
from item.item_pool import ItemPool, StackPool

# from item.item_repository import ItemRepository
# from entity.enemy_repository import EnemyRepository
from entity.party import Party
# from command.command_manager import CommandManager
# from skill.skill_repository import SkillRepository
# from effect.dice_roll import DiceRollEffect
# from effect.effect_repository import EffectRepository
# from event.event_repository import EventRepository

# ロギング設定
logger = logging.getLogger(__name__)


def ios(is_reset: bool):
    """Initialise Object State"""

    # サービスロケータ登録：フラグマネージャ
    logger.info("Initialize - FlagManager")
    flgmgr = FlagManager()
    di.register(di.ServiceKey.FLAG_MANAGER, flgmgr)

    # # サービスロケータ登録：フィールドマップ
    # logger.info("Initialize - FieldMap")
    # map = MapGraph()
    # di.register(di.ServiceKey.MAPGRAPH, map)

    # # サービスロケータ登録：コマンドマネージャ
    # logger.info("Initialize - CommandManager")
    # cmdmgr = CommandManager()
    # di.register(di.ServiceKey.COMMAND_MANAGER, cmdmgr)

    # ipl経由の場合は実行不要
    if is_reset:
        # イベントはデータ読み直しを避けて状態のみクリア
        di.ref.map.reset_event()
        # 実行中のコマンドはクリア
        di.ref.cmdmgr.clear_commands()

    # サービスロケータ登録：パーティ
    logger.info("Initialize - Party")
    pt = Party(map=di.ref.map)
    di.register(di.ServiceKey.PARTY, pt)

    # アイテムデータプール初期化
    logger.info("Initialize - Item ObjectData")
    pl_item = ItemPool()
    di.register(di.ServiceKey.ITEMPOOL, pl_item)
    pl_stack = StackPool()
    di.register(di.ServiceKey.STACKPOOL, pl_stack)

    # """リリース時は削除する"""
    # # プロトタイプ用初期アイテム (items.jsonの全アイテムを2つずつ作成)
    # di.ref.pt.regist_dummy_hero()
    # di.ref.pt.regist_dummy_hero()
    # di.ref.pt.regist_dummy_hero()
    # from item.item_protocol import ItemState, ItemID

    # for item_def_id, item_def in di.ref.itemrps.get_all_definitions().items():
    #     for _ in range(5):
    #         if item_def.stackable:
    #             di.ref.pl_stack.add(
    #                 # item_def_id, ItemState.BAG, 1
    #                 item_def_id,
    #                 1,
    #             )  # スタック可能な場合は1つずつ追加
    #         else:
    #             di.ref.pl_item.create(
    #                 item_def_id, ItemState.BAG
    #             )  # スタック不可の場合はインスタンスを作成

    # from entity.equipments import EquipSlot

    # for member in di.ref.pt.get_allmember():
    #     pooled_item = di.ref.pl_item.get_by_category(ItemID.SACREDWEAPON)
    #     member.equipments.equip_on_pool(EquipSlot.WEAPON, list(pooled_item.items())[-1])
    #     pooled_item = di.ref.pl_item.get_by_category(ItemID.HOLYGUARD)
    #     member.equipments.equip_on_pool(EquipSlot.GUARDER, list(pooled_item.items())[-1])
    #     pooled_item = di.ref.pl_item.get_by_category(ItemID.HISPDAMULET)
    #     member.equipments.equip_on_pool(EquipSlot.ACCESSORY_1, list(pooled_item.items())[-1])
    #     pooled_item = di.ref.pl_item.get_by_category(ItemID.HILCKAMULET)
    #     member.equipments.equip_on_pool(EquipSlot.ACCESSORY_2, list(pooled_item.items())[-1])
    #     member.equipments.equip_on_consume(EquipSlot.CONSUME_1, ItemID.HEALPOT)
    #     member.equipments.equip_on_consume(EquipSlot.CONSUME_2, ItemID.MAGICPOT)

    # from skill.skill_protocol import SkillID

    # # di.ref.hero.skills.learn_skill(SkillID.SACRED_ARROW)
    # pt.get_member(0).skills.learn_skill(SkillID.SACRED_ARROW)
    # # di.ref.mem2.skills.learn_skill(SkillID.HEALING_HAND)
    # pt.get_member(0).skills.learn_skill(SkillID.HEALING_HAND)
