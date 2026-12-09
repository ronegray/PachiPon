"""scene_reset.py
シーンクラス：リセット画面
- リセットメニューの表示
"""

import pyxel as px
import service_locater as di
from gameutils.lib.window.window_protocol import WindowAction
from menu.menu_reset import MenuReset
from .scene_base import BaseScene


class SceneReset(BaseScene):
    """シーン：タイトル画面"""

    def __init__(self) -> None:
        """初期化"""
        super().__init__()
        self.situation = "system"

        # メニュー生成
        self.wndmgr.push_stack(MenuReset)

        self.load_bgm()

    def load_bgm(self) -> None:
        """シーン切替時のBGMロード"""
        # このシーン用BGMはなく、一時停止のみ
        di.ref.sndmgr.pause_music(True)

    def update(self) -> None:
        """更新ループ"""
        # メニュー更新
        if (
            self.wndmgr.update() in (WindowAction.DISCARD, WindowAction.CLOSE)
            and self.wndmgr.has_stack is False
        ):
            di.ref.sndmgr.pause_music(False)
            di.ref.scnmgr.previous_scene(False)

    def draw(self) -> None:
        """描画ループ"""
        px.cls(0)
        # メニュー描画
        self.wndmgr.draw()
