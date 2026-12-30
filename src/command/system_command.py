"""
システムコマンドモジュール
CommandProtocol
└CommandBaseSequenceを継承する、最も基礎的な構成のコマンド
"""

import logging
from typing import Generator
from random import choice
import pyxel as px
import service_locater as di
from gameutils.base.input.input_system import is_pressed
from const import SoundID, FOOD_UNITS, APP_FPS
from helper import diceroll
from event.event_protocol import EventID, EventStat
from field_map import PointPlaceType, EventPoint
from command.command_base import CommandBaseSequence, SeqSubCmd
import command.effect_command as efx_cmd

# ロギング設定
logger = logging.getLogger(__name__)


class CommonFieldMessage(CommandBaseSequence):
    """汎用メッセージ表示処理"""

    def _sequence(self) -> Generator[list, None, None]:
        for msg in self.kwargs["msg_list"]:
            yield [msg]

        yield from self.wait_finish()


class KickEvent(CommandBaseSequence):
    """フィールドイベント起動処理"""

    def _sequence(self) -> Generator[list, None, None]:
        current_point: EventPoint = self.kwargs["current_point"]
        current_point.kick_event()

        # 固定イベントポイントの場合
        fixed = current_point.check_fixedevent()
        if fixed:
            current_point.rise_event(fixed)
            return

        # 算出済ダイス値の取得
        dices, final_value = current_point.get_event_dice_values()
        final_value_copy = final_value.copy()
        # アイテムボーナス（ダイス数追加）
        dice_plus = di.ref.pt.pt_dice_plus()
        dices += dice_plus
        final_value_copy += [diceroll(1) for _ in range(dice_plus)]

        # 候補選定とマイナスイベント抑止
        _local_list_all: list[tuple[EventID, EventStat]] = []
        _local_list_opened: list[tuple[EventID, EventStat]] = []
        _local_list_unused: list[tuple[EventID, EventStat]] = []
        _local_candidate: list[tuple[EventID, EventStat]] = []
        for event_id, event_stat in current_point.event_list.event_stat.items():
            _local_list_all.append((event_id, event_stat))
            if event_stat.is_opened:
                _local_list_opened.append((event_id, event_stat))
            else:
                _local_list_unused.append((event_id, event_stat))
        if len(_local_list_unused):
            _local_candidate = _local_list_unused.copy()
        else:
            _local_candidate = _local_list_all.copy()

        _reduce_count = 0

        def reduce_minus(
            list_candidate: list[tuple[EventID, EventStat]], _reduce_count: int
        ) -> int:
            # マイナスイベント抑止
            negative_list: list[tuple[EventID, EventStat]] = [
                (event_id, event_stat)
                for event_id, event_stat in list_candidate
                if event_id
                in (
                    EventID.DECREASE_HP,  # HP減
                    EventID.DECREASE_MP,  # MP減
                    EventID.DECREASE_GOLD,  # おかね減
                    EventID.DECREASE_FOOD,  # 食糧減
                    EventID.LOST_POTION,  # 低級消耗品減
                    EventID.SURPRISE_BATTLE,  # 強制戦闘
                    EventID.LOST_HIPOTION,  # 高級消耗品減
                )
            ]

            if len(negative_list) and _reduce_count == 0:
                _reduce_count = di.ref.pt.pt_reduce_negative_count()

            while _reduce_count > 0 and len(negative_list) > 0:
                _reduce_count -= 1
                delete_target = choice(negative_list)
                list_candidate.remove(delete_target)
                negative_list.remove(delete_target)

            return _reduce_count

        # 未オープン候補リストベースの判定
        _reduce_count = reduce_minus(_local_candidate, _reduce_count)
        # 候補リストが0になった場合はオープン済候補で再チェック
        if len(_local_candidate) <= 0:
            _local_candidate = _local_list_opened.copy()
        # 抑止数の余りがあれば再度マイナス抑止
        if _reduce_count > 0:
            reduce_minus(_local_candidate, _reduce_count)

        # ダイス目の合わせこみ

        lower_threshold = min([event_stat.threshold for _, event_stat in _local_candidate])
        # for event_id, event_stat in _local_candidate:
        diff_val = lower_threshold - sum(final_value_copy)
        if diff_val > 0:
            i = 0
            while True:
                if final_value_copy[i] < 6:
                    final_value_copy[i] += 1
                    diff_val -= 1
                if diff_val == 0:
                    break
                i += 1
                if i == len(final_value_copy):
                    i = 0

        # ダイスイベント起動
        effect = di.ref.efxdice
        roll_frames = 60
        yield ["何が起こるか", "　おたのしみ！"]
        save_windowmode = self.display_info.target.window_mode
        self.display_info.target.window_mode = "hold"
        effect.start(dices, roll_frames, final_value_copy)
        if not di.ref.conf.is_cutin_dice:
            effect.skip()
            self.display_info.graphic_command = effect.get_draw_commands()
        while effect.is_rolling:
            effect.update()
            self.display_info.graphic_command = effect.get_draw_commands()
            yield [SeqSubCmd.WAIT, 0]
        self.display_info.target.window_mode = save_windowmode
        yield [f"出た目は・・・　{effect.total}"]

        yield from self.wait_finish()

        # # イベントが全てオープンになるまで、同じイベントは再実行されない
        # eventlist = {
        #     event_id: event_stat
        #     for event_id, event_stat in current_point.event_list.event_stat.items()
        #     if event_stat.is_opened is False
        # }
        # # マイナスイベント抑止時
        # if di.ref.pt.get_pt_efx("reduce_negative1") or di.ref.pt.get_pt_efx("reduce_negative2"):
        #     negative_list = [
        #         event_id
        #         for event_id in eventlist
        #         if event_id
        #         in (
        #             EventID.DECREASE_HP,  # HP減
        #             EventID.DECREASE_MP,  # MP減
        #             EventID.DECREASE_GOLD,  # おかね減
        #             EventID.DECREASE_FOOD,  # 食糧減
        #             EventID.LOST_POTION,  # 低級消耗品減
        #             EventID.SURPRISE_BATTLE,  # 強制戦闘
        #             EventID.LOST_HIPOTION,  # 高級消耗品減
        #         )
        #     ]
        #     reduce_negative = di.ref.pt.pt_reduce_negative(negative_list)
        #     for event_id in reduce_negative:
        #         eventlist.pop(event_id)
        # # 対象が一つもなくなったら全ランダム
        # if len(eventlist) < 1:
        #     eventlist = current_point.event_list.event_stat
        # 候補内の閾値超えイベントが実際の発生対象
        # for event_id, event_stat in eventlist.items():
        for event_id, event_stat in _local_candidate:
            if effect.total >= event_stat.threshold:
                event_stat.is_opened = True
                current_point.rise_event(event_id)
                break

    # good


