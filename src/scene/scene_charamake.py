"""
シーンモジュール：キャラメイク
"""

import logging
import pyxel as px
from const import BASE_PARAM
from gameutils.lib.window.window_base import Window
from assets.asset_map import AssetID, AssetMap
import service_locater as di
from item.item_protocol import ItemID
from entity.character import Character
from entity.entity_context import EntityContext
from entity.entity_param import EntityParam
from entity.player_sprite import PlayerSprite, PlayerSpriteType
from menu.menu_charamake import MenuCharaMake
import command.entity_command as en_cmd

from scene.scene_base import BaseScene

# ロギング設定
logger = logging.getLogger(__name__)


class SceneCharaMake(BaseScene):
    def __init__(self, name: str):
        super().__init__()
        self.situation = "system"
        # 背景イメージ設定
        self.bgimage = px.Image.from_image(AssetMap.get_assetpath(AssetID.IMAGE_TITLE))
        self.bgpos = (
            (px.width - self.bgimage.width) // 2,
            (px.height - self.bgimage.height) // 2,
        )

        # キャラクターのベースデータ作成
        # メニュー生成
        self.param = EntityParam(
            name=name,
            strength=BASE_PARAM,
            arcane=BASE_PARAM,
            endurance=BASE_PARAM,
            speed=BASE_PARAM,
            luck=BASE_PARAM,
        )

        self.sprite = PlayerSprite(0, 0, PlayerSpriteType.HERO)
        self.hero = Character(chara_id=0, param=self.param, sprite=self.sprite)

        # メッセージ用ウインドウの生成
        message_pos = (0, 184)
        message_size = (px.width, 72)
        self.message_window = Window("basic", *message_pos, *message_size, "once")
        self.message_window.update_row_max(self.message_window._max_msg_rows + 1)
        self.message_window.set_message(
            [
                "５つの能力に左右キーでポイントを振り分け",
                "３～１８の範囲で主人公の能力を決定してください",
                "（各パラメータの説明は右のミニウインドウ）",
                "",
                "全ポイント割振後に決定キーを押してください",
            ]
        )

        # メニュー生成
        self.wndmgr.push_stack(MenuCharaMake, self.hero)

    def update(self):
        """更新処理"""
        if di.ref.cmdmgr.is_empty:
            if self.wndmgr.has_stack:
                self.wndmgr.update()
            else:
                ctx = EntityContext(
                    situation=self.situation,
                    actor=self.hero,
                    target=self.hero,
                    allies=[],
                    targets=[],
                )
                cmd = en_cmd.CharacterInitialHPMP(ctx, self.message_window)
                self.hero.equip_default()
                di.ref.pl_stack.add(def_id=ItemID.HEALPOT)
                di.ref.pt.add_ptmember(self.hero)
                di.ref.pt.set_field_sprite()
                # 初期HPMPイベントコマンドの実行と待機後遷移
                di.ref.cmdmgr.push_command(cmd)
                di.ref.cmdmgr.set_on_empty([lambda: di.ref.scnmgr.change_scene("opening")])

    def draw(self):
        """描画処理"""
        px.blt(
            *self.bgpos,
            self.bgimage,
            0,
            0,
            self.bgimage.width,
            self.bgimage.height,
            colkey=px.COLOR_BLACK,
        )
        self.message_window.draw()
        self.message_window.draw_message(offset_x=16, offset_y=-3)

        if self.wndmgr.has_stack:
            self.wndmgr.draw()
