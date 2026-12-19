"""menu_status.py
メニューモジュール：ステータス
"""

import logging

# import pyxel as px
import service_locater as di
from const import SoundID

# from helper import upper_int_spaced, upper_int_zeroed, upper_int
from gameutils.lib.window.window_base import Menu, Window
from gameutils.lib.window.window_protocol import MENU_WINDOW_TYPE, WindowAction

# from skill.skill_protocol import SkillType
# from entity.equipments import EquipSlot
from .helper_build_status import build_params, build_equips
from .helper_build_list import skill_texts

# ロギング設定
logger = logging.getLogger(__name__)


class MenuStatus(Menu):
    def __init__(self) -> None:
        # 情報表示ウインドウのサイズ
        param_w, param_h = 128, 128  # ステータス
        equip_w, equip_h = 128, 112  # 装備
        skill_w, skill_h = 104, 144  # 習得スキル
        padding = 2
        pos_x, pos_y = 1, 1

        self.windows: dict[MENU_WINDOW_TYPE, Window] = {}
        self.windows["sub"] = Window("basic", pos_x, pos_y, param_w, param_h, "once")
        self.windows["sub2"] = Window(
            "basic",
            pos_x,
            pos_y + param_h + padding,
            equip_w,
            equip_h,
            "once",
        )
        self.windows["sub3"] = Window(
            "basic",
            pos_x + param_w + padding,
            pos_y,
            skill_w,
            skill_h,
            "once",
        )
        # デフォルト表示は先頭メンバー
        self.member_index: int = di.ref.pt.get_top_index()
        self.build_status()

        self.inputkey = self.windows["sub"].inputkey

        self.skill_def_list: list

    # def build_status(self) -> None:
    #     """ステータス表示内容の構築（装備含む）"""
    #     member = di.ref.pt.get_member(self.member_index)
    #     param = member.param

    #     # メインステータス
    #     # status_lines = f"{param.name}"
    #     # status_lines += f"\nレベル： {upper_int_spaced(param.level, 2)}"
    #     status_lines = f"{param.name:　<8}　　Ｌｖ{upper_int_zeroed(param.level, 2)}"
    #     status_lines += f"\n{upper_int_spaced(member.next_exp, 8) + 'expでLvUP'}"
    #     status_lines += (
    #         f"\n　Ｈ　Ｐ　{upper_int_spaced(param.hp, 3)}／{upper_int_spaced(param.max_hp, 3)}"
    #     )
    #     status_lines += (
    #         f"\n　Ｍ　Ｐ　{upper_int_spaced(param.mp, 3)}／{upper_int_spaced(param.max_mp, 3)}"
    #     )
    #     # status_lines += f"\n　筋　力： {
    #     #     format_leftright(
    #     #         upper_int_spaced(member.strength, 3),
    #     #         f'（＋{upper_int_spaced(member.bonus_str, 1)}）',
    #     #         16,
    #     #     )
    #     # }"
    #     status_lines += f"\n　筋　力： {upper_int_spaced(member.strength, 3)}（＋{upper_int(member.bonus_str)}）"
    #     status_lines += (
    #         f"\n　魔　力： {upper_int_spaced(member.arcane, 3)}（＋{upper_int(member.bonus_arc)}）"
    #     )
    #     status_lines += f"\n　耐　久： {upper_int_spaced(member.endurance, 3)}（＋{upper_int(member.bonus_end)}）"
    #     status_lines += (
    #         f"\n　速　度： {upper_int_spaced(member.speed, 3)}（＋{upper_int(member.bonus_spd)}）"
    #     )
    #     status_lines += (
    #         f"\n　幸　運： {upper_int_spaced(member.luck, 3)}（＋{upper_int(member.bonus_lck)}）"
    #     )
    #     self.windows["sub"].message_list = [status_lines]

    #     # 装備項目の構築
    #     slots = [
    #         (EquipSlot.WEAPON, "武　器"),
    #         (EquipSlot.GUARDER, "防　具"),
    #         (EquipSlot.ACCESSORY_1, "装飾１"),
    #         (EquipSlot.ACCESSORY_2, "装飾２"),
    #         (EquipSlot.CONSUME_1, "消費１"),
    #         (EquipSlot.CONSUME_2, "消費２"),
    #     ]
    #     equip_lines = ""
    #     attack_pow = 0
    #     defend_pow = 0
    #     magpenalty = 0
    #     for slot, label in slots:
    #         pooled_item = member.equipments.get_slot(slot)
    #         if pooled_item is None:
    #             item_name = "なし"
    #         else:
    #             _, plent = pooled_item
    #             item_name = plent.ins.param.name
    #             if slot == EquipSlot.WEAPON:
    #                 attack_pow = plent.ins.param.expect_damage
    #             elif slot == EquipSlot.GUARDER:
    #                 defend_pow = plent.ins.param.defvalue
    #                 magpenalty = plent.ins.param.magpenalty
    #         equip_lines += f"　{label}： {item_name}\n"
    #     equip_lines += f"　　攻撃：{upper_int_spaced(attack_pow, 2)}\n　　防御：{upper_int_spaced(defend_pow, 2)}　魔法阻害：{upper_int_spaced(magpenalty, 1)}"
    #     self.windows["sub2"].message_list = [equip_lines]

    #     # スキル項目の構築
    #     skill_lines = ""
    #     for skill_def in member.skills.get_learned_skill_def("system"):
    #         skill_lines += f"　{skill_def.name}\n"

    #     self.windows["sub3"].message_list = [skill_lines]
    def build_status(self) -> None:
        member = di.ref.pt.get_member(self.member_index)
        # self.windows["sub"].message_list = ["".join([f"{param}\n" for param in build_params(member, "next").values()])]
        self.windows["sub"].message_list = [
            param for param in build_params(member, "next").values()
        ]
        self.windows["sub2"].message_list = [slot for slot in build_equips(member).values()]
        self.skill_def_list = member.skills.get_learned_skill_def()
        self.windows["sub3"].message_list = [
            f"　{skill_texts(skill_def)}" for skill_def in self.skill_def_list
        ]

    def update(self) -> WindowAction:
        """キー入力の確認と応答"""
        if self.inputkey.decide() or self.inputkey.cancel():
            return WindowAction.DISCARD
        if self.inputkey.LS():
            self.se.play(SoundID.PAGE_ARROW)
            self.member_index = (self.member_index - 1) % di.ref.pt.get_member_count()
            self.build_status()
        if self.inputkey.RS():
            self.se.play(SoundID.PAGE_ARROW)
            self.member_index = (self.member_index + 1) % di.ref.pt.get_member_count()
            self.build_status()
        return WindowAction.CONTINUE

    def draw(self):
        """描画"""
        self.windows["sub"].draw()
        self.windows["sub"].draw_message(offset_y=-3)
        self.windows["sub2"].draw()
        self.windows["sub2"].draw_message(offset_y=-3)
        self.windows["sub3"].draw()
        self.windows["sub3"].draw_message()
        # for i, skill_def in enumerate(self.skill_def_list):
        #     match skill_def.skill_type:
        #         case SkillType.SACRED:
        #             u = 0
        #         case SkillType.CURSE:
        #             u = 8
        #         case SkillType.FIRE:
        #             u = 16
        #         case SkillType.ICE:
        #             u = 24
        #         case SkillType.BOLT:
        #             u = 32
        #         case SkillType.MIND:
        #             u = 40
        #         case SkillType.SHOCK:
        #             u = 48
        #         case SkillType.LIGHT:
        #             u = 56
        #         case _:
        #             u = 0
        #     px.blt(self.windows["sub3"].x + 8,
        #            self.windows["sub3"].y + 11 + (i*13),
        #            0,
        #            72+u, 16, 8, 8, colkey=px.COLOR_BLACK)
