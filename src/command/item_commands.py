"""
アイテム用ヘルパーコマンドモジュール
"""

import sys
from typing import Generator, Callable
from dataclasses import dataclass, field
import pyxel as px
from const import SoundID
from helper import upper_int, diceroll
import service_locater as di
from command.command_base import SeqSubCmd, CommandBaseAction
from item.item_protocol import ItemDef
from .effect_command import efx_screen_flash


@dataclass
class item_info_package:
    """アイテム利用時の情報引き渡しパッケージ"""

    command: CommandBaseAction
    item_def: ItemDef
    consume: Callable
    pre_effects: list[Callable[[], Generator[list, None, None]]] = field(
        default_factory=list
    )  # yield を伴う後処理
    after_effects: list[Callable[[], Generator[list, None, None]]] = field(
        default_factory=list
    )  # yield を伴う後処理


def use_item(pkg: item_info_package) -> Generator[list, None, None]:
    """アイテム使用共通処理"""
    effect_func = getattr(sys.modules[__name__], pkg.item_def.effect_id)

    if pkg.pre_effects:
        for efx in pkg.pre_effects:
            yield from efx()

    result = yield from effect_func(pkg.command)
    # 使用が無意味だった時は消費しない
    if result is False:
        return

    pkg.consume()

    if pkg.after_effects:
        for efx in pkg.after_effects:
            yield from efx()

    # キー待ち
    yield from pkg.command.wait_finish()

    return


def _efx_item(cmd: CommandBaseAction, *option_sound: SoundID) -> Generator[list, None, None]:
    """use_item配下の関数から効果をコールする時"""
    yield [SeqSubCmd.SE_INSTANT, SoundID.USEITEM]
    yield from efx_screen_flash(cmd.display_info, px.COLOR_WHITE)
    if option_sound:
        yield [SeqSubCmd.SE_SUSTAIN, option_sound]


def potion_hp(cmd: CommandBaseAction) -> Generator[list, None, None]:
    """HP回復アイテム"""

    # ファーストメッセージ
    yield [
        f"{cmd.ctx.actor.param.name}は　{cmd.local_target.param.name}に",
        f"　{cmd.item_def.name} を 使用した",  # type: ignore
    ]

    # 回復ロール
    if cmd.item_def.effect_value:  # type: ignore
        healing = cmd.local_target.param.max_hp
    else:
        healing = diceroll(cmd.local_target.param.level)

    # 回復量計算
    real_heal = cmd.local_target.increase_hp(healing)
    yield from _efx_item(cmd, SoundID.RECOVER)
    yield [f"{cmd.local_target.param.name}は {upper_int(real_heal)} のＨＰが　回復した"]


def potion_mp(cmd: CommandBaseAction) -> Generator[list, None, None]:
    """MP回復アイテム"""

    # ファーストメッセージ
    yield [
        f"{cmd.ctx.actor.param.name}は　{cmd.local_target.param.name}に",
        f"　{cmd.item_def.name} を 使用した",  # type: ignore
    ]

    # 回復ロール
    if cmd.item_def.effect_value:  # type: ignore
        healing = cmd.local_target.param.max_mp
    else:
        healing = diceroll(cmd.local_target.param.level) // 2

    if cmd.ctx.situation == "battle":
        yield [""]

    real_heal = cmd.local_target.increase_mp(healing)
    yield from _efx_item(cmd, SoundID.RECOVER)
    yield [f"{cmd.local_target.param.name}は {upper_int(real_heal)} のＭＰが　回復した"]


def torchlight(cmd: CommandBaseAction) -> Generator[list, None, None]:
    """たいまつ"""

    # ファーストメッセージ
    yield [f"{cmd.item_def.name} を 使用した", " "]  # type: ignore

    # PT単位効果付与
    di.ref.pt.set_pt_efx(cmd.item_def.effect_id)  # type: ignore
    yield from _efx_item(cmd)
    yield [
        "パーティはダンジョン探索が可能になった",
        "ダンジョンのイベントポイントでイベント実行できます",
        f"一度実行すると{cmd.item_def.name}の効果は消失します",  # type: ignore
    ]


