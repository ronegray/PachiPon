import logging
from setup_log import setup_logging
import pyxel as px
import service_locater as di
from assets.asset_map import AssetMap, AssetID
from data_map import DataMap, DataID
from gameutils.base.file.file_system import check_file, read_json
from gameutils.base.input.input_system import initialize_input, load_keyconfig
from gameutils.base.sound.sound_manager import (
    SoundManager,
    BGM_CHANNELS,
    SE_INSTANT_CH,
    SE_SUSTAIN_CH,
)
from gameutils.base.text.text_manager import FontManager
from wiring_window_input import wire_window_input_from_input_system
from config import ApplicationConfig, CONF_VOLUME
from const import APP_WIDTH, APP_HEIGHT, APP_TITLE, APP_FPS
from gameutils.lib.window.window_base import WindowSEHandler

# ロギング設定
logger = logging.getLogger(__name__)


def ipa() -> None:
    """Initialize Pyxel Application"""

    px.init(
        APP_WIDTH,
        APP_HEIGHT,
        APP_TITLE,
        APP_FPS,
        quit_key=px.KEY_NONE,
        # display_scale=scale,
    )
    px.load(AssetMap.get_assetpath(AssetID.PYXRES), exclude_tilemaps=True, exclude_musics=True)

    # パレット依存画像のロード
    di.ref.map.load_mapimage()
    di.ref.efxdice.load_diceimage()

    DataMap.initialize_datamap()  # user_data_dirを使用した出力ファイル群定義

    # ログ設定の初期化
    setup_logging(logging.DEBUG)
    logger.debug("log setup finished successfully.")

    # 入力管理クラス初期化
    initialize_input(APP_FPS, DataMap.get_datapath(DataID.KEYCONFIG))

    # フォント管理クラス初期化
    FontManager.initialize()
    FontManager._fontdata["basic"].height = 9  # 無理やりフォント高を調整

    # サウンド管理クラス初期化
    sndmgr = SoundManager()
    di.register(di.ServiceKey.SOUND_MANAGER, sndmgr)
    di.ref.sndmgr.load_music_master()

    # WindowモジュールのSE鳴音処理をSoundManagerに差し替え
    WindowSEHandler.set_func(di.ref.sndmgr.play_se_instant)

    # コンフィグ管理クラス初期化
    path = check_file(DataMap.get_datapath(DataID.SYSCONFIG))
    if path is None:
        conf = ApplicationConfig()
    else:
        data = read_json(path)
        conf = ApplicationConfig(**data)
    di.register(di.ServiceKey.APP_CONFIG, conf)

    # コンフィグ設定の反映
    bgm_factor = CONF_VOLUME[di.ref.conf.vol_bgm]["args"][1]
    di.ref.sndmgr.set_basegain_factor(bgm_factor, BGM_CHANNELS)

    se_factor = CONF_VOLUME[di.ref.conf.vol_se]["args"][1]
    di.ref.sndmgr.set_basegain_factor(se_factor, (SE_INSTANT_CH, SE_SUSTAIN_CH))

    px.fullscreen(di.ref.conf.is_fullscreen)

    load_keyconfig()
    wire_window_input_from_input_system()
    # 他の項目は処理に連動して値の取得と動作反映が行われる
