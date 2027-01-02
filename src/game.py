"""game.py
Pyxelアプリケーション本体モジュール
- Pyxelの初期化
- Pyxelのupdate/drawフレームの処理
"""

import logging
import pyxel as px

# from assets.asset_map import AssetMap, AssetD
from gameutils.base.input.input_system import is_pressed
# from gameutils.lib.window.window_base import WindowSEHandler

# from config import CONF_DISP_SIZE
# from const import APP_WIDTH, APP_HEIGHT, APP_TITLE, APP_FPS
import service_locater as di
from scene.scene_splash import SceneSplash
from scene.scene_reset import SceneReset
from scene.scene_nameentry import SceneNameEntry
from scene.scene_opening import SceneOpening

# ロギング設定
logger = logging.getLogger(__name__)


class GameApp:
    def __init__(self):
        """ゲームループクラス初期化"""

        # Pyxel初期化処理
        # logger.debug("Initialize - Pyxel")
        # コンフィグに応じた画面サイズで初期化
        # disp_scale = CONF_DISP_SIZE[di.ref.conf.display_size]["args"][1]
        # self.initialize_pyxel(disp_scale)
        # """Pyxelアプリケーション初期化"""
        # px.init(
        #     APP_WIDTH,
        #     APP_HEIGHT,
        #     APP_TITLE,
        #     APP_FPS,
        #     quit_key=px.KEY_NONE,
        #     # display_scale=scale,
        # )
        # # configに応じた全画面状態の設定
        # px.fullscreen(di.ref.conf.is_fullscreen)

        # from assets.asset_map import AssetMap, AssetID

        # px.load(AssetMap.get_assetpath(AssetD.PYXRES), exclude_tilemaps=True, exclude_musics=True)

        # # 外部ライブラリ初期化２（機能クラス）
        # WindowSEHandler.set_func(di.ref.sndmgr.play_se_instant)

        # # 背景マップ画像ロード
        # di.ref.map.load_mapimage()
        # # ダイス画像ロード
        # di.ref.efxdice.load_diceimage()

        # 初期表示シーン定義
        di.ref.scnmgr.next_scene("splash")

        # """開発用に通常画面まで一気に遷移
        # リリース時は削除"""
        # di.ref.scnmgr.next_scene("newgame")
        # di.ref.scnmgr.next_scene("map")

        # Pyxel実行開始
        logger.debug("Start Pyxel frame procedure.")
        px.run(self.update, self.draw)

    # def initialize_pyxel(self, scale: int | None = None):
    #     """Pyxelアプリケーション初期化"""
    #     px.init(
    #         APP_WIDTH,
    #         APP_HEIGHT,
    #         APP_TITLE,
    #         APP_FPS,
    #         quit_key=px.KEY_NONE,
    #         display_scale=scale,
    #     )
    #     # configに応じた全画面状態の設定
    #     px.fullscreen(di.ref.conf.is_fullscreen)

    #     # from assets.asset_map import AssetMap, AssetID

    #     px.load(AssetMap.get_assetpath(AssetID.PYXRES), exclude_tilemaps=True, exclude_musics=True)

    def update(self):
        """pyxel updateフレーム処理"""
        if is_pressed("start") and di.ref.scnmgr.get_now_scene().__class__ not in (
            # リセット画面へ遷移しないシーン
            SceneSplash,
            SceneReset,
            SceneNameEntry,
            SceneOpening,
        ):
            di.ref.scnmgr.next_scene("reset")
        di.ref.scnmgr.update()
        di.ref.cmdmgr.update()
        di.ref.sndmgr.update()

    def draw(self):
        """pyxel drawフレーム処理"""
        px.cls(px.COLOR_BLACK)
        di.ref.scnmgr.draw()
        di.ref.cmdmgr.draw()
