"""
gameutilsライブラリ群で利用する設定を纏めたクラス
"""

# from enum import StrEnum
from pathlib import Path

# アセットパスの定義
package_dir: str = str(__package__)
app_root_path = Path(__file__)
for parent_path in Path(__file__).resolve().parents:
    if (parent_path / "main.py").exists():
        app_root_path = parent_path
        break
resource_path = str(app_root_path / package_dir)


class ResourcePath:  # (StrEnum):
    """
    gameutilsライブラリで使用するリソース類のパス定義
    アプリケーションの構成で必要に応じて編集可能
    """

    # _resource_path: str = ""

    WINDOW_CHIP = f"{resource_path}/lib/window/chip_window.bmp"
    MENU_STRUCTURE = f"{app_root_path}/assets/data/menu_structure.json"

    # FONT_BASIC  = "gameutils/base/text/k8x12S.bdf"
    # FONT_LARGE  = "gameutils/base/text/umplus_j10r.bdf"
    # FONT_BASIC = f"{app_root_path}/assets/font/k8x12S.bdf"
    FONT_BASIC = f"{app_root_path}/assets/font/k8x12.bdf"
    # FONT_LARGE = "assets/font/umplus_j10r.bdf"
    # FONT_BASIC = "assets/font/umplus_j10r.bdf"
    FONT_LARGE = f"{app_root_path}/assets/font/umplus_j12r.bdf"

    # SCRIPT_PATH = "gameutils/lib/event/script/"
    # SCRIPT_PATH = f"{app_root_path}/assets/script"

    # CONFIG_KEYS = "gameutils/base/input/keyconfig.json"
    # CONFIG_KEYS = f"{app_root_path}/keyconfig.json"

    # MUSIC_LIST  = "gameutils/lib/sound/musiclist.json"
    SCORE_LIST = f"{app_root_path}/assets/sound/scorelist.json"
    SCORE_PATH = f"{app_root_path}/assets/sound/"
