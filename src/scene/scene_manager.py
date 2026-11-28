"""scene_manager.py
シーン管理クラス

- 管理機能
  - シーンのスタックを管理（追加・削除）
  - 最終スタックの更新と描画
"""

from scene.scene_base import BaseScene
from scene.scene_repository import get_scene
from scene.scene_protocol import SCENE_NAME


class SceneManager:
    """Sceneインスタンス管理クラス"""

    _stacks: list[BaseScene]

    def __init__(self):
        """初期化"""
        SceneManager._stacks = []

    def next_scene(self, scene_name: SCENE_NAME, *args):
        """次のシーンへ進む"""
        instance = get_scene(scene_name)(*args)
        self._stacks.append(instance)

    def previous_scene(self, is_load_bgm: bool = True, step: int = 1):
        """前のシーンに戻る"""
        for _ in range(step):
            self._stacks.pop()
        if is_load_bgm:
            self._stacks[-1].load_bgm()

    def get_now_scene(self) -> BaseScene:
        """現在のシーンを返す"""
        return self._stacks[-1]

    def change_scene(self, scene_name: SCENE_NAME):
        """完全に別のシーンへ切り替える（前シーン戻り不可）"""
        self._stacks.clear()
        self.next_scene(scene_name)

    def step_next_scene(self, scene_name: SCENE_NAME):
        """次のシーンへ進む際に自シーンを破棄（スプラッシュ演出を挟む場合に）"""
        self._stacks.pop()
        self.next_scene(scene_name)

    def update(self):
        """管理クラス配下のインスタンス更新およびインスタンス応答の処理"""
        if len(self._stacks):
            self._stacks[-1].update()

    def draw(self):
        """管理クラス配下のインスタンスを描画"""
        if len(self._stacks):
            self._stacks[-1].draw()
