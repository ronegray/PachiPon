"""party.py
プレイヤーキャラクターのメンバーリストとメンバー全体情報の管理
"""

import logging
from math import hypot
from random import choice, uniform
import pyxel as px
from const import ENCOUNT_THRESHOLD, FIELD_MESSAGE_HEIGHT, INITIAL_FOODS, INITIAL_GOLD, BONUS_POINT
from assets.asset_map import AssetID, AssetMap
from gameutils.base.file.file_system import check_file, read_json
from gameutils.lib.window.window_base import Window
import service_locater as di
from field_map import EventPoint, Route
from helper import diceroll
from item.item_protocol import ItemID, ItemDef, ItemType
from command.system_command import FoodShortageMessage, FoodShortageEffect, CommonFieldMessage
from command.effect_command import CommonEffectWrapper, efx_screen_flash
from field_map import MapGraph
from skill.skill_protocol import DebuffType
from entity.character import Character
from entity.field_sprite import FieldSprite

# ロギング設定
logger = logging.getLogger(__name__)


class Party:
    """パーティーメンバー統括クラス
    - フィールドでの先頭キャラ描画およびフィールド移動処理
    """

    # _member_list: list[Character] = []
    _max_members = 3  # 最大パーティメンバー数
    # _top_index = 0  # リスト先頭キャラのインデックス
    # _field_sprite: FieldSprite
    # _is_event_point: bool
    # _pt_is_moving: bool
    # _pt_is_encount: bool
    # _pt_on_route: Route | None
    # _move_speed: float
    # _current_point: EventPoint
    # _move_target_point_id: str = ""
    # _world_x: float
    # _world_y: float
    # _pt_foods: int
    # _pt_golds: int
    # past_turns: int = 0
    # info_window: Window
    # pt_msg_window: Window
    dummy_window: Window

    def __init__(self, map: MapGraph):
        """初期化"""
        self.map = map
        # di.ref.cmdmgr = di.ref.cmdmgr
        # di.ref.scnmgr = di.ref.scnmgr

        self._member_list: list[Character] = []
        # self._max_members = 3  # 最大パーティメンバー数
        self._top_index = 0  # リスト先頭キャラのインデックス
        # self._field_sprite: FieldSprite
        self._move_target_point_id: str = ""
        self.past_turns: int = 0
        self.info_window: Window
        self.pt_msg_window: Window

        # フィールド画面用スプライトの設定
        self._field_sprite: FieldSprite

        # 関連フラグの設定
        self._pt_is_moving: bool = False  # 移動中フラグ
        self._pt_is_encount: bool = False  # エンカウントフラグ
        self._pt_on_route: Route | None = None  # 現在ルートの設定
        self._pt_is_battle = False  # 戦闘中フラグ
        self._is_event_point: bool = True
        self._move_speed: float = 2.0  # 移動速度（ピクセル/フレーム）

        # 現在地の設定
        start_point = "p01"
        tmp_point = self.map.get_point(start_point)
        if tmp_point is None:
            errmsg = f"指定されたイベントポイント({start_point})は定義されていません"
            logger.critical(errmsg, exc_info=True)
            raise KeyError(errmsg)
        self._current_point: EventPoint = tmp_point
        self._world_x: float = self._current_point.x
        self._world_y: float = self._current_point.y

        # パーティー単位のパラメータ
        self._pt_foods: int = INITIAL_FOODS
        self._pt_golds: int = INITIAL_GOLD
        self._pt_efx_cache: set = set()  # ItemID

        # 移動用ジェネレータ変数にダミーを定義
        self.move_generator = None

    def generate_pt_window(self) -> None:
        # 情報表示ウインドウの定義
        self.info_window = Window("small", px.width, 0, 56, 32, "once")
        # パーティーメッセージウインドウの生成
        x_offset = 4
        message_pos = (x_offset, px.height // 2 - (FIELD_MESSAGE_HEIGHT // 2))
        message_size = (px.width - (x_offset * 2), FIELD_MESSAGE_HEIGHT)
        self.pt_msg_window = Window("basic", *message_pos, *message_size, "once", 0)
        # ダミーウインドウ
        Party.dummy_window = Window("basic", 0, 0, 0, 0, "hold")

    def regist_dummy_hero(self):
        """ダミー主人公データの登録"""
        # キャラクターの初期化
        char_x = 112  # 初期X座標(多分中央から動く事ない)
        char_y = 112  # 初期Y座標
        from entity.entity_param import EntityParam
        from entity.player_sprite import PlayerSprite

        hero = Character(
            chara_id=len(self._member_list),
            sprite_type=len(self._member_list),  # type:ignore
            param=EntityParam(
                name="ほげほげふーばー" + str(len(self._member_list)),
                strength=999,
                arcane=px.rndi(3, 18),
                endurance=px.rndi(3, 18),
                speed=px.rndi(3, 18),
                luck=px.rndi(3, 18),
                max_hp=9999,
                max_mp=px.rndi(2, 12),
            ),
            sprite=PlayerSprite(char_x, char_y, len(self._member_list)),  # type:ignore
        )
        self.add_ptmember(hero)
        self.set_field_sprite()

    @property
    def average_level(self) -> float:
        """平均レベル"""
        members = self.get_member_count()
        levels = [mem.param.level for mem in self.get_allmember()]
        return sum(levels) / members

    @property
    def average_level_active(self) -> float:
        """生存者平均レベル"""
        members = max(1, self.get_active_member_count())
        levels = [mem.param.level for mem in self.get_active_member()]
        return sum(levels) / members

    def get_party_speed(self) -> float:
        """パーティ全体の行動速度"""
        members = self.get_active_member_count()
        speeds = [mem.speed for mem in self.get_active_member()]
        return sum(speeds) / members

    def get_top_index(self) -> int:
        """生存中PTメンバーの先頭キャラのリストインデックスを取得"""
        return self._top_index

    def get_member_count(self) -> int:
        """PTメンバーの人数を取得（生死問わず）"""
        return len(self._member_list)

    def get_active_member_count(self) -> int:
        """PTメンバーの生存人数を取得"""
        return len([mem for mem in self._member_list if mem.is_alive])

    def update_top_index(self) -> None:
        """生存中PTメンバーの先頭キャラのリストインデックスを更新"""
        for i, member in enumerate(self._member_list):
            if member.is_alive:
                self._top_index = i
                return

    def get_member(self, member_id: int = 0) -> Character:
        """指定したリストインデックスが示すPTメンバーを取得
        - 範囲外の値はメンバー数の剰余にて指定"""
        rounded_index = member_id % len(self._member_list)
        return self._member_list[rounded_index]

    def get_active_member(self) -> list[Character]:
        """生存中メンバーのリストを取得"""
        return [member for member in self._member_list if member.is_alive]

    def get_allmember(self) -> list[Character]:
        """パーティーメンバー全員を取得"""
        return self._member_list

    def reset_ptmember(self, is_discard: bool = False) -> None:
        """パーティー所属メンバーの初期化"""
        hero = self.get_member()
        if is_discard:
            self._member_list.clear()
        else:
            self.add_ptmember(hero)

    def generate_ptmember(self) -> Character:
        """ランダムメンバーの生成"""
        char_x = char_y = 112
        from entity.entity_param import EntityParam
        from entity.player_sprite import PlayerSprite, PlayerSpriteType

        # ID生成
        member_id_set = {mem.chara_id for mem in self._member_list}
        newbie_char_id = next(char_id for char_id in range(1, 6) if char_id not in member_id_set)
        # スプライトタイプ選択
        newbie_sprite_type = choice(list(PlayerSpriteType))
        if newbie_sprite_type == PlayerSpriteType.HERO:
            newbie_sprite_type = PlayerSpriteType.KNIGHT
        # 名前選択
        path = check_file(AssetMap.get_assetpath(AssetID.DATA_ALLYNAME))
        if path:
            candidate_name_list = read_json(path)
            member_name_list = [member.param.name for member in self.get_allmember()]
            # newbie_name = choice(candidate_name_list[newbie_sprite_type.name])
            candidates = [
                name
                for name in candidate_name_list[newbie_sprite_type.name]
                if name not in member_name_list
            ]
            newbie_name = choice(candidates)
        else:
            newbie_name = "Ｊ・ｄｏｅ"
        # キャラクタレベル
        average_lv = px.ceil(self.average_level)
        newbie_lv = max(
            1,
            average_lv + choice([-1, -1, -1, -1, -1, -1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 2]),
        )
        # パラメータ設定
        bp = BONUS_POINT + newbie_lv - 1
        half_bp = bp // 2
        setparam = half_bp // 2
        newbie_params = {"str": 3, "arc": 3, "end": 3, "spd": 3, "lck": 3}
        match newbie_sprite_type:
            case PlayerSpriteType.KNIGHT:
                newbie_params["str"] += setparam
                newbie_params["end"] += setparam
            case PlayerSpriteType.WIZARD:
                newbie_params["arc"] += setparam + setparam
            case PlayerSpriteType.RANGER:
                newbie_params["str"] += setparam
                newbie_params["spd"] += setparam
            case PlayerSpriteType.PRIEST:
                newbie_params["arc"] += setparam
                newbie_params["lck"] += setparam
        bp -= setparam + setparam
        newbie_hpmax = diceroll(2 + newbie_params["end"] // 6)
        newbie_mpmax = diceroll(1 + newbie_params["arc"] // 6)
        while bp > 0:
            target = choice(list(newbie_params))
            newbie_params[target] += 1
            bp -= 1
        for _ in range(1, newbie_lv):
            newbie_hpmax += diceroll(1) + (newbie_params["end"] // 6)
            newbie_mpmax += diceroll(1) + (newbie_params["arc"] // 6)

        # キャラクタインスタンス生成
        newbie = Character(
            chara_id=newbie_char_id,
            sprite_type=newbie_sprite_type,
            param=EntityParam(
                name=newbie_name,
                strength=newbie_params["str"],
                arcane=newbie_params["arc"],
                endurance=newbie_params["end"],
                speed=newbie_params["spd"],
                luck=newbie_params["lck"],
                max_hp=newbie_hpmax,
                max_mp=newbie_mpmax,
            ),
            sprite=PlayerSprite(char_x, char_y, len(self._member_list)),  # type:ignore
        )
        newbie.param.level = newbie_lv
        newbie.param.exp = newbie._exp_table[newbie_lv - 1]
        # キャラデフォルト装備
        newbie.equip_default()

        return newbie

    def replace_ptmember(self, old_member: Character, new_member: Character) -> None:
        """パーティーメンバーの交代"""
        new_member.inherit_equips(old_member)
        new_member.inherit_skills(old_member)
        idx = self._member_list.index(old_member)
        self._member_list.pop(idx)
        self._member_list.insert(idx, new_member)

    def add_ptmember(self, new_member: Character) -> bool:
        """パーティーメンバーの追加"""
        if len(self._member_list) >= self._max_members:
            return False
        self._member_list.append(new_member)
        return True

    # def remove_ptmember(self, chara_id: int) -> None:
    #     """パーティーメンバーの削除"""
    #     if len(self._member_list) == 1 or chara_id == 0:
    #         return

    #     for i, mem in enumerate(self._member_list):
    #         if mem.chara_id == chara_id:
    #             break
    #     self._member_list.pop(i)  # type: ignore

    def set_field_sprite(self):
        """先頭キャラのスプライトイメージをフィールド描画用として設定"""
        x, y = 0, 0  # 描画位置
        u, v = 0, 0  # イメージの取得相対位置
        w, h = 16, 16  # 取得するイメージのサイズ
        self._field_sprite = FieldSprite(x, y, self._member_list[0].sprite.img, u, v, w, h)

    def set_sprite_direction(self, direction: str) -> None:
        """パーティのフィールドスプライトの方向設定用ラッパー"""
        self._field_sprite.set_direction(direction)

    def turn_progression(self) -> int:
        """ターン経過処理"""
        # ターン経過インクリメント
        self.past_turns += 1
        self.member_recoverroll_debuff()
        return self.past_turns

    def member_recoverroll_debuff(self) -> None:
        """PTメンバー全員デバフ復帰ロールチャレンジ"""
        for mem in self._member_list:
            mem.recoverroll()

    def pt_fullrecovery(self) -> None:
        """PT全員全快"""
        for mem in self._member_list:
            mem.fullrecover()

    def _update_move_route(self, target_point: EventPoint, to_route: Route):
        """移動中の現在位置および描画位置の更新"""
        target_x, target_y = target_point.x, target_point.y
        dx = target_x - self._world_x
        dy = target_y - self._world_y
        distance = hypot(dx, dy)
        encount_interval = distance // (to_route.cost + 1)
        move_counter = to_route.cost
        encounts = 0
        current_count = 0

        while True:
            dx = target_x - self._world_x
            dy = target_y - self._world_y
            distance = hypot(dx, dy)

            if encount_interval <= current_count:
                self.turn_progression()
                if self.encount_check(encounts):
                    encounts += 1
                    self._pt_is_encount = True
                current_count = 0
                move_counter -= 1
                self.have_food()
                self.poison_damage()
                yield
            else:
                current_count += self._move_speed

            if distance <= self._move_speed:
                # 目的地到着
                self._current_point = target_point
                self._pt_is_moving = False
                self.set_current_route()
                self._field_sprite._is_moving = False
                return
            else:
                # 移動方向を正規化
                if distance > 0:
                    direction_x = dx / distance
                    direction_y = dy / distance
                else:
                    direction_x = 0
                    direction_y = 0

            self._world_x += direction_x * self._move_speed
            self._world_y += direction_y * self._move_speed

            yield

    def set_current_point(self, target_point_id: str) -> None:
        """現在地の変更"""
        tmp_point = self.map.get_point(target_point_id)
        if tmp_point is None:
            errmsg = f"指定されたイベントポイント({target_point_id})は定義されていません"
            logger.critical(errmsg, exc_info=True)
            raise KeyError(errmsg)
        self._current_point = tmp_point
        self._world_x = self._current_point.x
        self._world_y = self._current_point.y

    def get_current_point(self) -> EventPoint:
        """現在のパーティー所在地イベントポイントを取得
        移動中は移動前のイベントポイントを指す"""
        return self._current_point

    def set_current_route(self, on_route: Route | None = None) -> None:
        """現在の移動中ルートを設定"""
        self._pt_on_route = on_route

    def get_current_route(self) -> Route:
        """現在の移動中ルートを取得※静止状態の場合はNoneを返す"""
        if self._pt_on_route is None:
            errmsg = "非移動中の呼び出しは想定されていません"
            logger.critical(errmsg, exc_info=True)
            raise RuntimeError(errmsg)
        return self._pt_on_route

    def move_route(self, to_route: Route):
        """フィールド移動先の設定と移動ジェネレータ生成"""
        target_point = di.ref.map.get_point(to_route.to_id)
        if target_point is None:
            quit()
        self._pt_is_moving = self._field_sprite._is_moving = True
        self.move_generator = self._update_move_route(target_point, to_route)

    def encount_check(self, encounts: int) -> bool:
        """モンスター遭遇チェック(遭遇する毎に頻度低下)"""
        roll = diceroll(3)
        if roll + encounts <= ENCOUNT_THRESHOLD:
            return True
        return False

    def update_moving_status(self, status: bool):
        """移動中状態ステータスの更新"""
        self._pt_is_moving = status

    def get_pt_world_address(self) -> tuple[float, float]:
        """パーティのワールド座標を取得"""
        return self._world_x, self._world_y

    def get_pt_efx(self, effect_type: str) -> bool:
        """パーティ単位の効果キャッシュに指定値があるかを取得"""
        return effect_type in self._pt_efx_cache

    def get_pt_efx_list(self) -> list:
        """パーティ単位の効果キャッシュの一覧を取得"""
        return list(self._pt_efx_cache)

    def set_pt_efx(self, effect_type: str) -> set:
        """パーティ単位の効果キャッシュの設定"""
        self._pt_efx_cache.add(effect_type)
        return self._pt_efx_cache

    def remove_pt_efx(self, effect_type: str) -> set:
        """パーティ単位の効果キャッシュの削除"""
        self._pt_efx_cache.remove(effect_type)
        return self._pt_efx_cache

    def pt_dice_plus(self) -> int:
        """パーティー単位のダイス追加効果"""
        dices = 0
        if self.get_pt_efx("dice_plus1"):
            di.ref.pt.remove_pt_efx("dice_plus1")
            dices = 1
        if self.get_pt_efx("dice_plus2"):
            di.ref.pt.remove_pt_efx("dice_plus2")
            dices = 2
        return dices

    def pt_reduce_negative(self, negative_list: list) -> list:
        """パーティー単位の抑止対象マイナス効果"""
        reduce_negative = []
        targets = 0
        if self.get_pt_efx("reduce_negative1"):
            di.ref.pt.remove_pt_efx("reduce_negative1")
            targets = 1
        if self.get_pt_efx("reduce_negative2"):
            di.ref.pt.remove_pt_efx("reduce_negative2")
            targets = min(2, len(negative_list))
        idx = [i for i in range(len(negative_list))]
        while targets > 0:
            target = px.rndi(0, len(idx) - 1)
            idx.pop(target)
            reduce_negative.append(negative_list.pop(target))
            targets -= 1
        return reduce_negative

    def earn_gold(self, gold: int) -> int:
        """獲得ゴールドをPTに加算し総額を取得"""
        self._pt_golds += gold
        return self._pt_golds

    def spend_gold(self, gold: int) -> int:
        """消費ゴールドをPTから減算し総額を取得"""
        self._pt_golds -= gold
        return self._pt_golds

    def earn_foods(self, foods: int) -> int:
        """獲得食糧をPTに加算し総量を取得"""
        self._pt_foods += foods
        return self._pt_foods

    def lost_foods(self, foods: int) -> int:
        """消費食糧をPTに減算し総量を取得"""
        self._pt_foods -= foods
        if self._pt_foods < 0:
            self._pt_foods = 0
        return self._pt_foods

    def field_damage(self, now_val: int, damage_val: int, is_clamp: bool = False) -> int:
        """フィールドでの空腹等によるダメージ値の計算処理"""
        return now_val - 1 if (damage_val >= now_val) and is_clamp else damage_val

    def have_food(self) -> None:
        """食事処理"""
        is_foods = self._pt_foods > 0
        actives = self.get_active_member()
        comsume_foods = px.ceil(self.average_level_active / 10)
        self._pt_foods -= comsume_foods
        # 減少によりフードが0以下になった場合
        if self._pt_foods <= 0:
            self._pt_foods = 0
            cmd1 = FoodShortageEffect(self.dummy_window)
            di.ref.cmdmgr.push_command(cmd1)
            for mem in actives:
                hp_damage = self.field_damage(mem.param.hp, mem.param.hp // 10, True)
                mem.decrease_hp(hp_damage)
                mp_damage = self.field_damage(mem.param.mp, mem.param.mp // 10)
                mem.decrease_mp(mp_damage)
            if is_foods:
                # 0以下になった初回だけメッセージ表示
                cmd2 = FoodShortageMessage(self.pt_msg_window)
                di.ref.cmdmgr.push_command(cmd2)
        else:
            for mem in actives:
                mem.increase_hp(mem.bonus_end + comsume_foods)
                mem.increase_mp(mem.bonus_arc + comsume_foods)

    def poison_damage(self) -> None:
        """毒チェック＆ダメージ処理"""
        actives = self.get_active_member()
        for mem in actives:
            poisoned = mem.debuff_list.get(DebuffType.POISON_DAMAGE, None)
            if poisoned:
                hp_damage = self.field_damage(mem.param.hp, max(1, poisoned - mem.bonus_end), True)
                cmd = CommonEffectWrapper(
                    self.dummy_window, func=efx_screen_flash, params=[px.COLOR_PURPLE, 3]
                )
                di.ref.cmdmgr.push_command(cmd)
                mem.decrease_hp(hp_damage)

    def get_item(self, item_id: ItemID) -> ItemDef:
        """アイテム獲得"""
        item_def = di.ref.itemrps.get_def(item_id)
        if item_def.item_type == ItemType.CONSUME:
            di.ref.pl_stack.add(item_id)
        else:
            di.ref.pl_item.create(item_id)

        return item_def

    def lost_item(self, item_id: ItemID) -> ItemDef:
        """アイテム遺失"""
        item_def = di.ref.itemrps.get_def(item_id)
        if item_def.item_type == ItemType.CONSUME:
            di.ref.pl_stack.remove(item_id)
        else:
            di.ref.pl_item.destroy(item_id)

        return item_def

    def update(self):
        """移動時のジェネレータとスプライト描画内容を更新"""
        if self._pt_is_moving:
            try:
                next(self.move_generator)  # type:ignore

                if self._pt_is_encount and di.ref.cmdmgr.is_empty:
                    # 戦闘開始
                    rate = 2.5
                    base = 5
                    threat = self._pt_on_route.threat  # type: ignore
                    if threat * rate + base < self.average_level_active:
                        # 背景確保
                        bgimage: px.Image = px.Image(px.width, px.height)
                        bgimage.blt(0, 0, px.screen, 0, 0, px.width, px.height)
                        # 獲得報酬の計算
                        factor = uniform(0.8, 1.2)  # ±20%
                        exp = max(1, round(1.33**threat * (1 + 0.2 * threat) * factor))
                        for mem in self.get_allmember():
                            # mem.param.exp += exp
                            mem.gain_exp(exp)
                        gold = max(1, round((threat + 1) * factor))
                        self.earn_gold(gold)
                        # メッセージ
                        cmd = CommonFieldMessage(
                            self.pt_msg_window,
                            msg_list=[
                                "今となってはこの程度の相手など",
                                "もはや敵ではなかった",
                                f"それぞれ{exp}の 経験値を得た",
                                f"{gold}ゴールドを　手に入れた",
                            ],
                        )
                        di.ref.cmdmgr.push_command(cmd)

                        # self._pt_is_encount = False
                        # レベルアップ処理制御シーンへ
                        parent = di.ref.scnmgr.get_now_scene()
                        di.ref.scnmgr.next_scene(
                            "rewards",
                            parent.build_context(),  # type: ignore
                            parent.message_window,  # type: ignore
                            bgimage,
                        )
                    elif self.get_pt_efx("escape_battle"):
                        cmd = CommonFieldMessage(
                            self.pt_msg_window,
                            msg_list=[
                                "煙幕で姿を隠しておいたお陰で",
                                "敵をやり過ごせたようだ・・・",
                            ],
                        )
                        di.ref.cmdmgr.push_command(cmd)
                        self.remove_pt_efx("escape_battle")
                    else:
                        di.ref.scnmgr.next_scene("battlesplash")
                    self._pt_is_encount = False
            except StopIteration:
                pass
        self._field_sprite.update()

    def draw(self, screen_x: int, screen_y: int):
        """パーティ先頭キャラの描画"""
        # パーティ先頭キャラの描画
        self._field_sprite.draw(screen_x // 2, screen_y // 2)

    def draw_ptinfo(self):
        # パーティー情報ウインドウの描画
        self.info_window.draw()
        offset = 3
        self.info_window.drawText(
            self.info_window.x + (Window._chip_size // 2) + offset,
            self.info_window.y + (Window._chip_size // 2) + offset,
            [
                [f"TURN:{self.past_turns:>6}"],
                [f"GOLD:{self._pt_golds:>6}"],
                [f"FOOD:{self._pt_foods:>6}"],
            ],
            px.COLOR_WHITE,
        )

    def save_party(self) -> dict:
        """セーブデータに保存するパラメタを辞書形式で返す"""
        return {
            "turns": self.past_turns,
            "foods": self._pt_foods,
            "golds": self._pt_golds,
            "point": self._current_point.id,
            "ptefx": list(self._pt_efx_cache),
        }

    def load_party(self, params: dict) -> None:
        """パーティ単位のパラメタをロードデータから反映"""
        self.past_turns = params.get("turns", 0)
        self._pt_foods = params.get("foods", 0)
        self._pt_golds = params.get("golds", 0)
        start_point = params.get("point", "p01")
        self._pt_efx_cache = set(params.get("ptefx", ""))
        self.set_current_point(start_point)
