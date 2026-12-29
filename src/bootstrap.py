"""
アプリケーション環境準備処理モジュール

- Pyxelに依存しないクラスの初期化
- 各種管理系クラスのサービスロケータ登録

"""

import service_locater as di
from scene.scene_manager import SceneManager
from command.command_manager import CommandManager

from assets.asset_map import AssetMap
from effect.effect_repository import EffectRepository
from event.event_repository import EventRepository
from entity.enemy_repository import EnemyRepository
from item.item_repository import ItemRepository
from skill.skill_repository import SkillRepository
from field_map import MapGraph

from effect.dice_roll import DiceRollEffect
from flag import FlagManager


def ipl():
    """Initial Program Loader"""
    # マネージャ群初期化
    init_manager()

    # アセットマップ初期化
    # logger.debug("Initialize - AssetMap")
    AssetMap.initialize_assetmap()

    # リポジトリ群初期化
    init_repository()

    # サービスロケータ登録：フィールドマップ
    # logger.debug("Initialize - FieldMap")
    map = MapGraph()
    di.register(di.ServiceKey.MAPGRAPH, map)

    # px.init(
    #     APP_WIDTH,
    #     APP_HEIGHT,
    #     APP_TITLE,
    #     APP_FPS,
    #     quit_key=px.KEY_NONE,
    #     # display_scale=scale,
    # )

    # # ログ設定の初期化
    # setup_logging(logging.DEBUG)
    # logger.debug("log setup finished successfully.")

    # # 外部ライブラリ初期化１（基礎クラス）
    # logger.debug("Initialize - gameutils.base")
    # initialize_input(APP_FPS)
    # load_keyconfig()
    # wire_window_input_from_input_system()

    # FontManager.initialize()
    # sndmgr = SoundManager()
    # di.register(di.ServiceKey.SOUND_MANAGER, sndmgr)
    # di.ref.sndmgr.load_music_master()

    # # # アセットマップ初期化
    # # logger.debug("Initialize - AssetMap")
    # # AssetMap.initialize_assetmap()

    # # コンフィグ設定のロード
    # path = check_file("sysconfig")
    # # コンフィグファイルが無ければApplicationConfigのデフォルト値使用
    # if path is None:
    #     conf = ApplicationConfig()
    # else:
    #     data = read_json(path)
    #     conf = ApplicationConfig(**data)
    # di.register(di.ServiceKey.APP_CONFIG, conf)
    # bgm_factor = CONF_VOLUME[di.ref.conf.vol_bgm]["args"][1]
    # di.ref.sndmgr.set_basegain_factor(bgm_factor, BGM_CHANNELS)
    # se_factor = CONF_VOLUME[di.ref.conf.vol_se]["args"][1]
    # di.ref.sndmgr.set_basegain_factor(se_factor, (SE_INSTANT_CH, SE_SUSTAIN_CH))

    # # サービスロケータ登録：シーンマネージャ
    # logger.debug("Initialize - SceneManager")
    # scnmgr = SceneManager()
    # di.register(di.ServiceKey.SCENE_MANAGER, scnmgr)

    # # サービスロケータ登録：フィールドマップ
    # logger.debug("Initialize - FieldMap")
    # map = MapGraph()
    # di.register(di.ServiceKey.MAPGRAPH, map)

    # # サービスロケータ登録：コマンドマネージャ
    # logger.debug("Initialize - CommandManager")
    # cmdmgr = CommandManager()
    # di.register(di.ServiceKey.COMMAND_MANAGER, cmdmgr)

    # # サービスロケータ登録：エフェクトリポジトリ
    # logger.debug("Initialize - Effect MasterData")
    # efxrps = EffectRepository()
    # di.register(di.ServiceKey.EFFECT_REPOSITORY, efxrps)

    # # サービスロケータ登録：イベントリポジトリ
    # logger.debug("Initialize - Event MasterData")
    # evtrps = EventRepository()
    # di.register(di.ServiceKey.EVENT_REPOSITORY, evtrps)

    # サービスロケータ登録：ダイスロールエフェクト
    # logger.debug("Initialize - DiceRollEffect")
    efxdice = DiceRollEffect()
    di.register(di.ServiceKey.DICEROLL_EFFECT, efxdice)

    # # サービスロケータ登録：エネミーリポジトリ
    # logger.debug("Initialize - Enemy MasterData")
    # enmrps = EnemyRepository()
    # di.register(di.ServiceKey.ENEMY_REPOSITORY, enmrps)

    # # サービスロケータ登録：アイテムリポジトリ
    # logger.debug("Initialize - Item MasterData")
    # itemrps = ItemRepository()
    # di.register(di.ServiceKey.ITEM_REPOSITORY, itemrps)

    # # サービスロケータ登録：スキルリポジトリ
    # logger.debug("Initialize - Skill MasterData")
    # sklrps = SkillRepository()
    # di.register(di.ServiceKey.SKILL_REPOSITORY, sklrps)

    # ios(False)


def init_manager() -> None:
    """マネージャ系クラスの初期化"""

    # サービスロケータ登録：シーンマネージャ
    # logger.debug("Initialize - SceneManager")
    scnmgr = SceneManager()
    di.register(di.ServiceKey.SCENE_MANAGER, scnmgr)

    # サービスロケータ登録：コマンドマネージャ
    # logger.debug("Initialize - CommandManager")
    cmdmgr = CommandManager()
    di.register(di.ServiceKey.COMMAND_MANAGER, cmdmgr)

    # サービスロケータ登録：フラグマネージャ
    # logger.debug("Initialize - FlagManager")
    flgmgr = FlagManager()
    di.register(di.ServiceKey.FLAG_MANAGER, flgmgr)


def init_repository() -> None:
    """リポジトリ系クラスの初期化"""

    # サービスロケータ登録：エフェクトリポジトリ
    # logger.debug("Initialize - Effect MasterData")
    efxrps = EffectRepository()
    di.register(di.ServiceKey.EFFECT_REPOSITORY, efxrps)

    # サービスロケータ登録：イベントリポジトリ
    # logger.debug("Initialize - Event MasterData")
    evtrps = EventRepository()
    di.register(di.ServiceKey.EVENT_REPOSITORY, evtrps)

    # サービスロケータ登録：エネミーリポジトリ
    # logger.debug("Initialize - Enemy MasterData")
    enmrps = EnemyRepository()
    di.register(di.ServiceKey.ENEMY_REPOSITORY, enmrps)

    # サービスロケータ登録：アイテムリポジトリ
    # logger.debug("Initialize - Item MasterData")
    itemrps = ItemRepository()
    di.register(di.ServiceKey.ITEM_REPOSITORY, itemrps)

    # サービスロケータ登録：スキルリポジトリ
    # logger.debug("Initialize - Skill MasterData")
    sklrps = SkillRepository()
    di.register(di.ServiceKey.SKILL_REPOSITORY, sklrps)
