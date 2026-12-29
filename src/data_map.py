"""
データファイル管理モジュール

- 列挙されたデータIDに対応するファイルの定義
- データIDに対応したファイル名の外部提供
"""

from enum import IntEnum, auto
from pathlib import Path
from pyxel import user_data_dir
from const import APP_VENDOR, APP_TITLE


class DataID(IntEnum):
    DEBUGLOG = auto()
    SYSCONFIG = auto()
    KEYCONFIG = auto()
    SAVEDATA_DIR = auto()


class DataMap:
    """データIDとデータファイルのマッピング"""

    _data_map: dict[DataID, str] = {}
    _data_path: str = ""

    @classmethod
    def _set_datapath(cls) -> None:
        """データパスの定義"""
        # asset_dir: str = "assets"
        # app_root_path = Path(__file__)
        # for parent_path in Path(__file__).resolve().parents:
        #     if (parent_path / "main.py").exists():
        #         app_root_path = parent_path
        #         break
        cls._data_path = user_data_dir(APP_VENDOR, APP_TITLE)

    @classmethod
    def initialize_datamap(cls) -> None:
        """データID辞書とデータファイルのマッピング"""
        # データファイルパスの定義
        cls._set_datapath()
        # データファイルの定義
        cls._data_map[DataID.DEBUGLOG] = f"{cls._data_path}debug.log"
        cls._data_map[DataID.SYSCONFIG] = f"{cls._data_path}systemconfig.json"
        cls._data_map[DataID.KEYCONFIG] = f"{cls._data_path}keyconfig.json"
        cls._data_map[DataID.SAVEDATA_DIR] = f"{cls._data_path}save/"
        if not Path(cls._data_map[DataID.SAVEDATA_DIR]).exists():
            Path(cls._data_map[DataID.SAVEDATA_DIR]).mkdir()

    @classmethod
    def get_datapath(cls, asset_id: DataID) -> str:
        """データIDからデータファイルを取得"""
        result = cls._data_map.get(asset_id)
        if result is None:
            result = "No assetfile defined."
        return result
