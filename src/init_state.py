"""
初期化処理用モジュール

- Pyxelに依存しないクラスの初期化
- 各種管理系クラスのサービスロケータ登録

"""

import logging

import service_locater as di

# from flag import FlagManager
from item.item_pool import ItemPool, StackPool
from entity.party import Party

# ロギング設定
logger = logging.getLogger(__name__)


def ios(is_reset: bool):
    """Initialize Object State"""

    # # サービスロケータ登録：フラグマネージャ
    # logger.debug("Initialize - FlagManager")
    # flgmgr = FlagManager()
    # di.register(di.ServiceKey.FLAG_MANAGER, flgmgr)
    # フラグ状態の初期化
    di.ref.flgmgr.init_flag()

    # ipl経由の場合は実行不要
    if is_reset:
        # イベントはデータ読み直しを避けて状態のみクリア
        di.ref.map.reset_event()
        # 実行中のコマンドはクリア
        di.ref.cmdmgr.clear_commands()

    # サービスロケータ登録：パーティ
    logger.debug("Initialize - Party")
    pt = Party(map=di.ref.map)
    di.register(di.ServiceKey.PARTY, pt)

    # パーティー用情報ウィンドウ定義
    di.ref.pt.generate_pt_window()

    # アイテムデータプール初期化
    logger.debug("Initialize - Item ObjectData")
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
    # pt.get_member(1).skills.learn_skill(SkillID.SACRED_ARROW)
    # # di.ref.mem2.skills.learn_skill(SkillID.HEALING_HAND)
    # pt.get_member(2).skills.learn_skill(SkillID.HEALING_HAND)
    # pt.get_member(2).skills.learn_skill(SkillID.ANGEL_STAIR)
    # pt.get_member(2).skills.learn_skill(SkillID.BLIZZARD)
    # pt.get_member(2).skills.learn_skill(SkillID.FIRE_BOLT)
    # pt.get_member(2).skills.learn_skill(SkillID.CURSE_PAIN)
