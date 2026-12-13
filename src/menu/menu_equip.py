"""menu_equip.py
メニューモジュール：装備変更
- 変更する装備スロット（部位）を選択
- 選択したスロットに合致するアイテムの一覧から、装備を変更
- 変更処理は選択ユーザが保持するequipments.Equipsクラスの責務として実行
"""

import logging
import pyxel as px
from const import SoundID
import service_locater as di
from gameutils.base.text.text_manager import shadowed_text
from gameutils.lib.window.window_base import (
    Menu,
    Window,
    ExecResult,
    RsltPush,
    RsltPop,
    RsltContinue,
)
from gameutils.lib.window.window_protocol import WindowAction
from item.item_protocol import ItemState, ItemType
from entity.equipments import EquipSlot
from helper import upper_int_spaced, format_leftright
from .helper_build_status import build_params, build_equips

# ロギング設定
logger = logging.getLogger(__name__)


class MenuSelectEquipSlot(Menu):
    """装備スロット選択メニュー"""

    def __init__(self, parent: Menu) -> None:
        # 情報表示ウインドウのサイズ
        param_w, param_h = 128, 128  # ステータス
        equip_w, equip_h = 128, 112  # 装備
        padding = 2
        # pos_x = parent.x + Window._chip_size
        # pos_y = parent.y + Window._chip_size
        pos_x, pos_y = 1, 1

        menu_pos = (pos_x, pos_y + param_h + padding)
        menu_shape = [1, 6]  # 武器、防具、アクセx2、消耗品x2の6スロット
        self.item_list: list = []
        self.member_index: int = di.ref.pt.get_top_index()
        self.overview: list[str] = ["", ""]
        self.generate_item_list()

        # メニュー本体は装備一覧がわ
        super().__init__("basic", *menu_pos, menu_shape, self.item_list, equip_w, equip_h)
        self.cursor_row_offset += 2  # k8x12Sの縦長分対応
        self.windows["main"].message_list = self.overview

        self.windows["sub"] = Window("basic", pos_x, pos_y, param_w, param_h, "once")
        self.build_status()

    def generate_item_list(self):
        """メニューアイテム生成"""
        self.item_list.clear()
        member = di.ref.pt.get_member(self.member_index)
        # # 装備項目の構築
        # slots = [
        #     (EquipSlot.WEAPON, "武　器"),
        #     (EquipSlot.GUARDER, "防　具"),
        #     (EquipSlot.ACCESSORY_1, "装飾１"),
        #     (EquipSlot.ACCESSORY_2, "装飾２"),
        #     (EquipSlot.CONSUME_1, "消費１"),
        #     (EquipSlot.CONSUME_2, "消費２"),
        # ]
        # for slot, label in slots:
        #     pooled_item = member.equipments.get_slot(slot)
        #     if pooled_item is None:
        #         item_name = "なし"
        #     else:
        #         _, plent = pooled_item
        #         item_name = plent.ins.param.name
        #     self.item_list.append(
        #         [
        #             {
        #                 "id": f"{label}： {item_name}",
        #                 "action": "equip_item",
        #                 "args": [slot],
        #             }
        #         ]
        #     )
        equips = build_equips(member)
        for slot, label in equips.items():
            if slot in ("overview1", "overview2"):
                continue
            self.item_list.append(
                [
                    {
                        "id": f"{label.lstrip()}",
                        "action": "equip_item",
                        "args": [slot],
                    }
                ]
            )
        self.overview[0] = equips["overview1"]
        self.overview[1] = equips["overview2"]

    def build_status(self) -> None:
        """ステータス表示内容の構築（ステータスのみ）"""
        member = di.ref.pt.get_member(self.member_index)
        # param = member.param

        # status_lines = f"{param.name}"
        # status_lines += f"\nレベル： {upper_int_spaced(param.level, 2)}"
        # status_lines += f"\n経験値： {upper_int_spaced(param.exp, 6)}"
        # status_lines += (
        #     f"\nＨ　Ｐ： {upper_int_spaced(param.hp, 3)}／{upper_int_spaced(param.max_hp, 3)}"
        # )
        # status_lines += (
        #     f"\nＭ　Ｐ： {upper_int_spaced(param.mp, 3)}／{upper_int_spaced(param.max_mp, 3)}"
        # )
        # status_lines += f"\n筋　力： {
        #     format_leftright(
        #         upper_int_spaced(member.strength, 3),
        #         f'（＋{upper_int_spaced(member.bonus_str, 1)}）',
        #         18,
        #     )
        # }"
        # status_lines += f"\n魔　力： {
        #     format_leftright(
        #         upper_int_spaced(member.arcane, 3),
        #         f'（＋{upper_int_spaced(member.bonus_str, 1)}）',
        #         18,
        #     )
        # }"
        # status_lines += f"\n耐　久： {
        #     format_leftright(
        #         upper_int_spaced(member.endurance, 3),
        #         f'（＋{upper_int_spaced(member.bonus_end, 1)}）',
        #         18,
        #     )
        # }"
        # status_lines += f"\n速　度： {
        #     format_leftright(
        #         upper_int_spaced(member.speed, 3),
        #         f'（＋{upper_int_spaced(member.bonus_spd, 1)}）',
        #         18,
        #     )
        # }"
        # status_lines += f"\n幸　運： {
        #     format_leftright(
        #         upper_int_spaced(member.luck, 3),
        #         f'（＋{upper_int_spaced(member.bonus_lck, 1)}）',
        #         18,
        #     )
        # }"

        # self.windows["sub"].message_list = [status_lines]
        self.windows["sub"].message_list = [
            param for param in build_params(member, "current").values()
        ]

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

        result = selected_item.menu_action(*selected_item.action_args)
        return result

    def equip_item(self, slot: EquipSlot) -> RsltPush:
        return RsltPush(MenuEquip, slot, self.member_index, self.windows["sub"])

    def update(self) -> WindowAction:
        """更新"""
        self.individual_update()
        """キー入力の確認と応答"""
        if self.move_cursor():
            self.se.play(self.ui_se["CURSOR_VERTICAL"])
        elif self.inputkey.decide():
            self.se.play(self.ui_se["DECIDE"])
            return WindowAction.EXECUTE
        elif self.inputkey.cancel():
            self.se.play(self.ui_se["CANCEL"])
            return WindowAction.CLOSE
        elif self.inputkey.menu():
            self.se.play(SoundID.CHANGE_EQUIP)
            member = di.ref.pt.get_member(self.member_index)
            slot = self.item_list[self.cursor_position[1]][0]["args"][0]
            member.equipments.equip_off(slot)
            self.generate_item_list()
            self.build_menu_items(self.item_list)
        return WindowAction.CONTINUE

    def individual_update(self) -> None:
        """クラス固有の更新処理"""

        def update_list():
            self.generate_item_list()
            self.build_menu_items(self.item_list)
            self.build_status()

        if self.inputkey.LS():
            self.se.play(SoundID.PAGE_ARROW)
            self.member_index = (self.member_index - 1) % di.ref.pt.get_member_count()
            update_list()
        if self.inputkey.RS():
            self.se.play(SoundID.PAGE_ARROW)
            self.member_index = (self.member_index + 1) % di.ref.pt.get_member_count()
            update_list()

    def move_cursor(self) -> bool:
        """キー入力に応じたカーソル移動とインデックス制御"""
        if self.inputkey.up():
            self.cursor_position[1] = (self.cursor_position[1] - 1) % self.menu_shape[1]
            return True
        if self.inputkey.down():
            self.cursor_position[1] = (self.cursor_position[1] + 1) % self.menu_shape[1]
            return True
        return False

    def draw(self):
        """描画"""
        # for name, win in self.windows.items():
        #     win.draw()
        #     win.draw_message(offset_y = -3)
        #     if name == "main":
        #         self.draw_main()
        #         win.draw_message(offset_y = 60)

        self.windows["sub"].draw()
        self.windows["sub"].draw_message(offset_y=-3)
        self.windows["main"].draw()
        self.draw_main()
        self.windows["main"].draw_message(offset_y=76)

        shadowed_text(
            self.x,
            self.y + self.height,  # + self.cursor_row_offset,
            "メニューキー：装備解除",
            px.COLOR_LIGHT_BLUE,
            self.font,
        )