class PartyDefeated(CommandBaseSequence):
    """パーティー全滅時処理"""

    def _sequence(self) -> Generator[list, None, None]:
        # フェード用背景画像コピー
        bg: px.Image = self.kwargs["bgimage"]
        w, h = px.width, px.height
        fade_bgimage = px.Image(w, h)
        fade_bgimage.blt(0, 0, bg, 0, 0, w, h)
        # 背景&BGMフェード
        i = 1
        di.ref.sndmgr.stop_music_fadeout(APP_FPS * 5)
        while True:
            self.display_info.graphic_command = [
                lambda alpha=i: bg.dither(alpha),
                lambda: bg.cls(0),
                lambda: bg.blt(0, 0, fade_bgimage, 0, 0, px.width, px.height),
            ]
            i -= 0.015
            if i < 0:
                if di.ref.sndmgr.get_fade_state():
                    # 全滅後のエネミー行動キャンセルの為、データクリア
                    self.kwargs["enemies"].clear()
                    break
            yield [SeqSubCmd.WAIT, 0]
        # 全滅BGM再生
        di.ref.sndmgr.request_bgm("defeat")
        messages = [
            ["やられたョ！", "　　＋ 全員　死亡 ＋ "],
            [SeqSubCmd.WAIT, 3],
            ["", "・・・慌てる事はありません"],
            [SeqSubCmd.WAIT, 2],
            ["", "あなたに再び立ち上がり、戦う力を与えましょう"],
            [SeqSubCmd.WAIT, 2],
            ["", "啓示を得た者がそこを訪れ、王城へと連れ帰ってくれます"],
            [SeqSubCmd.WAIT, 2],
            ["", "彼の地でゆっくり傷を癒やすとよいでしょう"],
            [""],
            [""],
            [""],
            [SeqSubCmd.WAIT, 2],
            ["これだけの業を振るったのです"],
            [SeqSubCmd.WAIT, 3],
            ["", "少しの供物を頂いておきますよ？"],
        ]
        for msg in messages:
            if is_pressed("cancel"):
                break
            yield msg

        # お供え物
        yield [SeqSubCmd.SE_INSTANT, SoundID.ITEM_LOST]
        offering_foods = di.ref.pt._pt_foods // 2
        di.ref.pt.lost_foods(offering_foods)
        offering_golds = int(di.ref.pt._pt_golds * 0.1)
        di.ref.pt.spend_gold(offering_golds)

        # イベントポイントの待機化
        penalty_turns = max(3, int(di.ref.pt.average_level // 10))
        di.ref.map.defeated_penalty(penalty_turns)

        yield from self.wait_finish()

        # スタート地点へ戻る
        di.ref.pt.set_current_point("p01")
        di.ref.pt._pt_is_moving = False
        di.ref.pt.set_current_route()
        di.ref.pt._field_sprite._is_moving = False
        di.ref.pt.pt_fullrecovery()

        di.ref.scnmgr.change_scene("map")

        return


class ShopPurchase(CommandBaseSequence):
    """ショップ購入対応（スタック／インスタンス共用）"""

    def _sequence(self) -> Generator[list, None, None]:
        pt = self.kwargs["party"]
        item_def = self.kwargs["item_def"]
        func_add_pool = self.kwargs["func_add_pool"]

        eventpoint = pt.get_current_point()

        # 所持金チェック
        if pt._pt_golds >= item_def.price:
            match eventpoint.point_type:
                case PointPlaceType.CAPITAL_CITY:
                    buy_message = "お買い上げ　誠にありがとうございます"
                case PointPlaceType.TOWN:
                    buy_message = "よし売った！ありがとよ！"
                case PointPlaceType.VILLAGE:
                    buy_message = "どうもおおきにのう～"
            yield [SeqSubCmd.SE_INSTANT, SoundID.SHOP_BUY]
            yield [buy_message]  # type: ignore

            # 購入処理
            pt.spend_gold(item_def.price)
            func_add_pool(item_def.def_id)

        else:
            match eventpoint.point_type:
                case PointPlaceType.CAPITAL_CITY:
                    not_enough_message = "当店では値引交渉はお受けしておりません"
                case PointPlaceType.TOWN:
                    not_enough_message = "あんたの手持ちじゃ足りねえみてえだぜ"
                case PointPlaceType.VILLAGE:
                    not_enough_message = "どれどれ・・・これじゃ売ってやれんのう"
            yield [not_enough_message]  # type: ignore

        yield from self.wait_finish()

        match eventpoint.point_type:
            case PointPlaceType.CAPITAL_CITY:
                next_message = "他に御入用は　ございますか？"
            case PointPlaceType.TOWN:
                next_message = "他にもなんか　買ってくかい？"
            case PointPlaceType.VILLAGE:
                next_message = "そっちのもどうじゃろか？"
        yield [next_message]  # type: ignore
        yield from self.wait_finish()


class PurchaseFoods(CommandBaseSequence):
    """ショップ購入対応（食料品）"""

    def _sequence(self) -> Generator[list, None, None]:
        pt = self.kwargs["party"]
        price = self.kwargs["price"]

        eventpoint = pt.get_current_point()
        # 所持金チェック
        if pt._pt_golds >= price:
            match eventpoint.point_type:
                case PointPlaceType.CAPITAL_CITY:
                    buy_message = "最高級シェフの手になる自慢の一品でございます"
                case PointPlaceType.TOWN:
                    buy_message = "うちのを食ったら他のは食えねえぜ！"
                case PointPlaceType.VILLAGE:
                    buy_message = "ばあさんの手作りじゃぞい"
            yield [SeqSubCmd.SE_INSTANT, SoundID.SHOP_BUY]
            yield [buy_message]  # type: ignore

            # 購入処理
            pt.spend_gold(price)
            pt.earn_foods(price * FOOD_UNITS)

        else:
            match eventpoint.point_type:
                case PointPlaceType.CAPITAL_CITY:
                    not_enough_message = "当店では値引交渉はお受けしておりません"
                case PointPlaceType.TOWN:
                    not_enough_message = "あんたの手持ちじゃ足りねえみてえだぜ"
                case PointPlaceType.VILLAGE:
                    not_enough_message = "どれどれ・・・これじゃ売ってやれんのう"
            yield [not_enough_message]  # type: ignore

        yield from self.wait_finish()

        match eventpoint.point_type:
            case PointPlaceType.CAPITAL_CITY:
                next_message = "他に御入用は　ございますか？"
            case PointPlaceType.TOWN:
                next_message = "他にもなんか　買ってくかい？"
            case PointPlaceType.VILLAGE:
                next_message = "そっちのもどうじゃろか？"
        yield [next_message]  # type: ignore
        yield from self.wait_finish()


class SellEquip(CommandBaseSequence):
    """装備下取り"""

    def _sequence(self) -> Generator[list, None, None]:
        pt = self.kwargs["party"]
        item_iid, _, sellprice = self.kwargs["item_info"]
        pool_item = self.kwargs["pool_item"]

        eventpoint = pt.get_current_point()
        # 所持金チェック
        match eventpoint.point_type:
            case PointPlaceType.CAPITAL_CITY:
                sell_message = "それでは、こちらお受け取りください"
            case PointPlaceType.TOWN:
                sell_message = "んじゃこいつだ！確かめてくんな！"
            case PointPlaceType.VILLAGE:
                sell_message = "足りるかの・・・おお、あったあった"

        yield [SeqSubCmd.SE_INSTANT, SoundID.SHOP_BUY]
        yield [sell_message]  # type: ignore

        # 売却処理
        pt.earn_gold(sellprice)
        pool_item.destroy(item_iid)
        logger.debug(f"sell={item_iid}")

        match eventpoint.point_type:
            case PointPlaceType.CAPITAL_CITY:
                next_message = "よいお取引に感謝いたします"
            case PointPlaceType.TOWN:
                next_message = "またいいもん持ってきてくれよ！"
            case PointPlaceType.VILLAGE:
                next_message = "さて、いくらで売れるかの・・・"
        yield ["", next_message]  # type: ignore
        yield from self.wait_finish()


class FoodShortageMessage(CommandBaseSequence):
    """フードが消費量に満たない場合の警告"""

    def _sequence(self) -> Generator[list, None, None]:
        yield ["食糧が　足りなくなった"]
        yield [
            "ターン経過毎に ＨＰとＭＰが５％ずつ",
            "減少してしまう・・・",
        ]
        yield from self.wait_finish()


class FoodShortageEffect(CommandBaseSequence):
    """フードが消費量に満たない場合の画面エフェクト"""

    def _sequence(self) -> Generator[list, None, None]:
        yield [SeqSubCmd.SE_SUSTAIN, SoundID.TURN_DAMAGE]
        yield from efx_cmd.efx_screen_flash(self.display_info, px.COLOR_RED, 3)
        yield from efx_cmd.efx_damage_shake(self.display_info, di.ref.pt.get_member())
