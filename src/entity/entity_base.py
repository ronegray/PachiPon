"""
エンティティ基底モジュール

エンティティの基本的な機能を提供する
- ID識別
- パラメータ群の保持
- スプライトインスタンスの保持
- スキルインスタンスの保持
"""

import logging
from abc import ABC, abstractmethod
from helper import diceroll
from skill.skill_protocol import SkillDef, SkillType, DebuffType
from skill.skills import Skills
from item.item_protocol import WeaponType
from entity.base_sprite import BaseSprite
from entity.entity_param import EntityParam


# ロギング設定
logger = logging.getLogger(__name__)


class EntityBase(ABC):
    """エンティティ基底クラス"""

    _critical_threshold: int = 10  # クリティカル判定閾値

    def __init__(self, param: EntityParam, sprite: BaseSprite, chara_id: int = 0):
        self.param: EntityParam = param
        self.sprite: BaseSprite = sprite
        self.chara_id: int = chara_id
        self.skills: Skills = Skills(self.chara_id)
        # ステータスボーナスの表現
        self.multiplier: dict[str, float] = {"hp": 1.0, "mp": 1.0}  # hp,mp倍率
        self.param_bonus: list[int] = [0, 0, 0, 0, 0]  # str,arc,end,spd,lck
        self.reduce_dice: int = 0  # ダイスマイナスデバフの効果
        # 状態フラグ・パラメタ
        self.defend_rate: int = 1  # 防御時は2として防御体勢を表現する係数
        self.critical_rate: int = 2  # クリティカルダメージの倍率
        self.debuff_list: dict[DebuffType, int] = {}  # デバフ, 解除ロール目標値

    # パラメータ類
    @property
    def max_hp(self) -> int:
        return int(self.param.max_hp * self.multiplier["hp"])

    @property
    def max_mp(self) -> int:
        return int(self.param.max_mp * self.multiplier["mp"])

    @property
    def strength(self) -> int:
        return int(self.param.strength + self.param_bonus[0])

    @property
    def arcane(self) -> int:
        return int(self.param.arcane + self.param_bonus[1])

    @property
    def endurance(self) -> int:
        return int(self.param.endurance + self.param_bonus[2])

    @property
    def speed(self) -> int:
        return int(self.param.speed + self.param_bonus[3])

    @property
    def luck(self) -> int:
        return int(self.param.luck + self.param_bonus[4])

    @property
    def attack_count(self) -> int:
        T = self.param.level + (self.bonus_str + self.bonus_spd) // 2
        return 1 + max(0, (T - 1) // 5)

    # 装備効果を含めたパラメータから算出する能力値ボーナス
    @property
    def bonus_str(self) -> int:
        return self.strength // 6

    @property
    def bonus_arc(self) -> int:
        return self.arcane // 6

    @property
    def bonus_end(self) -> int:
        return self.endurance // 6

    @property
    def bonus_spd(self) -> int:
        return self.speed // 6

    @property
    def bonus_lck(self) -> int:
        return self.luck // 6

    @property
    def is_alive(self) -> bool:
        """生死判定"""
        return self.param.hp > 0

    @property
    @abstractmethod
    def hitdice(self) -> int:
        """敵味方で異なる為個別に実装"""
        ...

    @property
    @abstractmethod
    def defvalue(self) -> int:
        """敵味方で異なる為個別に実装"""
        ...

    @property
    @abstractmethod
    def magpenalty(self) -> int:
        """敵味方で異なる為個別に実装"""
        ...

    @property
    @abstractmethod
    def guard_type(self) -> int:
        """敵味方で異なる為個別に実装"""
        ...

    @property
    @abstractmethod
    def weak_type(self) -> int:
        """敵味方で異なる為個別に実装"""
        ...

    def increase_hp(self, val: int) -> int:
        """HP加算"""
        real_val = min(val, self.max_hp - self.param.hp)
        self.param.hp += real_val
        return real_val

    def decrease_hp(self, val: int) -> int:
        """HP減算"""
        real_val = min(val, self.param.hp)
        self.param.hp -= real_val
        return real_val

    def instant_kill(self) -> None:
        """即死"""
        self.param.hp = 0

    def increase_mp(self, val: int) -> int:
        """MP加算"""
        real_val = min(val, self.max_mp - self.param.mp)
        self.param.mp += real_val
        return real_val

    def decrease_mp(self, val: int) -> int:
        """MP減算(外部からの強制)"""
        real_val = min(val, self.param.mp)
        self.param.mp -= real_val
        return real_val

    def use_mp(self, cost: int) -> bool:
        """MP減算(意図した利用)"""
        if self.param.mp < cost:
            return False
        self.param.mp -= cost
        return True

    def check_mp(self, cost: int) -> bool:
        """MP消費可能チェック"""
        return self.param.mp >= cost

    def attackroll_offence(self) -> int:
        """命中ロール：攻撃側"""
        return (
            diceroll(max(max(self.bonus_str, self.bonus_spd), 1))
            + self.bonus_lck
            - self.reduce_dice
        )

    def attackroll_defence(self) -> int:
        """命中ロール：防御側"""
        return (self.bonus_spd + self.bonus_lck + self.param.level // 3) * self.defend_rate

    def get_critical_rate(self, diff: int) -> int:
        """クリティカル判定後、クリティカル倍率を取得"""
        cnt = diff // 6
        while cnt > 0:
            if (diceroll(2) - self.reduce_dice) > EntityBase._critical_threshold:
                return self.critical_rate
            cnt -= 1
        return 1

    def damageroll_melee(self) -> tuple[int, int]:
        """近接ダメージ計算"""
        dice = max(1, self.hitdice)
        return (dice, diceroll(dice) + self.strength - self.reduce_dice)

    def suppress_damage_melee(self) -> int:
        """近接ダメージの防御による相殺値"""
        return (self.defvalue) * self.defend_rate

    def castroll(self, dc: int) -> bool:
        """魔法発動ロール"""
        disturb_mind = 3 if self.debuff_list.get(DebuffType.DISTURB_MIND, None) else 0
        return (
            diceroll(max(1, self.bonus_arc))
            - (dc + self.magpenalty)
            - disturb_mind
            - self.reduce_dice
        ) > 0

    def registroll(self, debuff_id: DebuffType, dc: int) -> bool:
        """効果抵抗ロール"""
        match debuff_id:
            # 魔力ロール
            case DebuffType.REDUCE_DICEVALUE | DebuffType.DISTURB_MIND | DebuffType.CHARM_PERSON:
                dice = diceroll(self.bonus_arc)
            # 頑健ロール
            case DebuffType.POISON_DAMAGE | DebuffType.FALL_ASLEEP | DebuffType.INITIATIVE_ZERO:
                dice = diceroll(self.bonus_end)
            # 幸運ロール
            case DebuffType.STONE_HOLD | DebuffType.DISRUPT_UNDEAD:
                dice = diceroll(self.bonus_lck)
        return (dice - self.reduce_dice) >= dc

    def activate_debuff(self, debuff_id: DebuffType, target: int) -> None:
        """デバフ効果の設定"""
        self.debuff_list[debuff_id] = target
        self.reduce_dice = 1 if debuff_id == DebuffType.REDUCE_DICEVALUE else self.reduce_dice

    def deactivate_debuff(self, debuff_id: DebuffType) -> None:
        """デバフ効果の解除"""
        self.debuff_list.pop(debuff_id, None)
        self.reduce_dice = 0 if debuff_id == DebuffType.REDUCE_DICEVALUE else self.reduce_dice

    def recoverroll(self) -> list[DebuffType]:
        """デバフからの回復ロール"""
        result = []
        for debuff_id, dc in self.debuff_list.items():
            # イニシアチブは自動回復
            if debuff_id == DebuffType.INITIATIVE_ZERO:
                result.append(debuff_id)
                continue
            # 毒と石化は自動回復しない
            elif debuff_id in (DebuffType.POISON_DAMAGE, DebuffType.STONE_HOLD):
                continue
            elif self.registroll(debuff_id, dc):
                result.append(debuff_id)
        if len(result) > 0:
            for debuff_id in result:
                self.deactivate_debuff(debuff_id)
        return result

    def fullrecover(self) -> None:
        """全快"""
        self.param.hp = self.max_hp
        self.param.mp = self.max_mp
        self.clear_all_debuff()

    def clear_all_debuff(self) -> None:
        """デバフ全解除"""
        self.debuff_list.pop(DebuffType.POISON_DAMAGE, None)
        self.debuff_list.pop(DebuffType.STONE_HOLD, None)
        self.clear_battle_debuff()

    def clear_battle_debuff(self) -> None:
        """一部デバフは戦闘終了で回復"""
        self.deactivate_debuff(DebuffType.REDUCE_DICEVALUE)
        self.debuff_list.pop(DebuffType.FALL_ASLEEP, None)
        self.debuff_list.pop(DebuffType.DISTURB_MIND, None)
        self.debuff_list.pop(DebuffType.CHARM_PERSON, None)
        self.debuff_list.pop(DebuffType.INITIATIVE_ZERO, None)

    def damageroll_skill(self, skill_def: SkillDef) -> int:
        """魔法ダメージ計算（呼び出し）"""
        return self.skills.calc_damage(
            int(skill_def.effect_value) + self.bonus_arc - self.reduce_dice
        )

    def suppress_damage_skill(self) -> int:
        """魔法ダメージの防御による相殺値"""
        return (self.bonus_arc) * self.defend_rate

    def defend(self, sw: bool = True) -> None:
        """防御体勢変更"""
        if sw:
            self.defend_rate = 2
        else:
            self.defend_rate = 1

    def calc_guard_rate(self, attack_type: int = -1) -> float:
        """近接ダメージ相性率率計算 ※エネミー用シグネチャ"""
        return 1.0

    def calc_weak_rate(self, skill_type: SkillType = SkillType.NONE) -> float:
        """呪文ダメージ相性率率計算 ※エネミー用シグネチャ"""
        return 1.0

    def get_weapon_type(self) -> WeaponType:
        """武器種取得　※プレイヤーキャラ用シグネチャ"""
        return WeaponType.NONE

    def gain_parameter(self, target: str) -> None:
        """レベルアップ時のパラメタ上昇　※プレイヤーキャラ用シグネチャ"""
