"""
メニューモジュール：レベルアップ
"""

import logging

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
        pos_x, pos_y = 1, 1
        menu_y_offset = 48

        menu_shape = [1, 5]  #

        # メニュー本体はパラメータ側
        self.item_list: list = []
        self.overview: list[str] = []
        self.build_status()
        super().__init__("basic", pos_x, pos_y + menu_y_offset, menu_shape, self.item_list)
        self.cursor_row_offset += 2  # k8x12Sの縦長分対応

        self.windows["sub"] = Window("basic", pos_x, pos_y, param_w, param_h, "once")
        self.windows["sub"].message_list = self.overview

        self.ans: dict[str, bool | None] = {"answer": None, "finished": False}
        self.target: list[str] = target

    def build_status(self) -> None:
        """ステータス表示内容の構築（ステータスのみ）"""
        self.overview[:], self.item_list = build_params_dict(self.member, "current")

    def exec_menu(self) -> ExecResult:
        """選択メニュー項目の処理を実行"""
        pos_x, pos_y = self.cursor_position
        selected_item = self.menu_items[pos_y][pos_x]
        logger.debug(selected_item)

        if selected_item.menu_action is None:
            errmsg = f"メニューアクション関数が定義されていません：{selected_item.item_label}"
            logger.critical(errmsg, exc_info=True)
            raise ValueError(errmsg)

        logger.debug(f"選択メニュー実行：{self.menu_items[self.cursor_position[1]][0].item_label}")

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