class MenuEquip(Menu):
    """消耗品アイテム表示・選択用メニュー"""

    _list_rows: int = 10
    pagelabel_size = 4 * 5  # 4ptフォント5文字
    # 装備項目の構築
    _filter = {
        EquipSlot.WEAPON: ItemType.WEAPON,
        EquipSlot.GUARDER: ItemType.GUARDER,
        EquipSlot.ACCESSORY_1: ItemType.ORNAMENT,
        EquipSlot.ACCESSORY_2: ItemType.ORNAMENT,
        EquipSlot.CONSUME_1: ItemType.CONSUME,
        EquipSlot.CONSUME_2: ItemType.CONSUME,
    }

    def __init__(self, slot: EquipSlot, member_index: int, parent: Menu):
        """データ取得と表示ウインドウの再定義"""
        self.member = di.ref.pt.get_member(member_index)
        offset = 2
        pos_x = parent.x + parent.width + offset
        pos_y = parent.y
        w = 104
        self.item_list: list = []
        self.itemlist_index: int = 0
        self.inventory_count: int = 0
        self.slot = slot
        self.slot_filter = self._filter[slot]
        if self.slot_filter == ItemType.CONSUME:
            self.generate_item_list_consume()
        else:
            self.generate_item_list()
        super().__init__(
            "basic",
            pos_x,
            pos_y,
            [1, len(self.item_list[self.itemlist_index])],
            self.item_list[self.itemlist_index],
            w,
        )
        self.cursor_row_offset += 2  # k8x12Sの縦長分対応
        self.windows["sub"] = Window(
            "basic",
            pos_x,
            pos_y + self.windows["main"].height + 1,
            self.windows["main"].width,
            64,
            "sub",
        )
        self.is_push_left: int = 0
        self.is_push_right: int = 0
        self.change_target_item()

    def exec_menu(self) -> ExecResult:
        """選択メニュー項目の処理を実行"""
        pos_x, pos_y = self.cursor_position
        selected_item = self.menu_items[pos_y][pos_x]
        logger.info(selected_item)

        if self.inventory_count <= 0:
            return RsltContinue()
        elif self.slot_filter == ItemType.CONSUME:
            result = self.member.equipments.equip_on_consume(
                self.slot, selected_item.action_args[0]
            )
            if result is False:
                # フィールドメッセージウインドウの情報を元に同サイズのウインドウを生成
                scn = di.ref.scnmgr.get_now_scene()
                wnd = scn.message_window  # type: ignore
                message_pos = (wnd.x, wnd.y)
                message_size = (wnd.width, wnd.height)
                self.windows["sub2"] = Window("basic", *message_pos, *message_size, "once", 0)

                self.windows["sub2"].set_message(["装備できないアイテムです"])
                self.windows["sub2"].update_indicator(True)
                return RsltContinue()
            else:
                self.se.play(SoundID.CHANGE_EQUIP)

        else:
            iid = selected_item.action_args[1]
            plent = di.ref.pl_item.get(iid)
            if plent is None:
                errmsg = f"プールからのアイテム取得に失敗しました：ID={iid}"
                logger.critical(errmsg, exc_info=True)
                raise ValueError(errmsg)
            self.se.play(SoundID.CHANGE_EQUIP)
            self.member.equipments.equip_on_pool(self.slot, (iid, plent))
            self.member.update_bonus()

        now_scene = di.ref.scnmgr.get_now_scene()
        i = 1
        while True:
            parent = now_scene.wndmgr.get_stack(i)
            if isinstance(parent, MenuSelectEquipSlot):
                break
            i += 1
        parent.generate_item_list()
        parent.build_menu_items(parent.item_list)
        parent.build_status()

        return RsltPop([])

    def generate_item_list(self):
        """アイテムリストの生成"""
        tmplist = di.ref.pl_item.get_by_state(ItemState.BAG)
        filteredlist = [
            [
                {
                    "id": items_.ins.param.name,
                    "action": "None",
                    "args": [items_.ins.param.def_id, iid],
                }
            ]
            for iid, items_ in tmplist.items()
            if items_.ins.param.item_type == self.slot_filter
        ]

        self.inventory_count = len(filteredlist)
        if self.inventory_count <= 0:
            self.item_list = [[[{"id": "該当なし", "action": "None", "args": [""]}]]]
        else:
            self.item_list = [
                filteredlist[i : i + self._list_rows]
                for i in range(0, self.inventory_count, self._list_rows)
            ]

        # ページインデックスが範囲外にならないよう補正
        if self.itemlist_index >= len(self.item_list):
            self.itemlist_index = len(self.item_list) - 1
        self.menu_shape = [1, len(self.item_list[self.itemlist_index])]

    def generate_item_list_consume(self):
        """アイテムリストの生成"""
        filteredlist = di.ref.pl_stack.get_stacks(ItemState.BAG)

        self.inventory_count = len(filteredlist)
        if self.inventory_count <= 0:
            self.item_list = [[[{"id": "該当なし", "action": "None", "args": [""]}]]]
        else:
            tmp_item_list = [
                [
                    {
                        "id": format_leftright(
                            di.ref.pl_stack.get_def(key).name,  # type: ignore
                            f"ｘ{upper_int_spaced(val, 2)}",
                        ),
                        "action": "use_item",
                        "args": [key],
                    }
                ]
                for key, val in filteredlist.items()
                if val > 0
            ]
            self.item_list = [
                tmp_item_list[i : i + self._list_rows]
                for i in range(0, self.inventory_count, self._list_rows)
            ]

        # ページインデックスが範囲外にならないよう補正
        if self.itemlist_index >= len(self.item_list):
            self.itemlist_index = len(self.item_list) - 1
        self.menu_shape = [1, len(self.item_list[self.itemlist_index])]

    def change_target_item(self):
        """選択アイテムを示す内部情報の変更"""
        self.target_item = (  # type:ignore
            self.item_list[self.itemlist_index][self.cursor_position[1]]
        )
        self.set_description_string()

    def remap_itemlist(self):
        self.build_menu_items(self.item_list[self.itemlist_index])
        self.menu_shape[1] = len(self.menu_items)
        self.cursor_position = [0, 0]

    def get_item_desc(self) -> list[str]:
        if self.target_item[0]["args"][0] == "":
            return ["何も持っていない"]
        item_def = di.ref.itemrps.get_def(self.target_item[0]["args"][0])
        match item_def.item_type:
            case ItemType.CONSUME:
                return [f"{item_def.description}"]
            case ItemType.WEAPON:
                expect_dmg = item_def.hitdice * 4
                perf_txt = f"攻撃:{upper_int_spaced(expect_dmg, 2)}"
            case ItemType.GUARDER:
                perf_txt = f"防御:{upper_int_spaced(item_def.defvalue, 2)} 魔法阻害:{upper_int_spaced(item_def.magpenalty, 1)}"
            case ItemType.ORNAMENT:
                perf_txt = "特殊な効果をもつ飾り"
            case _:
                perf_txt = ""
        return [f"{perf_txt}", f"{item_def.description}"]

    def set_description_string(self):
        """詳細ウインドウに表示する文字列を設定"""
        item_desc = self.get_item_desc()
        text_area_width = self.windows["sub"].width - (Window._chip_size * 2)
        message_list = []
        start_row = 0

        for desc_string in item_desc:
            for i in range(0, len(desc_string) + 1):
                if (
                    self.windows["sub"].fontdata.font.text_width(  # type:ignore
                        desc_string[start_row : i + 1]
                    )
                    > text_area_width
                ):
                    message_list.append(desc_string[start_row:i])
                    start_row = i
            # 最後の残りを結合
            message_list.append(desc_string[start_row:i])  # type:ignore
        self.windows["sub"].set_message(message_list)

    def update(self) -> WindowAction:
        """装備不能メッセージ対策"""
        if self.windows.get("sub2"):
            if self.windows["sub2"].update() == WindowAction.DISCARD:
                self.windows.pop("sub2")
            return WindowAction.CONTINUE
        rc = super().update()
        return rc

    def individual_update(self):
        """クラス固有の更新処理"""
        # 左右キーでのリスト内容切替
        if len(self.item_list) > 1:
            if self.inputkey.LS():
                self.se.play(SoundID.PAGE_ARROW)
                self.itemlist_index = (self.itemlist_index - 1) % len(self.item_list)
                self.remap_itemlist()
                self.change_target_item()
                self.is_push_left = 1
                return
            if self.inputkey.RS():
                self.se.play(SoundID.PAGE_ARROW)
                self.itemlist_index = (self.itemlist_index + 1) % len(self.item_list)
                self.remap_itemlist()
                self.change_target_item()
                self.is_push_right = 1

    def move_cursor(self) -> bool:
        """カーソル移動時に詳細ウインドウの内容を書き換える"""
        result = super().move_cursor()
        if result:
            self.change_target_item()
        return result

    def draw_main(self) -> None:
        """ページ表示の追加"""
        super().draw_main()
        x = self.x + self.width - (self.pagelabel_size + Window._chip_size)
        y = self.y
        px.rect(
            x,
            y,
            self.pagelabel_size,
            Window._chip_size,
            self.windows["main"]._image_chips.pget(7, 7),
        )
        px.text(
            x,
            y,
            f"{self.itemlist_index + 1:02}/{len(self.item_list):02}",
            px.COLOR_WHITE,
        )
