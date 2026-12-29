"""
アセットファイル管理モジュール

- 列挙されたアセットIDに対応するファイルの定義
- アセットIDに対応したファイル名の外部提供
"""

from enum import IntEnum, auto
from pathlib import Path


class AssetID(IntEnum):
    PYXRES = auto()
    # SYSCONFIG = auto()
    # KEYCONFIG = auto()
    # SAVEDATA_DIR = auto()
    # SAVEDATA_FILE = auto()
    IMAGE_CHARA = auto()
    IMAGE_SPLASH = auto()
    IMAGE_TITLE = auto()
    IMAGE_LOGO = auto()
    SOUND_TITLE = auto()
    IMAGE_NEWGAME = auto()
    DATA_LETTER = auto()
    DATA_OP_MESSAGE = auto()
    SOUND_OPJINGLE = auto()
    IMAGE_MAP = auto()
    DATA_MAP = auto()
    SOUND_FIELD = auto()
    DATA_ITEM = auto()
    DATA_SKILL = auto()
    DATA_ENEMY = auto()
    DATA_EXPTABLE = auto()
    DATA_EVENT = auto()
    DATA_EVENT_MESSAGE = auto()
    DATA_EVENTPOINT = auto()
    IMAGE_DICE = auto()
    DATA_PARAM = auto()
    IMAGE_EFX_WEAPON = auto()
    IMAGE_EFX_SKILL = auto()
    DATA_ALLYNAME = auto()
    IMAGE_SHOP_VILLAGE = auto()
    IMAGE_SHOP_TOWN = auto()
    IMAGE_SHOP_CITY = auto()
    IMAGE_ENEMY_PATH = auto()
    IMAGE_EVENT_PATH = auto()


class AssetMap:
    """アセットIDとアセットファイルのマッピング"""

    _asset_map: dict[AssetID, str] = {}
    _asset_path: str = ""

    @classmethod
    def _set_assetpath(cls) -> None:
        """アセットパスの定義"""
        asset_dir: str = "assets"
        app_root_path = Path(__file__)
        for parent_path in Path(__file__).resolve().parents:
            if (parent_path / "main.py").exists():
                app_root_path = parent_path
                break
        cls._asset_path = str(app_root_path / asset_dir)

    @classmethod
    def initialize_assetmap(cls) -> None:
        """アセットID辞書とアセットファイルのマッピング"""
        # アセットファイルパスの定義
        cls._set_assetpath()
        # アセットファイルの定義
        cls._asset_map[AssetID.PYXRES] = f"{cls._asset_path}/assets.pyxres"
        # cls._asset_map[AssetID.SYSCONFIG] = "systemconfig.json"
        # cls._asset_map[AssetID.KEYCONFIG] = "keyconfig.json"
        cls._asset_map[AssetID.IMAGE_CHARA] = f"{cls._asset_path}/image/character16.bmp"
        cls._asset_map[AssetID.IMAGE_SPLASH] = f"{cls._asset_path}/image/pyxel_logo_76x32.png"
        cls._asset_map[AssetID.IMAGE_TITLE] = f"{cls._asset_path}/image/title.bmp"
        cls._asset_map[AssetID.IMAGE_LOGO] = f"{cls._asset_path}/image/pp_logo.bmp"
        cls._asset_map[AssetID.IMAGE_NEWGAME] = f"{cls._asset_path}/image/opening.bmp"
        cls._asset_map[AssetID.IMAGE_MAP] = f"{cls._asset_path}/image/map.bmp"
        cls._asset_map[AssetID.DATA_LETTER] = f"{cls._asset_path}/data/letter.json"
        cls._asset_map[AssetID.DATA_OP_MESSAGE] = f"{cls._asset_path}/data/op_message.json"
        cls._asset_map[AssetID.DATA_ITEM] = f"{cls._asset_path}/data/item_master.json"
        cls._asset_map[AssetID.DATA_SKILL] = f"{cls._asset_path}/data/skill_master.json"
        cls._asset_map[AssetID.DATA_ENEMY] = f"{cls._asset_path}/data/enemy_master.json"
        cls._asset_map[AssetID.DATA_MAP] = f"{cls._asset_path}/data/map_data.json"
        cls._asset_map[AssetID.DATA_EXPTABLE] = f"{cls._asset_path}/data/exp_table.json"
        cls._asset_map[AssetID.DATA_EVENT] = f"{cls._asset_path}/data/event_master.json"
        cls._asset_map[AssetID.DATA_EVENT_MESSAGE] = f"{cls._asset_path}/data/event_message.json"
        cls._asset_map[AssetID.DATA_EVENTPOINT] = f"{cls._asset_path}/data/eventpoints.json"
        cls._asset_map[AssetID.IMAGE_DICE] = f"{cls._asset_path}/image/dice.bmp"
        cls._asset_map[AssetID.DATA_PARAM] = f"{cls._asset_path}/data/desc_param.json"
        cls._asset_map[AssetID.DATA_ALLYNAME] = f"{cls._asset_path}/data/ally_names.json"
        cls._asset_map[AssetID.IMAGE_EFX_WEAPON] = f"{cls._asset_path}/image/effect/efx_weapon.bmp"
        cls._asset_map[AssetID.IMAGE_EFX_SKILL] = f"{cls._asset_path}/image/effect/efx_skill.bmp"
        # cls._asset_map[AssetID.SAVEDATA_DIR] = "save/"
        # cls._asset_map[AssetID.SAVEDATA_FILE] = "savedata."
        cls._asset_map[AssetID.IMAGE_SHOP_VILLAGE] = (
            f"{cls._asset_path}/image/shop/shop_village.bmp"
        )
        cls._asset_map[AssetID.IMAGE_SHOP_TOWN] = f"{cls._asset_path}/image/shop/shop_town.bmp"
        cls._asset_map[AssetID.IMAGE_SHOP_CITY] = f"{cls._asset_path}/image/shop/shop_city.bmp"
        cls._asset_map[AssetID.IMAGE_ENEMY_PATH] = f"{cls._asset_path}/image/enemy/"
        cls._asset_map[AssetID.IMAGE_EVENT_PATH] = f"{cls._asset_path}/image/event/"

    @classmethod
    def get_assetpath(cls, asset_id: AssetID) -> str:
        """アセットIDからアセットファイルを取得"""
        result = cls._asset_map.get(asset_id)
        if result is None:
            result = "No assetfile defined."
        return result
