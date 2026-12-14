"""scene_repository.py
シーン辞書定義
- シーン名と該当シーンクラスの対応を管理する辞書定義
"""

from typing import Type
from .scene_protocol import SCENE_NAME

# 個別シーン用モジュール
from .scene_splash import SceneSplash
from .scene_title import SceneTitle
from .scene_reset import SceneReset
from .scene_config import SceneConfig
from .scene_nameentry import SceneNameEntry
from .scene_charamake import SceneCharaMake
from .scene_opening import SceneOpening
from .scene_field import SceneField
from .scene_fieldevent import SceneFieldEvent
from .scene_battlesplash import SceneBattleSplash
from .scene_battle import SceneBattle  # , SceneFixedBattle
from .scene_battlemenu import SceneBattleMenu
from .scene_afterbattle import SceneAfterBattle, SceneRewards
from .scene_shop import SceneShop
from .scene_savedata import SceneDataLoad, SceneDataSave

_registry: dict[SCENE_NAME, Type] = {}

_registry["splash"] = SceneSplash
_registry["title"] = SceneTitle
_registry["reset"] = SceneReset
_registry["dataload"] = SceneDataLoad
_registry["config"] = SceneConfig
_registry["newgame"] = SceneNameEntry
_registry["charamake"] = SceneCharaMake
_registry["opening"] = SceneOpening
_registry["map"] = SceneField
_registry["mapevent"] = SceneFieldEvent
_registry["shop"] = SceneShop
_registry["battlesplash"] = SceneBattleSplash
_registry["battle"] = SceneBattle
# _registry["fixedbattle"] = SceneFixedBattle
_registry["battlemenu"] = SceneBattleMenu
_registry["afterbattle"] = SceneAfterBattle
_registry["rewards"] = SceneRewards
_registry["datasave"] = SceneDataSave
_registry["ending"] = SceneSplash


def get_scene(name: SCENE_NAME) -> Type:
    return _registry[name]
