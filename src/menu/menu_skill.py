"""
メニューモジュール：スキル使用

- 使用するスキルを選択
- 使用スキルのターゲットを選択
"""

import logging
from typing import Generator
import pyxel as px
from gameutils.lib.window.window_base import (
    Menu,
    Window,
    ExecResult,
    RsltContinue,
    RsltPush,
    RsltDiscard,
)
from const import SoundID
import service_locater as di
from entity.entity_context import EntityContext
from skill.skill_protocol import SkillDef, SkillTargetType
from command.command_base import CommandPackage, CommandBaseAction
from .helper_build_list import generate_item_list, set_actor_name, change_target_item


# ロギング設定
logger = logging.getLogger(__name__)


class MenuSelectSkillBattle(Menu):
    """行動サブメニュー：戦闘時使用スキル選択"""

    _list_rows: int = 8

    def __init__(
        self,
        ctx: EntityContext,
        ref_window: dict[str, int],
        command_package: CommandPackage,
    ):
        self.ctx = ctx
        self.command_package = command_package

        self.item_count: int = 0
        self.skill_list: list[list[dict[str, str | list]]] = []
        self.menu_shape: list = []
        generate_item_list(self)

        menu_pos = (ref_window["x"], ref_window["y"])
        menu_size = (
            (ref_window["w"], ref_window["h"]) if self.ctx.situation == "battle" else (104, 144)
        )
        super().__init__("basic", *menu_pos, self.menu_shape, self.skill_list, *menu_size)
        self.cursor_row_offset += 2  # k8x12Sの縦長分対応
        # """使用するスキルを選択データ取得と表示ウインドウの再定義"""
        self.member_index: int = 0

        if self.ctx.situation == "battle":
            info_height = 8 + 8 + 8  # 上枠＋フォント分8px + 下枠
            sub_pos = (0, ref_window["y"] - info_height)
            sub_size = (px.width, info_height)
        else:
            info_height = 8 + (16 * 3) + 8  # 上枠＋フォント分16px + 下枠
            sub_pos = (ref_window["x"], ref_window["y"] + self.height + 1)
            sub_size = (self.width, info_height)
        self.windows["sub"] = Window("basic", *sub_pos, *sub_size, "sub")

        # 戦闘コマンド記憶のセット
        if di.ref.conf.is_memory_cursor:
            if self.item_count > 0:
                logger.debug(f"items={self.menu_items}")
                logger.debug(f"last={self.ctx.actor.last_command}")  # type: ignore
                for r, menu_row in enumerate(self.menu_items):
                    for c, menu_col in enumerate(menu_row):
                        if (
                            menu_col.action_args[0].def_id
                            == self.ctx.actor.last_command["skill_id"]
                        ):  # type: ignore
                            self.cursor_position[0] = c
                            self.cursor_position[1] = r

        self.target_item: dict
        change_target_item(self)

        # # フィールド時は利用者名前ウインドウ
        # if self.ctx.situation == "field":
        #     namewindow_height = Window._chip_size + 16
        #     self.windows["sub2"] = Window(
        #         "basic",
        #         menu_pos[0],
        #         menu_pos[1] - namewindow_height,
        #         self.width,
        #         namewindow_height,
        #         "sub",
        #     )
        #     self.windows["sub2"].set_message([self.ctx.actor.param.name])

    def move_cursor(self) -> bool:
        """カーソル移動時に詳細ウインドウの内容を書き換える"""
        result = super().move_cursor()
        if result:
            change_target_item(self)
        return result

    def exec_menu(self) -> ExecResult:
        """選択メニュー項目の処理を実行"""
        pos_x, pos_y = self.cursor_position
        try:
            selected_item = self.menu_items[pos_y][pos_x]
        except IndexError:
            return RsltContinue()
        logger.debug(selected_item)

        if self.item_count == 0:
            return RsltContinue()
        if selected_item.menu_action is None:
            errmsg = f"メニューアクション関数が定義されていません：{selected_item.item_label}"
            logger.critical(errmsg, exc_info=True)
            raise ValueError(errmsg)

        result = selected_item.menu_action(*selected_item.action_args)

        return result

    def select_target(self, skill_def: SkillDef) -> ExecResult:
        """使用するスキルの情報を元にターゲット選択メニューを呼び出し"""
        if not self.ctx.actor.check_mp(skill_def.cost):
            self.windows["sub"].set_message(["ＭＰが足りません"])
            return RsltContinue()

        match self.ctx.situation:
            case "field":
                return RsltContinue()
            case "battle":
                from menu.menu_battle import MenuSelectBattleTarget

                # コマンドパッケージに選択内容登録
                from command.entity_battle_command import CastSpellBattle

                self.command_package.selected_action = CastSpellBattle
                self.command_package.target_type = skill_def.target_type  # type: ignore
                self.command_package.selected_args = {"skillinfo": skill_def}

                if skill_def.target_type in (
                    SkillTargetType.ALLIES,
                    SkillTargetType.ENEMIES,
                ):
                    return RsltDiscard()

                return RsltPush(
                    MenuSelectBattleTarget,
                    self.ctx,
                    {
                        "x": self.windows["main"].x,
                        "y": self.windows["main"].y,
                        "w": self.windows["main"].width,
                        "h": self.windows["main"].height,
                    },
                    self.command_package.target_type,
                )
            case _:
                return RsltContinue()


