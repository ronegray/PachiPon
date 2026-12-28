"""
スキル用ヘルパーコマンドモジュール
"""

import sys
from typing import Generator, Callable
from dataclasses import dataclass, field
import pyxel as px
from const import SoundID
from entity.enemy import Enemy
from entity.entity_base import EntityBase
from entity.entity_param import WeakType
from skill.skill_protocol import SkillDef, DebuffType
from item.item_protocol import WeaponType
from helper import upper_int
from .entity_battle_command import CastSpellBattle
from command.command_base import SeqSubCmd, CommandBaseAction
from .effect_command import efx_skill_attack, efx_physical_attack, efx_screen_flash


@dataclass
class skill_info_package:
    """スペル利用時の情報引き渡しパッケージ"""

    command: CommandBaseAction
    skill_def: SkillDef
    pre_effects: list[Callable[[], Generator[list, None, None]]] = field(
        default_factory=list
    )  # yield を伴う後処理
    after_effects: list[Callable[[], Generator[list, None, None]]] = field(
        default_factory=list
    )  # yield を伴う後処理


def use_skill(pkg: skill_info_package) -> Generator[list, None, None]:
    """スキル使用共通処理"""
    effect_func = getattr(sys.modules[__name__], pkg.skill_def.effect_func)

    if pkg.command.ctx.situation == "battle":
        # スキル共通処理
        result = yield from pkg.command.cast_spell(pkg.skill_def)  # type: ignore
        # if result is False:
        #     return
    else:
        result = yield from cast_spell_field(pkg)  # type: ignore
    if result is False:
        return

    yield from effect_func(pkg.command)

    if pkg.after_effects:
        for efx in pkg.after_effects:
            yield from efx()

    # キー待ち
    yield from pkg.command.wait_finish()

    return


def use_special(pkg: skill_info_package) -> Generator[list, None, None]:
    """特殊スキル使用共通処理"""
    effect_func = getattr(sys.modules[__name__], pkg.skill_def.effect_func)

    yield from effect_func(pkg.command)

    if pkg.after_effects:
        for efx in pkg.after_effects:
            yield from efx()
    return


def cast_spell_field(pkg: skill_info_package) -> Generator[list, None, bool]:
    actor = pkg.command.ctx.actor
    skill_def = pkg.skill_def

    # ファーストメッセージ
    yield [f"{actor.param.name}は {skill_def.name} を 詠唱する", "　　・・・・・"]
    yield [""]

    # 戦闘中のＭＰ減少による使用の可否チェック
    if not actor.use_mp(skill_def.cost):
        yield ["しかし　ＭＰが不足している・・・"]
        return False

    # # 詠唱ロール
    # if cmd.ctx.situation == "battle" and not actor.castroll(skill_def.dc):
    #     yield [SeqSubCmd.SE_INSTANT, SoundID.MAGIC_FAIL]
    #     yield ["呪文は　失敗に終わった・・・"]
    #     return False

    return True


def recover_spell(
    cmd, actor: EntityBase, skill_def: SkillDef, target: EntityBase
) -> Generator[list, None, None]:
    """スペル回復関連共通処理"""
    healing = actor.damageroll_skill(skill_def)

    if cmd.ctx.situation == "battle":
        yield from efx_skill_attack(cmd.display_info, target, skill_def.def_id)  # type: ignore
    else:
        yield from efx_screen_flash(cmd.display_info, px.COLOR_WHITE, 3)  # type: ignore

    real_heal = target.increase_hp(healing)
    yield [SeqSubCmd.SE_INSTANT, SoundID.RECOVER]
    yield [f"{target.param.name}は {upper_int(real_heal)} のＨＰが　回復した"]


