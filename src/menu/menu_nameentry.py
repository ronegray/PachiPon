"""menu_nameentry.py
メニューモジュール：名前入力

"""

import logging
from random import choice
import pyxel as px
from gameutils.base.file.file_system import check_file, read_json
from gameutils.base.text.text_manager import FontManager, shadowed_text
from gameutils.lib.window.window_base import Menu, Window
from gameutils.lib.window.window_protocol import WindowAction
from const import APP_FPS, SoundID
from assets.asset_map import AssetID, AssetMap
import service_locater as di
# from entity.entity_param import EntityParam


# ロギング設定
logger = logging.getLogger(__name__)


class MenuNameEntry(Menu):
    def __init__(self) -> None:  # , name_package: list[str]):
        # # 名前引き渡し用キャラクタパラメータ
        # self.name_package: list[str] = name_package

        path = check_file(AssetMap.get_assetpath(AssetID.DATA_LETTER))
        if path is not None:
            self.name_chars = read_json(path)
        else:
            errmsg = "文字定義ファイルが見つかりません"
            logger.critical(errmsg, exc_info=True)
            raise FileNotFoundError(errmsg)
        menu_pos = (8, 8)
        menu_shape = [11, 9]
        super().__init__("basic", *menu_pos, menu_shape, self.name_chars[0])

        path = check_file(AssetMap.get_assetpath(AssetID.DATA_ALLYNAME))
        if path:
            self.candidate_name_list = [
                name for names in read_json(path).values() for name in names
            ]
        else:
            self.candidate_name_list = ["Ｊａｎｅ・ｄｏｅ", "Ｊｏｈｎ・ｄｏｅ"]
        self.max_name_length = 8
        self.prefix = "名前　：　"
        self.input_name_string = ""
        self.name_strings = self.prefix + self.input_name_string
        self.warning_counter: int = 0  # 注意メッセージの表示中カウンタ
        self.warning_frames: int = APP_FPS * 3  # 注意メッセージの表示フレーム数
        self.warning_message: str = ""  # 注意メッセージの内容
        self.warning_fontdata = FontManager.get_fontdata("large")
        if self.warning_fontdata.font is None:
            errmsg = "日本語フォントデータが定義されていません"
            logger.critical(errmsg, exc_info=True)
            raise TypeError(errmsg)

        # 名前表示ウインドウ
        name_w, name_h = 208, 24
        self.windows["sub"] = Window(
            "large",
            (px.width - name_w) // 2,
            (self.y + self.height + Window._chip_size),
            name_w,
            name_h,
            "sub",
        )
        self.cursor_row_offset += 2  # k8x12Sの縦長分対応

    def individual_update(self) -> None:
        # 名前文字列を更新
        if (
            px.frame_count % APP_FPS < APP_FPS // 2
            or len(self.input_name_string) == self.max_name_length
        ):
            self.windows["sub"].set_message([self.name_strings])
        else:
            self.windows["sub"].set_message([self.name_strings + "＿"])
        # 注意メッセージ表示カウンタ更新
        if self.warning_counter > 0:
            self.warning_counter -= 1

    def key_check(self) -> WindowAction:
        """キー入力の確認と応答"""
        if self.move_cursor():
            self.se.play(SoundID.CURSOR_VERTICAL)
        elif self.inputkey.decide():
            self.se.play(SoundID.DECIDE)
            self.add_letter()
        elif self.inputkey.cancel():
            self.se.play(SoundID.CANCEL)
            self.delete_letter()
        elif self.inputkey.menu():
            self.se.play(SoundID.PAGE_ARROW)
            self.input_name_string = choice(self.candidate_name_list)
            self.name_strings = self.prefix + self.input_name_string
        elif self.inputkey.start():
            self.se.play(SoundID.DECIDE)
            # 文字種３パターンのは矩形リストなので代表でindex0を使用
            pos_row = len(self.name_chars[0]) - 1
            pos_col = len(self.name_chars[0][-1]) - 1
            self.cursor_position = [pos_col, pos_row]
        return WindowAction.CONTINUE

    def add_letter(self) -> None:
        """入力名前文字列の末尾に追加"""
        pos_x, pos_y = self.cursor_position
        selected_item = self.menu_items[pos_y][pos_x]
        logger.info(selected_item)

        match selected_item.item_label:
            case "ED":
                if len(self.input_name_string) <= 0:
                    self.warning_counter = self.warning_frames
                    self.warning_message = "名前が入力されていません"
                    return
                else:
                    # self.name_strings.name = self.input_name_string
                    di.ref.scnmgr.next_scene("charamake", self.input_name_string)
                    return
            case "片":
                self.build_menu_items(self.name_chars[1])
                return
            case "英":
                self.build_menu_items(self.name_chars[2])
                return
            case "平":
                self.build_menu_items(self.name_chars[0])
                return
        tmpStr = self.input_name_string + selected_item.item_label
        if len(tmpStr) > self.max_name_length:
            self.warning_message = "名前の文字数は８文字が上限です"
            self.warning_counter = self.warning_frames
            return
        else:
            self.input_name_string += selected_item.item_label

        self.name_strings = self.prefix + self.input_name_string

    def delete_letter(self) -> None:
        """入力名前文字列の末尾を削除"""
        if len(self.input_name_string) == 0:
            di.ref.scnmgr.previous_scene(False)
            return
        else:
            tmpStr = self.input_name_string[:-1]
            self.input_name_string = tmpStr
            self.name_strings = self.prefix + self.input_name_string

    def draw(self):
        """描画"""

        self.windows["sub"].draw()
        self.windows["sub"].draw_message(offset_y=-2)
        self.windows["main"].draw()
        self.draw_main()
        shadowed_text(
            self.windows["sub"].x,
            self.windows["sub"].y + self.windows["sub"].height + self.cursor_row_offset,
            "決定キー：文字入力　キャンセルキー：文字削除\nED：名前確定\nスタートキー：カーソルをEDへ メニューキー：ランダム名",
            px.COLOR_LIGHT_BLUE,
            self.windows["main"].font,
        )
        if self.warning_counter > 0:
            msglen = (
                0
                if self.warning_fontdata.font is None
                else self.warning_fontdata.font.text_width(self.warning_message)
            )
            msg_pos_x = (px.width - msglen) / 2
            msg_pos_y = px.height - (self.warning_fontdata.height * 3)
            backoffset = 4
            px.rect(
                msg_pos_x - backoffset,
                msg_pos_y - backoffset,
                msglen + (backoffset * 2),
                self.warning_fontdata.height + (backoffset * 2),
                px.COLOR_BLACK,
            )
            shadowed_text(
                msg_pos_x,
                msg_pos_y,
                self.warning_message,
                px.COLOR_RED,
                self.warning_fontdata.font,
                px.COLOR_PURPLE,
            )