class MenuSelectSkillField(Menu):
    """行動サブメニュー：フィールド時使用スキル選択"""

    _list_rows: int = 8

    def __init__(
        self,
        ctx: EntityContext,
        ref_window: dict[str, int],
        command_package: CommandPackage,
    ):
        self.ctx = ctx
        self.command_package = command_package

        self.item_count: int = 0
        self.skill_list: list[list[dict[str, str | list]]] = []
        self.menu_shape: list = []
        generate_item_list(self)

        menu_pos = (ref_window["x"], ref_window["y"])
        menu_size = (104, 144)
        super().__init__("basic", *menu_pos, self.menu_shape, self.skill_list, *menu_size)
        self.cursor_row_offset += 2  # k8x12Sの縦長分対応

        self.member_index: int = 0

        # スキル詳細情報ウインドウ
        info_height = 8 + (16 * 3) + 8  # 上枠＋フォント分16px + 下枠
        sub_pos = (ref_window["x"], ref_window["y"] + self.height + 1)
        sub_size = (self.width, info_height)
        self.windows["sub"] = Window("basic", *sub_pos, *sub_size, "sub")

        self.target_item: dict
        change_target_item(self)

        # フィールド時は利用者名前ウインドウ
        namewindow_height = Window._chip_size + 16
        self.windows["sub2"] = Window(
            "basic",
            menu_pos[0],
            menu_pos[1] - namewindow_height,
            self.width,
            namewindow_height,
            "sub",
        )
        set_actor_name(self, self.windows["sub2"])

    def individual_update(self) -> None:
        """クラス固有の更新処理"""
        if self.ctx.situation == "battle":
            return

        def _update_list():
            set_actor_name(self, self.windows["sub2"])
            generate_item_list(self)
            self.build_menu_items(self.skill_list)
            change_target_item(self)

        if self.inputkey.LS():
            self.se.play(SoundID.PAGE_ARROW)
            self.member_index = (self.member_index - 1) % len(self.ctx.allies)
            _update_list()
        if self.inputkey.RS():
            self.se.play(SoundID.PAGE_ARROW)
            self.member_index = (self.member_index + 1) % len(self.ctx.allies)
            _update_list()

    def move_cursor(self) -> bool:
        """キー入力に応じたカーソル移動とインデックス制御"""
        result = False
        if self.inputkey.up():
            self.cursor_position[1] = (self.cursor_position[1] - 1) % self.menu_shape[1]
            result = True
        if self.inputkey.down():
            self.cursor_position[1] = (self.cursor_position[1] + 1) % self.menu_shape[1]
            result = True
        if result:
            change_target_item(self)
        return result

    def exec_menu(self) -> ExecResult:
        """選択メニュー項目の処理を実行"""
        pos_x, pos_y = self.cursor_position
        selected_item = self.menu_items[pos_y][pos_x]
        logger.debug(selected_item)

        if selected_item.menu_action is None:
            return RsltContinue()

        if selected_item.menu_action is None:
            errmsg = f"メニューアクション関数が定義されていません：{selected_item.item_label}"
            logger.critical(errmsg, exc_info=True)
            raise ValueError(errmsg)
        result = selected_item.menu_action(*selected_item.action_args)

        return result

    def select_target(self, skill_def: SkillDef) -> ExecResult:
        """使用するスキルの情報を元にターゲット選択メニューを呼び出し"""

        if not self.ctx.actor.check_mp(skill_def.cost):
            self.windows["sub"].set_message(["ＭＰが足りません"])
            return RsltContinue()

        from menu.menu_fieldtarget import MenuSelectFieldTarget

        # コマンドパッケージに選択内容登録
        self.command_package.selected_action = CastSpellField
        self.command_package.target_type = skill_def.target_type  # type: ignore
        self.command_package.selected_args = {"skillinfo": skill_def}

        if skill_def.target_type in (SkillTargetType.ALLIES, SkillTargetType.ENEMIES):
            return RsltDiscard()

        return RsltPush(
            MenuSelectFieldTarget,
            self.ctx,
            self.command_package.target_type,
        )


class CastSpellField(CommandBaseAction):
    """スキル効果発動用フィールドシーン向け共通クラス"""

    def _sequence_action(self) -> Generator[list, None, None]:
        """アイテム利用の殻"""

        self.skill_def: SkillDef = self.kwargs["sel_cmd_dict"]["skillinfo"]

        from command.skill_commands import skill_info_package, use_skill

        yield from use_skill(
            skill_info_package(
                command=self,
                skill_def=self.skill_def,
            )
        )
        return
