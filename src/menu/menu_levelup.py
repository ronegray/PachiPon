"""
メニューモジュール：レベルアップ
"""

import logging

# from helper import upper_int_spaced, format_leftright
from gameutils.lib.window.window_base import Menu, Window, MenuYesNo, ExecResult, RsltPush
from gameutils.lib.window.window_protocol import WindowAction
from entity.character import Character
from .helper_build_status import build_params_dict

# ロギング設定
logger = logging.getLogger(__name__)


class MenuLevelup(Menu):
    def __init__(self, member: Character, target: list[str]) -> None:
        self.member = member
        # 情報表示ウインドウのサイズ
        param_w, param_h = 128, 128  # ステータス
        # gain_w = 128  # 上昇項目選択
        # padding = 2
        pos_x, pos_y = 1, 1
        menu_y_offset = 48

        # menu_pos = (pos_x, pos_y + param_h + padding)
        menu_shape = [1, 5]  #

        # メニュー本体はパラメータ側
        # super().__init__("basic", *menu_pos, menu_shape, "MenuLevelup", gain_w)
        self.item_list: list = []
        self.overview: list[str] = []
        self.build_status()
        super().__init__("basic", pos_x, pos_y + menu_y_offset, menu_shape, self.item_list)
        self.cursor_row_offset += 2  # k8x12Sの縦長分対応

        self.windows["sub"] = Window("basic", pos_x, pos_y, param_w, param_h, "once")
        self.windows["sub"].message_list = self.overview
        # self.build_status()

        self.ans: dict[str, bool | None] = {"answer": None, "finished": False}
        self.target: list[str] = target

    def build_status(self) -> None:
        """ステータス表示内容の構築（ステータスのみ）"""
        # # # member = self.member
        # # # param = member.param

        # # # status_lines = f"{param.name}"
        # # # status_lines += f"\nレベル： {upper_int_spaced(param.level, 2)}"
        # # # status_lines += f"\n経験値： {upper_int_spaced(param.exp, 6)}"
        # # # status_lines += (
        # # #     f"\nＨ　Ｐ： {upper_int_spaced(param.hp, 3)}／{upper_int_spaced(param.max_hp, 3)}"
        # # # )
        # # # status_lines += (
        # # #     f"\nＭ　Ｐ： {upper_int_spaced(param.mp, 3)}／{upper_int_spaced(param.max_mp, 3)}"
        # # # )
        # # # status_lines += f"\n筋　力： {
        # # #     format_leftright(
        # # #         upper_int_spaced(member.strength, 3),
        # # #         f'（＋{upper_int_spaced(member.bonus_str, 1)}）',
        # # #         18,
        # # #     )
        # # # }"
        # # # status_lines += f"\n魔　力： {
        # # #     format_leftright(
        # # #         upper_int_spaced(member.arcane, 3),
        # # #         f'（＋{upper_int_spaced(member.bonus_arc, 1)}）',
        # # #         18,
        # # #     )
        # # # }"
        # # # status_lines += f"\n耐　久： {
        # # #     format_leftright(
        # # #         upper_int_spaced(member.endurance, 3),
        # # #         f'（＋{upper_int_spaced(member.bonus_end, 1)}）',
        # # #         18,
        # # #     )
        # # # }"
        # # # status_lines += f"\n速　度： {
        # # #     format_leftright(
        # # #         upper_int_spaced(member.speed, 3),
        # # #         f'（＋{upper_int_spaced(member.bonus_spd, 1)}）',
        # # #         18,
        # # #     )
        # # # }"
        # # # status_lines += f"\n幸　運： {
        # # #     format_leftright(
        # # #         upper_int_spaced(member.luck, 3),
        # # #         f'（＋{upper_int_spaced(member.bonus_lck, 1)}）',
        # # #         18,
        # # #     )
        # # # }"

        # # # self.windows["sub"].message_list = [status_lines]
        # # self.windows["sub"].message_list = [param
        # #                                     for param
        # #                                     in build_params(self.member, "current").values()]
        # overviews: dict = {}
        # for key, param_text in build_params(self.member, "current").items():
        #     if key in ("name", "exp", "hp", "mp"):
        #         overviews[key] = param_text
        #         continue
        #     self.item_list.append(
        #         [
        #             {
        #                 "id": f"{param_text.lstrip()}",
        #                 "action": "ask_confirm",
        #                 "args": [key],
        #             }
        #         ]
        #     )
        self.overview[:], self.item_list = build_params_dict(self.member, "current")
        # self.windows["sub"].message_list = [self.overview]

    def exec_menu(self) -> ExecResult:
        """選択メニュー項目の処理を実行"""
        pos_x, pos_y = self.cursor_position
        selected_item = self.menu_items[pos_y][pos_x]
        logger.info(selected_item)

        if selected_item.menu_action is None:
            errmsg = f"メニューアクション関数が定義されていません：{selected_item.item_label}"
            logger.critical(errmsg, exc_info=True)
            raise ValueError(errmsg)

        logger.info(f"選択メニュー実行：{self.menu_items[self.cursor_position[1]][0].item_label}")

        result = selected_item.menu_action()
        return result

    def update(self) -> WindowAction:
        """更新"""
        if self.ans["finished"]:
            if self.ans["answer"]:
                self.target.append(self.menu_items[self.cursor_position[1]][0].action_args[0])
                return WindowAction.CLOSE
            elif self.ans["answer"] is False:
                self.ans["answer"] = None
        RC = self.key_check()
        return RC

    def ask_confirm(self) -> RsltPush:
        return RsltPush(
            MenuYesNo,
            self.ans,
            [
                f"成長させるパラメータは『{self.menu_items[self.cursor_position[1]][0].item_label.rsplit('：')[0]}』でよろしいですか？"
            ],
        )

    def key_check(self) -> WindowAction:
        """キー入力の確認と応答"""
        if self.move_cursor():
            self.se.play(self.ui_se["CURSOR_VERTICAL"])
        elif self.inputkey.decide():
            self.se.play(self.ui_se["DECIDE"])
            return WindowAction.EXECUTE
        return WindowAction.CONTINUE

    def draw(self):
        """描画"""
        self.windows["sub"].draw()
        self.windows["sub"].draw_message(offset_y=-3)
        self.draw_main()