def unlock_key(cmd: CommandBaseAction) -> Generator[list, None, None]:
    """鍵"""

    # ファーストメッセージ
    yield [f"{cmd.item_def.name} を 使用した", " "]  # type: ignore

    # PT単位効果付与
    di.ref.pt.set_pt_efx(cmd.item_def.effect_id)  # type: ignore
    yield from _efx_item(cmd)
    yield [
        "パーティは鍵開錠の準備を済ませた",
        "ダンジョンのイベントポイントでイベント実行できます",
        f"一度実行すると{cmd.item_def.name}の効果は消失します",  # type: ignore
    ]


def escape_battle(cmd: CommandBaseAction) -> Generator[list, None, None]:
    """戦闘離脱"""

    # PT単位効果付与
    di.ref.pt.set_pt_efx(cmd.item_def.effect_id)  # type: ignore
    yield from _efx_item(cmd)
    if cmd.ctx.situation == "battle":
        yield ["ドロン！戦闘から離脱した！"]
        return
    else:
        yield [
            "パーティは次のエンカウント時に",
            f"{cmd.item_def.name}の効果で戦闘を回避します",  # type: ignore
            f"一度エンカウントすると{cmd.item_def.name}の効果は消失します",  # type: ignore
        ]


def override_upperval(item_def: ItemDef) -> Generator[list, None, bool]:
    """効果の上位／下位の影響"""

    # PT単位効果付与
    if item_def.effect_value == 1 and di.ref.pt.get_pt_efx(item_def.effect_id + "2"):
        # 2が既にあったら効果発動しない
        yield ["既に上位効果が発動済だ・・・"]
        return False
    if item_def.effect_value == 2 and di.ref.pt.get_pt_efx(item_def.effect_id + "1"):
        # 1が既にあったら効果上書き
        di.ref.pt.remove_pt_efx(item_def.effect_id + "1")  # type: ignore
        yield ["上位の効果が新たに発動した！"]
    return True


def reduce_negative(cmd: CommandBaseAction) -> Generator[list, None, bool]:
    """イベントのマイナス選択肢の抑止"""

    # ファーストメッセージ
    yield [f"{cmd.item_def.name} を 使用した", " "]  # type: ignore

    # # PT単位効果付与
    # if cmd.item_def.effect_value == 1 and di.ref.pt.get_pt_efx(cmd.item_def.effect_id + "2"):
    #     # 2が既にあったら効果発動しない
    #     yield ["既に上位効果が発動済だ・・・"]
    #     return
    # if cmd.item_def.effect_value == 2 and di.ref.pt.get_pt_efx(cmd.item_def.effect_id + "1"):
    #     # 1が既にあったら効果上書き
    #     di.ref.pt.remove_pt_efx(cmd.item_def.effect_id + "1") # type: ignore
    #     yield ["上位の効果が新たに発動した！"]
    # PT単位効果付与
    result = yield from override_upperval(cmd.item_def)  # type: ignore
    if result is False:
        return False

    di.ref.pt.set_pt_efx(cmd.item_def.effect_id + str(cmd.item_def.effect_value))  # type: ignore
    yield from _efx_item(cmd)
    yield [
        "次に発生するランダムイベントの候補から",
        f"{upper_int(int(cmd.item_def.effect_value))}個のマイナス選択肢を除外します",  # type: ignore
        f"一度実行すると{cmd.item_def.name}の効果は消失します",  # type: ignore
    ]
    return True


def dice_plus(cmd: CommandBaseAction) -> Generator[list, None, None]:
    """ダイスロール時のダイスをプラス"""

    # ファーストメッセージ
    yield [f"{cmd.item_def.name} を 使用した", " "]  # type: ignore

    # PT単位効果付与
    di.ref.pt.set_pt_efx(cmd.item_def.effect_id + str(cmd.item_def.effect_value))  # type: ignore
    yield from _efx_item(cmd)
    yield [
        "次に行うダイスロール時に、一度だけ",
        f"ダイスを{upper_int(int(cmd.item_def.effect_value))}個追加します",  # type: ignore
        f"一度実行すると{cmd.item_def.name}の効果は消失します",  # type: ignore
    ]


def food_plus(cmd: CommandBaseAction) -> Generator[list, None, None]:
    """食糧を追加"""

    # ファーストメッセージ
    yield [f"{cmd.item_def.name} を 使用した", " "]  # type: ignore

    # PT単位効果付与
    val = int(cmd.item_def.effect_value)  # type: ignore
    di.ref.pt.earn_foods(val)
    yield from _efx_item(cmd)
    yield [f"食糧が{val}増えた！"]
