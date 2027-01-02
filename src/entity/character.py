"""
キャラクター本体モジュール
"""

from __future__ import annotations
from dataclasses import asdict
from gameutils.base.file.file_system import check_file, read_json
from assets.asset_map import AssetMap, AssetID
from item.item_protocol import PooledItem, WeaponType, ItemID, ItemState

from entity.entity_base import EntityBase
from entity.entity_param import EntityParam
from entity.equipments import Equips, EquipSlot
from entity.player_sprite import PlayerSprite, PlayerSpriteType
from skill.skill_protocol import SkillID
import service_locater as di


class Character(EntityBase):
    """ユーザキャラクタークラス"""

    _exp_table: list = []

    def __init__(
        self,
        param: EntityParam,
        sprite: PlayerSprite,
        chara_id: int = 0,
        sprite_type: PlayerSpriteType = PlayerSpriteType.HERO,
    ):
        super().__init__(param, sprite, chara_id)
        self.sprite_type = sprite_type
        self.equipments: Equips = Equips(self.chara_id)  # Equipmentsを初期化
        self.last_command: dict[str, str | int] = {"action": "", "skill_id": SkillID.DUMMY}

        # 経験値テーブルデータが無い場合は読み込み
        if not Character._exp_table:
            path = check_file(AssetMap.get_assetpath(AssetID.DATA_EXPTABLE))
            if path:
                data = read_json(path)
            else:
                data = [0, 1, 2]
            Character._exp_table = data

    def update_bonus(self) -> None:
        """能力値に影響する装備ボーナス値の更新"""
        self.multiplier = {
            "hp": max(1, self.equipments.get_adjust_effect(SkillID.GAIN_MAXHP)),
            "mp": max(1, self.equipments.get_adjust_effect(SkillID.GAIN_MAXMP)),
        }
        self.param_bonus = [
            int(self.equipments.get_adjust_effect(SkillID.GAIN_STR)),
            int(self.equipments.get_adjust_effect(SkillID.GAIN_ARC)),
            int(self.equipments.get_adjust_effect(SkillID.GAIN_END)),
            int(self.equipments.get_adjust_effect(SkillID.GAIN_SPD)),
            int(self.equipments.get_adjust_effect(SkillID.GAIN_LCK)),
        ]

    @property
    def next_exp(self) -> int:
        return int(self._exp_table[self.param.level] - self.param.exp)

    def get_equip(self, slot: EquipSlot) -> PooledItem | None:
        """装備中のアイテムを取得"""
        return self.equipments.get_slot(slot)

    def get_weapon_type(self) -> WeaponType:
        item = self.get_equip(EquipSlot.WEAPON)
        if item is None:
            return WeaponType.NONE
        else:
            weapon_type = (item[1].ins.param.def_id >> 4) & 0xF
            return WeaponType(weapon_type)

    @property
    def hitdice(self) -> int:
        """武器のダイス値を取得"""
        item = self.get_equip(EquipSlot.WEAPON)
        if item is None:
            return 1
        else:
            return item[1].ins.param.hitdice

    @property
    def defvalue(self) -> int:
        """防具の防御値を取得"""
        item = self.get_equip(EquipSlot.GUARDER)
        if item is None:
            return 0
        else:
            return item[1].ins.param.defvalue

    @property
    def magpenalty(self) -> int:
        """防具のペナルティ値を取得"""
        item = self.get_equip(EquipSlot.GUARDER)
        if item is None:
            return 0
        else:
            return item[1].ins.param.magpenalty

    @property
    def guard_type(self) -> int:
        """防御タイプによる減衰はプレイヤーには無し"""
        return 0b0000

    @property
    def weak_type(self) -> int:
        """プレイヤーには魔法弱点無し"""
        return 0b0000_0000

    def gain_exp(self, exp: int):
        """expの加算"""
        self.param.exp += exp

    def check_levelup(self) -> int:
        """レベルアップ判定ロジック"""
        up_count = 0
        for nextexp in self._exp_table[self.param.level :]:
            if self.param.exp >= nextexp:
                up_count += 1
            else:
                break
        return up_count

    def gain_parameter(self, target: str) -> None:
        """指定されたパラメタを加算"""
        val = getattr(self.param, target)
        if val is None:
            raise ValueError
        setattr(self.param, target, val + 1)

    def equip_default(self) -> None:
        """キャラ作成時のデフォルト装備を設定"""
        pl_item_w = di.ref.pl_item.create(def_id=ItemID.DAGGER, state=ItemState(self.chara_id))
        self.equipments.equip_on_pool(EquipSlot.WEAPON, pl_item_w)
        pl_item_g = di.ref.pl_item.create(def_id=ItemID.CLOTH, state=ItemState(self.chara_id))
        self.equipments.equip_on_pool(EquipSlot.GUARDER, pl_item_g)

    def inherit_equips(self, sender: Character) -> None:
        """装備セットを受け取って差し替え"""
        # デフォルト装備アイテムを削除
        pooled = self.equipments.get_slot(EquipSlot.WEAPON)
        self.equipments.equip_off(EquipSlot.WEAPON)
        di.ref.pl_item.destroy(pooled[0])  # type: ignore
        pooled = self.equipments.get_slot(EquipSlot.GUARDER)
        self.equipments.equip_off(EquipSlot.GUARDER)
        di.ref.pl_item.destroy(pooled[0])  # type: ignore
        # 受け取った装備セットの所有者を変更して差し替え
        received_equips = sender.equipments
        received_equips.change_owner(self.chara_id)
        self.equipments = received_equips

    def inherit_skills(self, sender: Character) -> None:
        """スキルセットを受け取って差し替え"""
        received_skills = sender.skills
        received_skills.change_owner(self.chara_id)
        self.skills = received_skills

    def save_character(self) -> list[dict]:
        """セーブデータに保存するパラメタを辞書形式で返す"""
        type_dict = {"sprite_type": self.sprite_type}
        param_dict = asdict(self.param)

        return [type_dict, param_dict]

    @classmethod
    def load_character(
        cls, char_id: int, memdata: list[dict], equips: dict, skills: set
    ) -> Character:
        """キャラクタ単位のパラメタをロードデータから反映"""
        # キャラクタ情報の生成とデータ反映
        char_x = 112  # 初期X座標(多分中央から動く事ない)
        char_y = 112  # 初期Y座標
        sprite = PlayerSprite(char_x, char_y, memdata[0]["sprite_type"])
        char_param = EntityParam(**memdata[1])
        char = cls(char_param, sprite, int(char_id), memdata[0]["sprite_type"])
        # キャラクタ装備
        for slot, pool_id in equips.items():
            if pool_id is None:
                continue
            pooled = di.ref.pl_item.get(pool_id)
            char.equipments._equipped_items[EquipSlot(slot)] = (pool_id, pooled)  # type: ignore
        # キャラクタスキル
        for skill_id in list(skills):
            char.skills.learn_skill(SkillID(skill_id))

        return char
