"""
メニューモジュール：レベルアップ
"""

import logging
import pyxel as px
import service_locater as di
from const import SoundID, BONUS_POINT, BASE_PARAM, INITIAL_MAX_PARAM
from helper import upper_int_spaced
from gameutils.base.file.file_system import check_file, read_json
from gameutils.base.text.text_manager import shadowed_text
from gameutils.lib.window.window_base import Menu, Window, MenuYesNo, ExecResult, RsltPush
from gameutils.lib.window.window_protocol import WindowAction
from assets.asset_map import AssetID, AssetMap
from entity.character import Character
from .helper_build_status import build_params_dict

# ロギング設定
logger = logging.getLogger(__name__)

PRESET_PARAMETER: list[dict] = [
    {
        "name": "カスタム",
        "strength": BASE_PARAM,
        "arcane": BASE_PARAM,
        "endurance": BASE_PARAM,
        "speed": BASE_PARAM,
        "luck": BASE_PARAM,
    },
    {
        "name": "重戦士",
        "strength": 13,
        "arcane": 6,
        "endurance": 15,
        "speed": 6,
        "luck": 3,
    },
    {
        "name": "魔術師",
        "strength": 3,
        "arcane": 18,
        "endurance": 4,
        "speed": 10,
        "luck": 8,
    },
    {
        "name": "軽戦士",
        "strength": 12,
        "arcane": 3,
        "endurance": 10,
        "speed": 12,
        "luck": 6,
    },
    {
        "name": "祈祷師",
        "strength": 5,
        "arcane": 14,
        "endurance": 6,
        "speed": 5,
        "luck": 13,
    },
]


