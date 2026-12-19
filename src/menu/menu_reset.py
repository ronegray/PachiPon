"""menu_reset.py
メニューモジュール：タイトル
"""

import logging
import pyxel as px
from init_state import ios
from gameutils.lib.window.window_base import Menu, ExecResult, RsltContinue
import service_locater as di

# ロギング設定
logger = logging.getLogger(__name__)


class MenuReset(Menu):
    def __init__(self):
        menu_pos = (86, 98)
        menu_shape = [1, 3]
        super().__init__("basic", *menu_pos, menu_shape, "MenuReset")
        self.cursor_row_offset += 2  # k8x12Sの縦長分対応

    # def key_check(self) -> WindowAction:
    #     """キー入力の確認と応答"""
    #     if self.move_cursor():
    #         self.se.play(self.ui_se["CURSOR_VERTICAL"])
    #     elif self.inputkey.decide():
    #         self.se.play(self.ui_se["DECIDE"])
    #         return WindowAction.EXECUTE
    #     return WindowAction.CONTINUE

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
        selected_item.menu_action(*selected_item.action_args)

        return RsltContinue()

    def draw(self):
        """メニューウインドウを描画しない"""
        self.draw_main()

    def to_previous(self):
        """元の画面にもどる"""
        di.ref.cmdmgr.pause_command(False)  # コマンド実行抑止解除
        di.ref.sndmgr.pause_music(False)  # BGM再開
        di.ref.scnmgr.previous_scene(False)

    def to_title(self):
        """タイトル画面への不可逆遷移"""
        # di.ref.cmdmgr.clear_commands()
        ios(True)
        # パーティー用情報ウィンドウ定義
        di.ref.pt.generate_pt_window()

        di.ref.cmdmgr.pause_command(False)  # コマンド実行抑止解除
        di.ref.scnmgr.change_scene("title")

    def to_exit(self):
        """ゲーム終了"""
        px.quit()