def attack_spell_single(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """単体攻撃魔法"""

    cmd.resolve_singletarget(cmd.local_targets)
    target = cmd.local_target

    # # スキル共通処理
    # result = yield from cmd.cast_spell(cmd.skill_def)
    # if result is False:
    #     return

    # ダメージロール
    yield from cmd.damage_spell(cmd.ctx.actor, cmd.skill_def, target)


def attack_spell_area(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """全体攻撃魔法"""

    # # スキル共通処理
    # result = yield from cmd.cast_spell(cmd.skill_def)
    # if result is False:
    #     return

    for target in cmd._check_living_targets():
        # ダメージロール
        yield from cmd.damage_spell(cmd.ctx.actor, cmd.skill_def, target)


def recover_spell_single(cmd: CommandBaseAction) -> Generator[list, None, None]:
    """単体回復呪文"""
    try:
        cmd.resolve_singletarget(cmd.local_allies)  # type: ignore
    except AttributeError:
        pass
    target = cmd.local_target

    # # スキル共通処理
    # result = yield from cast_spell(cmd, cmd.skill_def)  # type: ignore
    # if result is False:
    #     return

    # 回復ロール
    yield from recover_spell(cmd, cmd.ctx.actor, cmd.skill_def, target)  # type: ignore


def recover_spell_area(cmd: CommandBaseAction) -> Generator[list, None, None]:
    """全体回復呪文"""

    # # スキル共通処理
    # result = yield from cmd.cast_spell(cmd.skill_def)  # type: ignore
    # if result is False:
    #     return

    # 回復ロール
    for target in cmd.local_allies:
        if target.is_alive:
            yield from cmd.recover_spell(cmd.ctx.actor, cmd.skill_def, target)  # type: ignore


def attack_disrupt_undead(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """ダメージ＋アンデッドは抵抗失敗で即死"""

    # # スキル共通処理
    # result = yield from cmd.cast_spell(cmd.skill_def)
    # if result is False:
    #     return

    for target in cmd._check_living_targets():
        # ダメージロール
        dmg = yield from cmd.damage_spell(cmd.ctx.actor, cmd.skill_def, target)

        # 混乱時味方にキャストしたらダメージのみで終了
        if isinstance(target, Enemy) and dmg and target.is_alive:
            # 抵抗ロール（アンデッド＝霊光属性弱点の場合のみ）
            if (target.eparam.weaktype & WeakType.LIGHT) >= 1 and target.registroll(
                DebuffType.DISRUPT_UNDEAD, cmd.skill_def.dc + cmd.ctx.actor.bonus_arc
            ) is False:
                target.instant_kill()
                yield [f"{target.param.name}は　灰となって　崩れ落ちた！"]
                continue


def debuff_dice_value(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """デバフ：ダイス出目にマイナス-3"""
    cmd.resolve_singletarget(cmd.local_targets)
    target = cmd.local_target

    # # スキル共通処理
    # result = yield from cmd.cast_spell(cmd.skill_def)
    # if result is False:
    #     return

    yield from efx_skill_attack(cmd.display_info, target, cmd.skill_def.def_id)
    # 抵抗ロール（弱点属性の場合は必中）
    if (
        target.calc_weak_rate(cmd.skill_def.skill_type) > 1.0
        or target.registroll(
            DebuffType.REDUCE_DICEVALUE, cmd.skill_def.dc + cmd.ctx.actor.bonus_arc
        )
        is False
    ):
        target.activate_debuff(
            DebuffType.REDUCE_DICEVALUE, cmd.skill_def.dc + cmd.ctx.actor.bonus_arc
        )
        yield [f"{target.param.name}は　苦痛の呪いを受けた・・・"]
    else:
        yield [SeqSubCmd.SE_INSTANT, SoundID.MAGIC_FAIL]
        yield [f"{target.param.name}は　効果をはねのけた！"]


def debuff_continual_damage(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """デバフ：継続ダメージ（毒）"""

    # # スキル共通処理
    # result = yield from cmd.cast_spell(cmd.skill_def)
    # if result is False:
    #     return

    for target in cmd._check_living_targets():
        yield from efx_skill_attack(cmd.display_info, target, cmd.skill_def.def_id)
        # 抵抗ロール（弱点属性の場合は必中）
        if (
            target.calc_weak_rate(cmd.skill_def.skill_type) > 1.0
            or target.registroll(
                DebuffType.POISON_DAMAGE, cmd.skill_def.dc + cmd.ctx.actor.bonus_arc
            )
            is False
        ):
            target.activate_debuff(
                DebuffType.POISON_DAMAGE, cmd.skill_def.dc + cmd.ctx.actor.bonus_arc
            )
            yield [f"{target.param.name}は　毒を浴びてしまった・・・"]
        else:
            yield [SeqSubCmd.SE_INSTANT, SoundID.MAGIC_FAIL]
            yield [f"{target.param.name}は　効果をはねのけた！"]


def debuff_stone_statue(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """デバフ：石化"""

    cmd.resolve_singletarget(cmd.local_targets)
    target = cmd.local_target

    # # スキル共通処理
    # result = yield from cmd.cast_spell(cmd.skill_def)
    # if result is False:
    #     return

    yield from efx_skill_attack(cmd.display_info, target, cmd.skill_def.def_id)
    # 抵抗ロール（弱点属性の場合は必中）
    if (
        target.calc_weak_rate(cmd.skill_def.skill_type) > 1.0
        or target.registroll(DebuffType.STONE_HOLD, cmd.skill_def.dc + cmd.ctx.actor.bonus_arc)
        is False
    ):
        target.activate_debuff(DebuffType.STONE_HOLD, cmd.skill_def.dc + cmd.ctx.actor.bonus_arc)
        yield [f"{target.param.name}は　石の像になった・・・"]
    else:
        yield [SeqSubCmd.SE_INSTANT, SoundID.MAGIC_FAIL]
        yield [f"{target.param.name}は　効果をはねのけた！"]


def debuff_sleep(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """デバフ：睡眠"""

    # # スキル共通処理
    # result = yield from cmd.cast_spell(cmd.skill_def)
    # if result is False:
    #     return

    for target in cmd._check_living_targets():
        yield from efx_skill_attack(cmd.display_info, target, cmd.skill_def.def_id)
        # 抵抗ロール（弱点属性の場合は必中）
        if (
            target.calc_weak_rate(cmd.skill_def.skill_type) > 1.0
            or target.registroll(DebuffType.FALL_ASLEEP, cmd.skill_def.dc + cmd.ctx.actor.bonus_arc)
            is False
        ):
            target.activate_debuff(
                DebuffType.FALL_ASLEEP, cmd.skill_def.dc + cmd.ctx.actor.bonus_arc
            )
            yield [f"{target.param.name}は　眠りにおちた・・・"]
        else:
            yield [SeqSubCmd.SE_INSTANT, SoundID.MAGIC_FAIL]
            yield [f"{target.param.name}は　効果をはねのけた！"]


def debuff_cast_penalty(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """デバフ：詠唱妨害"""

    cmd.resolve_singletarget(cmd.local_targets)
    target = cmd.local_target

    # # スキル共通処理
    # result = yield from cmd.cast_spell(cmd.skill_def)
    # if result is False:
    #     return

    yield from efx_skill_attack(cmd.display_info, target, cmd.skill_def.def_id)
    # 抵抗ロール（弱点属性の場合は必中）
    if (
        target.calc_weak_rate(cmd.skill_def.skill_type) > 1.0
        or target.registroll(DebuffType.DISTURB_MIND, cmd.skill_def.dc + cmd.ctx.actor.bonus_arc)
        is False
    ):
        target.activate_debuff(DebuffType.DISTURB_MIND, cmd.skill_def.dc + cmd.ctx.actor.bonus_arc)
        yield [f"{target.param.name}は　集中を乱された・・・"]
    else:
        yield [SeqSubCmd.SE_INSTANT, SoundID.MAGIC_FAIL]
        yield [f"{target.param.name}は　効果をはねのけた！"]


def debuff_charm(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """デバフ：魅了"""

    cmd.resolve_singletarget(cmd.local_targets)
    target = cmd.local_target

    # # スキル共通処理
    # result = yield from cmd.cast_spell(cmd.skill_def)
    # if result is False:
    #     return

    yield from efx_skill_attack(cmd.display_info, target, cmd.skill_def.def_id)
    # 抵抗ロール（弱点属性の場合は必中）
    if (
        target.calc_weak_rate(cmd.skill_def.skill_type) > 1.0
        or target.registroll(DebuffType.CHARM_PERSON, cmd.skill_def.dc + cmd.ctx.actor.bonus_arc)
        is False
    ):
        target.activate_debuff(DebuffType.CHARM_PERSON, cmd.skill_def.dc + cmd.ctx.actor.bonus_arc)
        yield [f"{target.param.name}は　魅了された・・・"]
    else:
        yield [SeqSubCmd.SE_INSTANT, SoundID.MAGIC_FAIL]
        yield [f"{target.param.name}は　効果をはねのけた！"]


def attack_initiative_zero(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """デバフ：イニシアチブ０＋ダメージ"""

    cmd.resolve_singletarget(cmd.local_targets)
    target = cmd.local_target

    # # スキル共通処理
    # result = yield from cmd.cast_spell(cmd.skill_def)
    # if result is False:
    #     return

    # ダメージロール
    result2 = yield from cmd.damage_spell(cmd.ctx.actor, cmd.skill_def, target)
    if result2:
        # 抵抗ロール（弱点属性の場合は必中）
        if (
            target.calc_weak_rate(cmd.skill_def.skill_type) > 1.0
            or target.registroll(
                DebuffType.INITIATIVE_ZERO, cmd.skill_def.dc + cmd.ctx.actor.bonus_arc
            )
            is False
        ):
            target.activate_debuff(
                DebuffType.INITIATIVE_ZERO, cmd.skill_def.dc + cmd.ctx.actor.bonus_arc
            )
            yield [f"{target.param.name}は　吹っ飛ばされた！"]


def dispell_debuff(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """デバフ解除"""

    cmd.resolve_singletarget(cmd.local_allies)
    target = cmd.local_target

    # # スキル共通処理
    # result = yield from cmd.cast_spell(cmd.skill_def)
    # if result is False:
    #     return

    target.clear_all_debuff()
    yield from efx_skill_attack(cmd.display_info, target, cmd.skill_def.def_id)
    yield [f"{target.param.name}の状態異常は　消え去った！"]


def calc_pyhisics_damage(
    actor: EntityBase, target: EntityBase, attack_type: WeaponType
) -> tuple[int, int]:
    """物理ダメージ計算"""
    # ダメージロール
    dice, raw_damage = actor.damageroll_melee()
    source_damage = max(0, raw_damage - target.suppress_damage_melee())
    damage = int(source_damage * target.calc_guard_rate(attack_type))

    return (dice, damage)


def holy_pierce(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """単体攻撃"""

    cmd.resolve_singletarget(cmd.local_allies)
    target = cmd.local_target

    # メッセージ
    yield ["穿て　宙の星条！", f"{cmd.ctx.actor.param.name}は　{cmd.skill_def.name}　を放った！"]
    yield from efx_screen_flash(cmd.display_info, px.COLOR_LIGHT_BLUE, 2)
    # 効果関数／効果処理
    _, damage = calc_pyhisics_damage(cmd.ctx.actor, target, WeaponType.STUB)
    yield from efx_physical_attack(cmd.display_info, target, WeaponType.STUB)  # type: ignore
    yield from cmd.apply_damage(cmd.local_target, damage)
    # 追加効果
    yield ["攻撃に合わせて光が集まる！"]
    yield from cmd.damage_spell(cmd.ctx.actor, cmd.skill_def, target)

    return


def holy_bullet(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """単体攻撃"""

    cmd.resolve_singletarget(cmd.local_allies)
    target = cmd.local_target

    # メッセージ
    yield ["砕け　宙の星殻！", f"{cmd.ctx.actor.param.name}は　{cmd.skill_def.name}　を放った！"]
    yield from efx_screen_flash(cmd.display_info, px.COLOR_LIGHT_BLUE, 2)
    # 効果関数／効果処理
    _, damage = calc_pyhisics_damage(cmd.ctx.actor, target, WeaponType.BASH)
    yield from efx_physical_attack(cmd.display_info, target, WeaponType.BASH)  # type: ignore
    yield from cmd.apply_damage(cmd.local_target, damage)
    # 追加効果
    yield ["攻撃に合わせて光が集まる！"]
    yield from cmd.damage_spell(cmd.ctx.actor, cmd.skill_def, target)
    return


def toxic_breath(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """全体攻撃"""

    # メッセージ
    yield [
        "禍々しい毒が吹き付ける！",
        f"{cmd.ctx.actor.param.name}は　{cmd.skill_def.name}　を放った！",
    ]
    yield from efx_screen_flash(cmd.display_info, px.COLOR_GREEN, 2)
    # 効果関数／効果処理
    yield from attack_spell_area(cmd)
    # 追加効果
    yield from debuff_continual_damage(cmd)
    return


def petrify_gas(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """全体攻撃"""

    # メッセージ
    yield [
        "重苦しい霧が辺りを包む！",
        f"{cmd.ctx.actor.param.name}は　{cmd.skill_def.name}　を放った！",
    ]
    yield from efx_screen_flash(cmd.display_info, px.COLOR_WHITE, 2)
    # 効果関数／効果処理
    yield from attack_spell_area(cmd)
    # 追加効果
    for target in cmd._check_living_targets():
        yield from efx_skill_attack(cmd.display_info, target, cmd.skill_def.def_id)
        # 抵抗ロール（弱点属性の場合は必中）
        if (
            target.calc_weak_rate(cmd.skill_def.skill_type) > 1.0
            or target.registroll(DebuffType.STONE_HOLD, cmd.skill_def.dc + cmd.ctx.actor.bonus_arc)
            is False
        ):
            target.activate_debuff(
                DebuffType.STONE_HOLD, cmd.skill_def.dc + cmd.ctx.actor.bonus_arc
            )
            yield [f"{target.param.name}は　石の像になった・・・"]
        else:
            yield [SeqSubCmd.SE_INSTANT, SoundID.MAGIC_FAIL]
            yield [f"{target.param.name}は　効果をはねのけた！"]
    return


def fire_breath(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """全体攻撃"""

    # メッセージ
    yield [
        "炎熱の波が吹き付ける！",
        f"{cmd.ctx.actor.param.name}は　{cmd.skill_def.name}　を放った！",
    ]
    yield from efx_screen_flash(cmd.display_info, px.COLOR_RED, 2)
    # 効果関数／効果処理
    yield from attack_spell_area(cmd)
    # # 追加効果
    # yield [""]
    return


def fire_smash(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """単体攻撃"""

    cmd.resolve_singletarget(cmd.local_allies)
    target = cmd.local_target

    # メッセージ
    yield [
        "猛る炎が撃ちすえる！",
        f"{cmd.ctx.actor.param.name}は　{cmd.skill_def.name}　を放った！",
    ]
    yield from efx_screen_flash(cmd.display_info, px.COLOR_RED, 2)
    # 効果関数／効果処理
    _, damage = calc_pyhisics_damage(cmd.ctx.actor, target, WeaponType.STUB)
    yield from efx_physical_attack(cmd.display_info, target, WeaponType.STUB)  # type: ignore
    yield from cmd.apply_damage(cmd.local_target, damage)
    # 追加効果
    yield from cmd.damage_spell(cmd.ctx.actor, cmd.skill_def, target)
    return


def ice_breath(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """全体攻撃"""

    # メッセージ
    yield [
        "荒れ狂う氷が吹き付ける！",
        f"{cmd.ctx.actor.param.name}は　{cmd.skill_def.name}　を放った！",
    ]
    yield from efx_screen_flash(cmd.display_info, px.COLOR_WHITE, 2)
    # 効果関数／効果処理
    yield from attack_spell_area(cmd)
    # # 追加効果
    # yield [""]
    return


def ice_coffin(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """単体攻撃"""

    cmd.resolve_singletarget(cmd.local_allies)
    target = cmd.local_target

    # メッセージ
    yield [
        "その血と共に凍りつけ！",
        f"{cmd.ctx.actor.param.name}は　{cmd.skill_def.name}　を放った！",
    ]
    yield from efx_screen_flash(cmd.display_info, px.COLOR_WHITE, 2)
    # 効果関数／効果処理
    yield from attack_spell_single(cmd)
    # 追加効果
    # 抵抗ロール（弱点属性の場合は必中）
    if (
        target.calc_weak_rate(cmd.skill_def.skill_type) > 1.0
        or target.registroll(DebuffType.STONE_HOLD, cmd.skill_def.dc + cmd.ctx.actor.bonus_arc)
        is False
    ):
        target.activate_debuff(DebuffType.FALL_ASLEEP, cmd.skill_def.dc + cmd.ctx.actor.bonus_arc)
        yield [f"{target.param.name}は　凍り付いて動けない・・・"]
    return


def bolt_breath(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """全体攻撃"""

    # メッセージ
    yield [
        "稲妻の束が吹き付ける！",
        f"{cmd.ctx.actor.param.name}は　{cmd.skill_def.name}　を放った！",
    ]
    yield from efx_screen_flash(cmd.display_info, px.COLOR_YELLOW, 2)
    # 効果関数／効果処理
    yield from attack_spell_area(cmd)
    # # 追加効果
    # yield [""]
    return


def bolt_paralysis(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """単体攻撃"""

    cmd.resolve_singletarget(cmd.local_allies)
    target = cmd.local_target

    # メッセージ
    yield ["雷光の輝きが迸る！", f"{cmd.ctx.actor.param.name}は　{cmd.skill_def.name}　を放った！"]
    yield from efx_screen_flash(cmd.display_info, px.COLOR_YELLOW, 2)
    # 効果関数／効果処理
    yield from attack_spell_single(cmd)
    # 追加効果
    yield [f"{target.param.name}は　痺れて動けなくなった"]
    target.activate_debuff(DebuffType.FALL_ASLEEP, 1)
    return


def magic_drain(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """単体攻撃"""

    cmd.resolve_singletarget(cmd.local_allies)
    target = cmd.local_target

    # メッセージ
    yield [
        "首筋を冷気が撫でる！",
        f"{cmd.ctx.actor.param.name}は　{cmd.skill_def.name}　を放った！",
    ]
    yield from efx_screen_flash(cmd.display_info, px.COLOR_CYAN, 2)
    # 効果関数／効果処理
    damage = int(
        cmd.ctx.actor.damageroll_skill(cmd.skill_def)
        - target.suppress_damage_skill()
        - target.param.arcane
    )
    if damage <= 0:
        yield ["", f"{target.param.name}は　{cmd.skill_def.name}　に耐え抜いた！"]
        return

    # 追加効果
    drain = target.decrease_mp(damage)
    cmd.ctx.actor.increase_mp(drain)
    yield [f"{cmd.ctx.actor.param.name}は　{upper_int(drain)}ポイント　の", "ＭＰを吸収した・・・"]
    return


def hell_scream(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """全体攻撃"""

    # メッセージ
    yield [
        "恐ろしい叫びが響き渡る！",
        f"{cmd.ctx.actor.param.name}は　{cmd.skill_def.name}　を放った！",
    ]
    yield from efx_screen_flash(cmd.display_info, px.COLOR_GRAY, 2)

    for target in cmd._check_living_targets():
        # 効果関数／効果処理
        damage = int(
            cmd.ctx.actor.damageroll_skill(cmd.skill_def)
            - target.suppress_damage_skill()
            - target.param.arcane
        )
        if damage > 0:
            yield [
                f"{cmd.ctx.actor.param.name}は　{upper_int(damage)}ポイント　の",
                "ＭＰを消耗した・・・",
            ]
            target.decrease_mp(damage)

        # 追加効果
        # 抵抗ロール（弱点属性の場合は必中）
        if (
            target.registroll(
                DebuffType.REDUCE_DICEVALUE, cmd.skill_def.dc + cmd.ctx.actor.bonus_lck
            )
        ) is False:
            target.activate_debuff(
                DebuffType.REDUCE_DICEVALUE, cmd.skill_def.dc + cmd.ctx.actor.bonus_lck
            )
            target.activate_debuff(
                DebuffType.DISTURB_MIND, cmd.skill_def.dc + cmd.ctx.actor.bonus_lck
            )
            yield [f"{target.param.name}は　地獄の呪いに　抗えなかった！"]
    return


def hard_attack(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """単体攻撃"""

    cmd.resolve_singletarget(cmd.local_allies)
    target = cmd.local_target

    # メッセージ
    yield [
        "全力の一撃を叩き込む！",
        f"{cmd.ctx.actor.param.name}は　{cmd.skill_def.name}　を放った！",
    ]
    yield from efx_screen_flash(cmd.display_info, px.COLOR_PEACH, 2)
    # 効果関数／効果処理
    _, damage = calc_pyhisics_damage(cmd.ctx.actor, target, WeaponType.CHOP)
    yield from efx_physical_attack(cmd.display_info, target, WeaponType.CHOP)  # type: ignore
    yield from cmd.apply_damage(cmd.local_target, int(damage * cmd.skill_def.effect_value))
    # # 追加効果
    # yield [""]
    return


def earth_quake(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """全体攻撃"""

    # メッセージ
    yield [
        "全力で大地を打ち据える！",
        f"{cmd.ctx.actor.param.name}は　{cmd.skill_def.name}　を放った！",
    ]
    yield from efx_screen_flash(cmd.display_info, px.COLOR_BROWN, 2)
    # 効果関数／効果処理
    for target in cmd._check_living_targets():
        _, damage = calc_pyhisics_damage(cmd.ctx.actor, target, WeaponType.BASH)
        yield from efx_physical_attack(cmd.display_info, target, WeaponType.BASH)  # type: ignore
        yield from efx_physical_attack(cmd.display_info, target, WeaponType.BASH)  # type: ignore
        yield from cmd.apply_damage(cmd.local_target, int(damage * cmd.skill_def.effect_value))
        # 追加効果
        # ダメージロール
        result2 = yield from cmd.damage_spell(cmd.ctx.actor, cmd.skill_def, target)
        if result2:
            # 抵抗ロール（弱点属性の場合は必中）
            if (
                target.calc_weak_rate(cmd.skill_def.skill_type) > 1.0
                or target.registroll(
                    DebuffType.INITIATIVE_ZERO, cmd.skill_def.dc + cmd.ctx.actor.bonus_arc
                )
                is False
            ):
                target.activate_debuff(
                    DebuffType.INITIATIVE_ZERO, cmd.skill_def.dc + cmd.ctx.actor.bonus_arc
                )
                yield [f"{target.param.name}は　吹っ飛ばされた！"]
    return


def life_drain(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """単体攻撃"""

    cmd.resolve_singletarget(cmd.local_allies)
    target = cmd.local_target

    # メッセージ
    yield [
        "背筋を冷たいものが伝う！",
        f"{cmd.ctx.actor.param.name}は　{cmd.skill_def.name}　を放った！",
    ]
    yield from efx_screen_flash(cmd.display_info, px.COLOR_PINK, 2)
    # 効果関数／効果処理
    damage = int(
        cmd.ctx.actor.damageroll_skill(cmd.skill_def)
        - target.suppress_damage_skill()
        - target.param.endurance
    )
    if damage <= 0:
        yield ["", f"{target.param.name}は　{cmd.skill_def.name}　に耐え抜いた！"]
        return

    # 追加効果
    drain = target.decrease_hp(damage)
    cmd.ctx.actor.increase_hp(drain)
    yield [f"{cmd.ctx.actor.param.name}は　{upper_int(drain)}ポイント　の", "ＨＰを吸収した・・・"]
    return


def auto_recover(cmd: CastSpellBattle) -> Generator[list, None, None]:
    """自己回復"""

    # メッセージ
    yield [f"{cmd.ctx.actor.param.name}　が光を帯びて・・・", "傷が　みるみる癒えてゆく！"]
    yield from efx_screen_flash(cmd.display_info, px.COLOR_LIME, 2)
    # 効果関数／効果処理
    yield from recover_spell(cmd, cmd.ctx.actor, cmd.skill_def, cmd.ctx.actor)  # type: ignore
    # # 追加効果
    # yield [""]
    return