class MenuCharaMake(Menu):
    def __init__(self, hero: Character) -> None:
        path = check_file(AssetMap.get_assetpath(AssetID.DATA_PARAM))
        if path is None:
            errmsg = "パラメータ詳細ファイルが見つかりません"
            logger.critical(errmsg, exc_info=True)
            raise FileNotFoundError(errmsg)
        self.param_desc: list[str] = read_json(path)

        self.bonus_max = BONUS_POINT  # 振り分け可能ポイント
        self.assigned = 0  # 振り分け済ポイント

        self.hero = hero
        self.preset_index: int = 0  # プリセット選択状態 PRESET_PARAMETERのインデックス
        # # メニューウインドウのサイズ
        # gain_w = 128  # 上昇項目選択
        # menu_pos_x, menu_pos_y = Window._chip_size, 76
        # menu_shape = [1, 5]
        # super().__init__("basic", menu_pos_x, menu_pos_y, menu_shape, "MenuLevelup", gain_w)
        # self.cursor_row_offset += 2  # k8x12Sの縦長分対応
        # 情報表示ウインドウのサイズ
        param_w, param_h = 128, 128  # ステータス
        # gain_w = 128  # 上昇項目選択
        # padding = 2
        pos_x, pos_y = 7, 16
        menu_y_offset = 48

        # menu_pos = (pos_x, pos_y + param_h + padding)
        menu_shape = [1, 5]  #

        # メニュー本体はパラメータ側
        # super().__init__("basic", *menu_pos, menu_shape, "MenuLevelup", gain_w)
        self.item_list: list
        self.overview: list[str] = []
        self.build_status()
        super().__init__("basic", pos_x, pos_y + menu_y_offset, menu_shape, self.item_list)
        self.cursor_row_offset += 2  # k8x12Sの縦長分対応

        self.main_parame_window = Window("basic", pos_x, pos_y, param_w, param_h, "once")
        self.main_parame_window.message_list = self.overview
        # self.build_status()

        # ボーナスポイント現在値
        bonus_w, bonus_h = 112, 24
        offset = 2
        self.bonus_window = Window(
            "large",
            self.x + param_w + offset,
            pos_y,
            bonus_w,
            bonus_h,
            "hold",
        )
        self.set_bonuspoint_string()

        # パラメータ項目説明ウインドウ
        desc_w = 112
        self.desc_window = Window(
            "basic", self.x + param_w + offset, self.y, desc_w, self.height, "hold"
        )
        self.set_description_string()

        # プリセット選択状態ウインドウ
        preset_w, preset_h = 240, 24
        preset_x = 8
        self.preset_window = Window(
            "basic", preset_x, self.y + self.height + offset, preset_w, preset_h, "hold"
        )

        # YesNoダイアログ応答内容
        self.ans: dict[str, bool | None] = {"answer": None, "finished": False}

    def build_status(self) -> None:
        """ステータス表示内容の構築（ステータスのみ）"""
        # self.item_list = []
        # for key, param_text in build_params(self.hero, "current").items():
        #     if key in ("name", "exp", "hp", "mp"):
        #         self.overview[key] = param_text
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
        self.overview[:], self.item_list = build_params_dict(self.hero, "current")
        # self.main_parame_window.message_list = [self.overview]

    def set_bonuspoint_string(self) -> None:
        """残りボーナスポイント表示"""
        self.bonus_window.set_message(
            [f"残ポイント：{upper_int_spaced(self.bonus_max - self.assigned, 2)}"]
        )

    def set_description_string(self) -> None:
        """詳細ウインドウに表示する文字列を設定"""
        item_desc = self.param_desc[self.cursor_position[1]]
        text_area_width = self.desc_window.width - (Window._chip_size * 2)
        message_list = []
        start_row = 0
        for desc_string in item_desc:
            for i in range(0, len(desc_string) + 1):
                if (
                    self.desc_window.fontdata.font.text_width(  # type: ignore
                        desc_string[start_row : i + 1]
                    )
                    > text_area_width
                ):
                    message_list.append(desc_string[start_row:i])
                    start_row = i
            # 最後の残りを結合
            message_list.append(desc_string[start_row:i])  # type: ignore
        self.desc_window.set_message(message_list)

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

    def ask_confirm(self) -> RsltPush:
        return RsltPush(
            MenuYesNo,
            self.ans,
            [
                "パラメータ設定は これでよろしいですか？",
                "よろしければ ＨＰ・ＭＰの算出を開始します",
            ],
        )

    def move_cursor(self) -> bool:
        """キー入力に応じたカーソル移動とインデックス制御"""
        if self.inputkey.up():
            self.se.play(self.ui_se["CURSOR_VERTICAL"])
            self.cursor_position[1] = (self.cursor_position[1] - 1) % self.menu_shape[1]
            self.set_description_string()
            return True
        if self.inputkey.left():
            is_assigned = False
            match self.cursor_position[1]:
                case 0:
                    if self.hero.param.strength > BASE_PARAM:
                        is_assigned = True
                        self.hero.param.strength -= 1
                case 1:
                    if self.hero.param.arcane > BASE_PARAM:
                        is_assigned = True
                        self.hero.param.arcane -= 1
                case 2:
                    if self.hero.param.endurance > BASE_PARAM:
                        is_assigned = True
                        self.hero.param.endurance -= 1
                case 3:
                    if self.hero.param.speed > BASE_PARAM:
                        is_assigned = True
                        self.hero.param.speed -= 1
                case 4:
                    if self.hero.param.luck > BASE_PARAM:
                        is_assigned = True
                        self.hero.param.luck -= 1
            if is_assigned:
                self.preset_index = 0
                self.se.play(self.ui_se["DECIDE"])
                self.assigned = max(0, self.assigned - 1)
                self.set_bonuspoint_string()
                self.build_status()
                self.build_menu_items(self.item_list)
            else:
                self.se.play(SoundID.ERROR)

            return True
        if self.inputkey.down():
            self.se.play(self.ui_se["CURSOR_VERTICAL"])
            self.cursor_position[1] = (self.cursor_position[1] + 1) % self.menu_shape[1]
            self.set_description_string()
            return True
        if self.inputkey.right():
            if self.assigned < self.bonus_max:
                is_assigned = False
                match self.cursor_position[1]:
                    case 0:
                        if self.hero.param.strength < INITIAL_MAX_PARAM:
                            is_assigned = True
                            self.hero.param.strength += 1
                    case 1:
                        if self.hero.param.arcane < INITIAL_MAX_PARAM:
                            is_assigned = True
                            self.hero.param.arcane += 1
                    case 2:
                        if self.hero.param.endurance < INITIAL_MAX_PARAM:
                            is_assigned = True
                            self.hero.param.endurance += 1
                    case 3:
                        if self.hero.param.speed < INITIAL_MAX_PARAM:
                            is_assigned = True
                            self.hero.param.speed += 1
                    case 4:
                        if self.hero.param.luck < INITIAL_MAX_PARAM:
                            is_assigned = True
                            self.hero.param.luck += 1
                if is_assigned:
                    self.se.play(SoundID.DECIDE)
                    self.assigned = min(self.bonus_max, self.assigned + 1)
                    self.set_bonuspoint_string()
                    self.build_status()
                    self.build_menu_items(self.item_list)
                else:
                    self.se.play(SoundID.ERROR)
            else:
                self.se.play(SoundID.ERROR)
            return True
        return False

    def key_check(self) -> WindowAction:
        """キー入力の確認と応答"""
        if self.move_cursor():
            pass
        elif self.inputkey.decide():
            if self.bonus_max == self.assigned:
                self.se.play(SoundID.DECIDE)
                return WindowAction.EXECUTE
            else:
                self.se.play(SoundID.ERROR)
        elif self.inputkey.cancel():
            di.ref.scnmgr.previous_scene()
        elif self.inputkey.menu():
            self.preset_index = (self.preset_index + 1) % len(PRESET_PARAMETER)
            self.hero.param.strength = PRESET_PARAMETER[self.preset_index]["strength"]
            self.hero.param.arcane = PRESET_PARAMETER[self.preset_index]["arcane"]
            self.hero.param.endurance = PRESET_PARAMETER[self.preset_index]["endurance"]
            self.hero.param.speed = PRESET_PARAMETER[self.preset_index]["speed"]
            self.hero.param.luck = PRESET_PARAMETER[self.preset_index]["luck"]
            if self.preset_index > 0:
                self.assigned = BONUS_POINT
            else:
                self.assigned = 0
            self.set_bonuspoint_string()
            self.build_status()
            self.build_menu_items(self.item_list)
            self.se.play(SoundID.PAGE_LR)
        return WindowAction.CONTINUE

    def update(self) -> WindowAction:
        """更新"""
        if self.ans["finished"]:
            if self.ans["answer"]:
                return WindowAction.CLOSE
            elif self.ans["answer"] is False:
                self.ans["finished"] = False
                self.ans["answer"] = None
                self.assigned = 0
                self.hero.param.strength = BASE_PARAM
                self.hero.param.arcane = BASE_PARAM
                self.hero.param.endurance = BASE_PARAM
                self.hero.param.speed = BASE_PARAM
                self.hero.param.luck = BASE_PARAM
                self.preset_index = 0
                self.set_bonuspoint_string()
                self.build_status()
                self.build_menu_items(self.item_list)
                return WindowAction.CONTINUE
        RC = self.key_check()
        return RC

    def draw(self) -> None:
        """描画"""
        self.bonus_window.draw()
        self.bonus_window.draw_message(offset_x=2, offset_y=-2)
        self.desc_window.draw()
        self.desc_window.draw_message()
        self.preset_window.draw()
        self.preset_window.draw_message()
        self.main_parame_window.draw()
        self.main_parame_window.draw_message(offset_y=-3)
        self.draw_main()
        shadowed_text(
            self.preset_window.x,
            self.preset_window.y + self.preset_window.height,
            "メニューキー：プリセット切替",
            px.COLOR_LIGHT_BLUE,
            self.font,
        )
        for i, preset in enumerate(PRESET_PARAMETER):
            col = px.COLOR_LIGHT_BLUE
            if i == self.preset_index:
                col = px.COLOR_RED
            shadowed_text(
                self.preset_window.x + 16 + i * 44,
                self.preset_window.y + 6,
                preset["name"],
                col,
                self.font,
            )

        # member = self.hero
        # for i, y in enumerate(self.row_y_pos):
        #     match i:
        #         case 0:
        #             param = f"{
        #                 format_leftright(
        #                     upper_int_spaced(member.strength, 2),
        #                     f'（＋{upper_int_spaced(member.bonus_str, 1)}）',
        #                     14,
        #                 )
        #             }"
        #         case 1:
        #             param = f"{
        #                 format_leftright(
        #                     upper_int_spaced(member.arcane, 2),
        #                     f'（＋{upper_int_spaced(member.bonus_arc, 1)}）',
        #                     14,
        #                 )
        #             }"
        #         case 2:
        #             param = f"{
        #                 format_leftright(
        #                     upper_int_spaced(member.endurance, 2),
        #                     f'（＋{upper_int_spaced(member.bonus_end, 1)}）',
        #                     14,
        #                 )
        #             }"
        #         case 3:
        #             param = f"{
        #                 format_leftright(
        #                     upper_int_spaced(member.speed, 2),
        #                     f'（＋{upper_int_spaced(member.bonus_spd, 1)}）',
        #                     14,
        #                 )
        #             }"
        #         case 4:
        #             param = f"{
        #                 format_leftright(
        #                     upper_int_spaced(member.luck, 2),
        #                     f'（＋{upper_int_spaced(member.bonus_lck, 1)}）',
        #                     14,
        #                 )
        #             }"
        #     px.text(
        #         self.width - self.font.text_width(param) - Window._chip_size,  # type: ignore
        #         y + self.height - self.cursor_row_offset,
        #         param,  # type: ignore
        #         px.COLOR_WHITE,
        #         self.font,
        #     )  # type: ignore
        # self.desc_window.draw_message()
