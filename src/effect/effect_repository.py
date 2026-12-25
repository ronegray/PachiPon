"""
アイテム情報管理モジュール
- マスタ定義ファイルの情報を保持
- 指定したID(ItemDef)のアイテム情報を提供
"""

import logging
import pyxel as px
from gameutils.base.file.file_system import check_file
from assets.asset_map import AssetID, AssetMap
from item.item_protocol import WeaponType
from skill.skill_protocol import SkillID

# ロギング設定
logger = logging.getLogger(__name__)


class EffectRepository:
    # _efx_weapon_def [type,(image_index, [duration,...])]
    _efx_weapon_def: dict[WeaponType, tuple[int, list[int]]]
    _image_weapon: px.Image  # = px.Image(0,0)
    _efx_skill_def: dict[SkillID, tuple[int, list[int]]]
    _image_skill: px.Image  # = px.Image(0,0)
    _efx_size: int = 32

    @property
    def efx_img_size(self) -> int:
        """エフェクトイメージサイズの外部公開用プロパティ"""
        return EffectRepository._efx_size

    def __init__(self) -> None:
        """エフェクト用画像ファイル読込およびタイプ別画像表示定義"""
        path_check = AssetMap.get_assetpath(AssetID.IMAGE_EFX_WEAPON)
        img_path = check_file(path_check)
        if img_path:
            EffectRepository._image_weapon = px.Image.from_image(path_check)
        else:
            errmsg = "武器エフェクト画像ファイルが見つかりません"
            logger.critical(errmsg, exc_info=True)
            raise FileNotFoundError(errmsg)

        path_check = AssetMap.get_assetpath(AssetID.IMAGE_EFX_SKILL)
        img_path = check_file(path_check)
        if img_path:
            EffectRepository._image_skill = px.Image.from_image(path_check)
        else:
            errmsg = "スキルエフェクト画像ファイルが見つかりません"
            logger.critical(errmsg, exc_info=True)
            raise FileNotFoundError(errmsg)

        EffectRepository._efx_weapon_def = {  #: dict[WeaponType, tuple[int, list[int]]]
            WeaponType.NONE: (0, [1, 3, 2, 5]),
            WeaponType.CHOP: (1, [1, 3, 2, 5]),
            WeaponType.BASH: (0, [1, 3, 2, 5]),
            WeaponType.STUB: (2, [1, 3, 2, 5]),
            WeaponType.FULL: (1, [1, 3, 2, 5]),
        }

        EffectRepository._efx_skill_def = {  #: dict[SkillID, tuple[int, list[int]]]
            SkillID.SACRED_ARROW: (0, [2, 4, 6, 3]),
            SkillID.SANCTUARY: (0, [2, 4, 6, 3]),
            SkillID.HOLY_SMITE: (0, [2, 4, 6, 3]),
            SkillID.HOLY_PIERCE: (0, [2, 4, 6, 3]),
            SkillID.HOLY_BULLET: (0, [2, 4, 6, 3]),
            # 呪毒(curse)
            SkillID.CURSE_PAIN: (1, [2, 4, 6, 3]),
            SkillID.POISON_CLOUD: (1, [2, 4, 6, 3]),
            SkillID.STATUE_GAZE: (1, [2, 4, 6, 3]),
            SkillID.TOXIC_BREATH: (1, [2, 4, 6, 3]),
            SkillID.PETRIFY_GAS: (1, [2, 4, 6, 3]),
            # 火炎(fire)
            SkillID.FIRE_BOLT: (2, [2, 4, 6, 3]),
            SkillID.BURN_FLOOD: (2, [2, 4, 6, 3]),
            SkillID.INFERNO: (2, [2, 4, 6, 3]),
            SkillID.FIRE_BREATH: (2, [2, 4, 6, 3]),
            SkillID.FIRE_SMASH: (2, [2, 4, 6, 3]),
            # 氷結(ice)
            SkillID.ICE_NEEDLE: (3, [2, 4, 6, 3]),
            SkillID.FROST_CIRCLE: (3, [2, 4, 6, 3]),
            SkillID.BLIZZARD: (3, [2, 4, 6, 3]),
            SkillID.ICE_BREATH: (3, [2, 4, 6, 3]),
            SkillID.ICE_COFFIN: (3, [2, 4, 6, 3]),
            # 雷電(bolt)
            SkillID.BOLT_SHOWER: (4, [2, 4, 6, 3]),
            SkillID.THUNDER_PILLER: (4, [2, 4, 6, 3]),
            SkillID.ELECTROMAGNETIC: (4, [2, 4, 6, 3]),
            SkillID.BOLT_BREATH: (4, [2, 4, 6, 3]),
            SkillID.BOLT_PARALYSIS: (4, [2, 4, 6, 3]),
            # 精神(mind)
            SkillID.SLEEP_SONG: (5, [2, 4, 6, 3]),
            SkillID.DISTURB_MIND: (5, [2, 4, 6, 3]),
            SkillID.CHARM_ILLUSION: (5, [2, 4, 6, 3]),
            SkillID.MAGIC_DRAIN: (5, [2, 4, 6, 3]),
            SkillID.HELL_SCREAM: (5, [2, 4, 6, 3]),
            # 衝撃(shock)
            SkillID.SHOCK_BULLET: (6, [2, 4, 6, 3]),
            SkillID.SONIC_WAVE: (6, [2, 4, 6, 3]),
            SkillID.BLOW_AWAY: (6, [2, 4, 6, 3]),
            SkillID.HARD_ATTACK: (6, [2, 4, 6, 3]),
            SkillID.EARTH_QUAKE: (6, [2, 4, 6, 3]),
            # 霊光(light)
            SkillID.HEALING_HAND: (7, [2, 4, 6, 3]),
            SkillID.CURE_POISON: (7, [2, 4, 6, 3]),
            SkillID.ANGEL_STAIR: (7, [2, 4, 6, 3]),
            SkillID.LIFE_DRAIN: (7, [2, 4, 6, 3]),
            SkillID.AUTO_RECOVER: (7, [2, 4, 6, 3]),
        }

    def get_efx(self, effect_id: WeaponType | SkillID) -> tuple[px.Image, list[int]]:
        """指定されたIDのエフェクト定義を取得する"""
        match effect_id:
            case WeaponType():
                efx_images: px.Image = EffectRepository._image_weapon
                efx_def = EffectRepository._efx_weapon_def[effect_id]
            case SkillID():
                efx_images: px.Image = EffectRepository._image_skill
                efx_def = EffectRepository._efx_skill_def[effect_id]
        efx_image: px.Image = px.Image(EffectRepository._efx_size * 4, EffectRepository._efx_size)
        efx_image.blt(
            0,
            0,
            efx_images,
            0,
            efx_def[0] * EffectRepository._efx_size,
            EffectRepository._efx_size * 4,
            EffectRepository._efx_size,
        )
        return (efx_image, efx_def[1])
