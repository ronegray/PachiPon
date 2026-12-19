"""menu_status.py
メニューモジュール：ステータス
"""

import logging

import service_locater as di
from const import SoundID

from gameutils.lib.window.window_base import Menu, Window
from gameutils.lib.window.window_protocol import MENU_WINDOW_TYPE, WindowAction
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

    def build_status(self) -> None:
        member = di.ref.pt.get_member(self.member_index)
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
