"""equipments.py
装備スロット管理モジュール
- 装備スロットの定義
"""

import logging
from dataclasses import dataclass
from enum import StrEnum
from item.item_protocol import ItemID, ItemType, ItemState, PooledItem
from skill.skill_protocol import SkillID
import service_locater as di
from const import SoundID

# ロギング設定
logger = logging.getLogger(__name__)


class EquipSlot(StrEnum):
    WEAPON = "0"  # 武器
    GUARDER = "1"  # 防具
    ACCESSORY_1 = "2"  # 装飾品1
    ACCESSORY_2 = "3"  # 装飾品2
    CONSUME_1 = "4"  # 消耗品1
    CONSUME_2 = "5"  # 消耗品2


@dataclass
class Equips:
    """装備品管理クラス（Chacacterのコンポーネント）"""

    def __init__(self, owner_id: int) -> None:
        self.owner = owner_id
        # 現在装備しているアイテム
        self._equipped_items: dict[EquipSlot, PooledItem | None] = {
            EquipSlot.WEAPON: None,
            EquipSlot.GUARDER: None,
            EquipSlot.ACCESSORY_1: None,
            EquipSlot.ACCESSORY_2: None,
            EquipSlot.CONSUME_1: None,
            EquipSlot.CONSUME_2: None,
        }
        self._effect_cache: dict[SkillID, int | float] = {}

    def change_owner(self, new_owner_id: int) -> None:
        """インスタンス自体を他キャラの持ち物へ変更"""
        self.owner = new_owner_id
        new_item_state = ItemState(new_owner_id)
        for eq_item in self._equipped_items.values():
            if eq_item is not None:
                eq_item[1].stat = new_item_state

    def get_slot(self, slot: EquipSlot) -> PooledItem | None:
        """指定したスロットのアイテムを返す"""
        return self._equipped_items[slot]

    def _convert_stack(self, target: PooledItem) -> None:
        """装備アイテムのスタック化（装備スロット解除時）"""
        idx, plent = target

        # デバッグログ
        logger.debug(f"処理前個数：{di.ref.pl_stack.count(plent.ins.param.def_id)}")

        if plent.stat == ItemState.BAG:
            di.ref.pl_stack.add(plent.ins.param.def_id, ItemState.BAG)
            di.ref.pl_item.destroy(idx)

            # デバッグログ
            logger.debug(f"処理後個数：{di.ref.pl_stack.count(plent.ins.param.def_id)}")

    def _convert_instance(self, def_id: ItemID) -> PooledItem:
        """スタックアイテムのインスタンス化（装備スロット定義時）"""
        # デバッグログ
        logger.debug(f"処理前個数：{di.ref.pl_stack.count(def_id)}")

        if di.ref.pl_stack.count(def_id) > 0:
            pooled = di.ref.pl_item.create(def_id, ItemState.BAG)
            di.ref.pl_stack.remove(def_id)
        else:
            raise RuntimeError("インスタンス化指定アイテムが不足しています")

        # デバッグログ
        logger.debug(f"処理後個数：{di.ref.pl_stack.count(def_id)}")

        return pooled

    def set_adjust_effect(self):
        """装備変更時の補正エフェクト適用"""
        self._effect_cache.clear()
        targets = [
            pooled_item for pooled_item in self._equipped_items.values() if pooled_item is not None
        ]
        efx_list = [
            [plent.ins.param.effect_id, plent.ins.param.effect_value]
            for _, plent in targets
            if plent.ins.param.effect_id is not None
        ]
        for efx_id, efx_value in efx_list:
            effect_id = getattr(SkillID, efx_id.upper())
            if effect_id is not None:
                self._effect_cache[effect_id] = efx_value

    def get_adjust_effect(self, effect_id: SkillID):
        """補正系エフェクトの取得"""
        return self._effect_cache.get(effect_id, 0)

    def equip_on_pool(self, slot: EquipSlot, pooled_item: PooledItem):
        """アイテムプールのアイテムを装備"""

        # 既にそのスロットに装備品がある場合は、それを外す
        if self._equipped_items[slot] is not None:
            self.equip_off(slot)  # 既存の装備を外す

        # 新しいアイテムを装備
        self._equipped_items[slot] = pooled_item
        _, plent = pooled_item
        plent.stat = ItemState(self.owner)

        # 補正効果キャッシュを更新
        self.set_adjust_effect()

    def equip_on_consume(self, slot: EquipSlot, def_id: ItemID) -> bool:
        """スタックプールのアイテム（消耗品）を装備"""
        if def_id in (
            ItemID.TORCH,
            ItemID.KEY,
            ItemID.HORSESHOE,
            ItemID.CLOVER,
            ItemID.RATIONS,
            ItemID.HIRATIONS,
            ItemID.NSKILLBOOK,
            ItemID.RSKILLBOOK,
            ItemID.LSKILLBOOK,
        ):
            # 装備不可アイテム
            di.ref.sndmgr.play_se_instant(SoundID.ERROR)
            return False
        pooled_item = self._convert_instance(def_id)
        self.equip_on_pool(slot, pooled_item)
        return True

    def equip_off(self, slot: EquipSlot) -> None:
        """アイテムの装備解除（消耗品の場合はスタック変換）"""
        target = self.get_slot(slot)
        if target is None:
            return
        _, plent_off = target
        plent_off.stat = ItemState.BAG
        self._equipped_items[slot] = None
        if plent_off.ins.param.item_type == ItemType.CONSUME:
            self._convert_stack(target)

        # 補正効果キャッシュを更新
        self.set_adjust_effect()

    def inherit_equips(self, target_chara) -> None:
        """装備品を他のキャラへ継承（プールの所有者書換）"""
        for slot, pooled_item in self._equipped_items.items():
            if pooled_item is None:
                continue
            di.ref.pl_item.transfer(pooled_item[0], ItemState.BAG)
            target_chara.equipments.equip_on_pool(slot, pooled_item)

    def use_consume(self, slot: EquipSlot):
        """装備中の消耗品を消費"""
        target = self.get_slot(slot)
        def_id = target[1].ins.param.def_id  # type: ignore

        # 装備から解除しスタックに変換
        self.equip_off(slot)

        # スタックから該当IDのアイテムを1つ削除
        di.ref.pl_stack.remove(def_id)

    def check_sacredweapon(self) -> bool:
        """神聖武器の装備確認※魔王討伐時の次フラグチェック用"""
        try:
            pl_weapon = self._equipped_items[EquipSlot.WEAPON]
            if pl_weapon[1].ins.param.def_id == ItemID.SACREDWEAPON:  # type: ignore
                return True
            else:
                return False
        except (ValueError, IndexError):
            return False

    def save_equip(self) -> dict:
        """セーブデータに保存するパラメタを辞書形式で返す"""
        equipped = {}
        for slot, item_ in self._equipped_items.items():
            if item_ is None:
                equipped[slot] = None
            else:
                equipped[slot] = item_[0]
        return equipped

    def load_equip(self, equips: dict) -> None:
        """装備単位のパラメタをロードデータから反映"""
        for slot, item_ in equips.items():
            if item_ is None:
                continue
            ent = di.ref.pl_item.get(item_)
            pl = (item_, ent)
            self.equip_on_pool(slot, pl)  # type: ignore
