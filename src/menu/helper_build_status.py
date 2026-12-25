from __future__ import annotations
from typing import TYPE_CHECKING, Literal
from helper import upper_int_spaced, upper_int_zeroed, upper_int
from entity.equipments import EquipSlot

if TYPE_CHECKING:
    from entity.character import Character

EXP_MODE = Literal["next", "current"]


def build_params(member: Character, exp_mode: EXP_MODE) -> dict[str, str]:
    """ステータス表示内容の構築"""
    param = member.param
    status_dicts: dict = {}

    # メインステータス
    status_dicts["name"] = f"{param.name:　<8}　　Ｌｖ{upper_int_zeroed(param.level, 2)}"
    match exp_mode:
        case "next":
            status_dicts["exp"] = f"{upper_int_spaced(member.next_exp, 9) + 'expでLvUP'}"
        case "current":
            status_dicts["exp"] = f"{upper_int_spaced(member.param.exp, 10) + 'exp'}"
    status_dicts["hp"] = (
        f"　Ｈ　Ｐ　{upper_int_spaced(param.hp, 3)}／{upper_int_spaced(param.max_hp, 3)}"
    )
    status_dicts["mp"] = (
        f"　Ｍ　Ｐ　{upper_int_spaced(param.mp, 3)}／{upper_int_spaced(param.max_mp, 3)}"
    )

    status_dicts["strength"] = (
        f"　筋　力： {upper_int_spaced(member.strength, 3)}（＋{upper_int(member.bonus_str)}）"
    )
    status_dicts["arcane"] = (
        f"　魔　力： {upper_int_spaced(member.arcane, 3)}（＋{upper_int(member.bonus_arc)}）"
    )
    status_dicts["endurance"] = (
        f"　耐　久： {upper_int_spaced(member.endurance, 3)}（＋{upper_int(member.bonus_end)}）"
    )
    status_dicts["speed"] = (
        f"　速　度： {upper_int_spaced(member.speed, 3)}（＋{upper_int(member.bonus_spd)}）"
    )
    status_dicts["luck"] = (
        f"　幸　運： {upper_int_spaced(member.luck, 3)}（＋{upper_int(member.bonus_lck)}）"
    )

    return status_dicts


def build_params_dict(member: Character, exp_mode: EXP_MODE) -> tuple[list[str], list[dict]]:
    """メニュー項目用辞書タイプのパラメータを取得"""
    item_list: list = []
    overviews: dict = {}
    for key, param_text in build_params(member, exp_mode).items():
        if key in ("name", "exp", "hp", "mp"):
            overviews[key] = param_text
            continue
        item_list.append(
            [
                {
                    "id": f"{param_text.lstrip()}",
                    "action": "ask_confirm",
                    "args": [key],
                }
            ]
        )
    overview = f"{overviews['name']}\n{overviews['exp']}\n{overviews['hp']}\n{overviews['mp']}\n"
    return [overview], item_list


def build_equips(member: Character) -> dict[EquipSlot | str, str]:
    """装備表示内容の構築"""
    slots = [
        (EquipSlot.WEAPON, "武　器"),
        (EquipSlot.GUARDER, "防　具"),
        (EquipSlot.ACCESSORY_1, "装飾１"),
        (EquipSlot.ACCESSORY_2, "装飾２"),
        (EquipSlot.CONSUME_1, "消費１"),
        (EquipSlot.CONSUME_2, "消費２"),
    ]
    equip_dicts: dict = {}
    attack_pow = 0
    defend_pow = 0
    magpenalty = 0
    for slot, label in slots:
        pooled_item = member.equipments.get_slot(slot)
        if pooled_item is None:
            item_name = "なし"
        else:
            _, plent = pooled_item
            item_name = plent.ins.param.name
            if slot == EquipSlot.WEAPON:
                attack_pow = plent.ins.param.expect_damage
            elif slot == EquipSlot.GUARDER:
                defend_pow = plent.ins.param.defvalue
                magpenalty = plent.ins.param.magpenalty
        equip_dicts[slot] = f"　{label}： {item_name}"
    equip_dicts["overview1"] = (
        f"　　攻撃：{upper_int_spaced(attack_pow, 2)}　回数：{upper_int_spaced(member.attack_count, 2)}"
    )
    equip_dicts["overview2"] = (
        f"　　防御：{upper_int_spaced(defend_pow, 2)}　魔法阻害：{upper_int(magpenalty)}"
    )

    return equip_dicts


def build_skill(member: Character) -> list[str]:
    """スキル表示内容の構築"""
    # スキル項目の構築
    skill_lines = ""
    for skill_def in member.skills.get_learned_skill_def("system"):
        skill_lines += f"　{skill_def.name}\n"

    return [skill_lines]
