"""
ゲームアプリケーション起動モジュール
- Pyxelの起動処理に必要な値の設定
"""

# import logging
from bootstrap import ipl
from init_pyxel import ipa
from init_state import ios
from game import GameApp

# アプリケーション環境準備処理
ipl()

# ロギング設定
# logger = logging.getLogger(__name__)

# Pyxel環境初期化
ipa()

# ゲーム状態初期化
ios(False)

# ゲームアプリ起動
# logger.debug("launch the game application.")
GameApp()
