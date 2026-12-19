"""
シーンモジュール：バトル

- 移動中のルート脅威度に該当するエネミーの生成
- バトルコマンドの生成とユーザコマンド入力
- 算出イニシアチブ値の順にコマンドを実行し、結果を表示
"""

import logging
from random import choice
import pyxel as px
from gameutils.base.file.file_system import check_file
from gameutils.lib.window.window_base import Window
from const import ENEMY_ID_BASE
import service_locater as di
from helper import diceroll
from field_map import Route
from entity.base_sprite import BaseSprite
from entity.character import Character
from entity.enemy import Enemy
from entity.entity_param import EntityParam, EnemyParam, ActionPattern
from skill.skill_protocol import SkillID, DebuffType, SkillTargetType
from scene.scene_base import BaseScene
import command.entity_command as ent_cmd
from command.system_command import PartyDefeated
import command.entity_battle_command as btl_cmd
from entity.entity_base import EntityBase
from entity.entity_context import EntityContext


# ロギング設定
logger = logging.getLogger(__name__)


class SceneBattle(BaseScene):
    """バトルシーン"""

    _disp_addr_center: int = 128  # エネミースプライト配置のセンター位置
    _sprite_under: int = 156
    _status_width: int = 80
    _status_height: int = 48
    _enemy_name_suffix: list = ["Ａ", "Ｂ", "Ｃ", "Ｄ", "Ｅ", "Ｆ"]
    _enemy_commands: dict[ActionPattern, type[btl_cmd.CommandBaseBattle]] = {
        ActionPattern.ATTACK: btl_cmd.Attack,
        ActionPattern.ESCAPE: btl_cmd.EnemyEscape,
        ActionPattern.SKILL: btl_cmd.EnemySpecial,
        ActionPattern.SPECIAL: btl_cmd.EnemySpecial,
        ActionPattern.DEFEND: btl_cmd.DefenceMode,
    }

    def __init__(self):
        super().__init__()
        self.situation = "battle"
        self.initiative_dict: dict = {}  # イニシアチブ値格納辞書
        self.battle_commands: dict = {}  # 行動コマンド格納辞書
        self.is_battle_over: bool = False  # 戦闘終了フラグ
        # 背景用に直前画面からディザ済イメージ生成
        self.bgimage: px.Image = px.Image(px.width, px.height)
        self.bgimage.dither(0.3)
        self.bgimage.blt(0, 0, px.screen, 0, 0, px.width, px.height)
        # HP/MPバー
        self.baraddress = (0, 16)
        self.barsize = (70, 8)
        self.baroffset = (5, (17, 25))
        self.gaugeoffset = (
            self.baroffset[0] + 3,
            (self.baroffset[1][0] + 1, self.baroffset[1][1] + 1),
        )
        self.gaugesize = (64, 5)
        self.gaugecolor = {"hp": px.COLOR_LIME, "mp": px.COLOR_DARK_BLUE}
        # デバフアイコン
        self.debufficonaddress = (0, 8)
        self.debufficonoffset = (6, 35)
        # 戦闘メッセージ用ウインドウの生成
        message_pos = (0, 184)
        message_size = (px.width, 72)
        self.message_window = Window("basic", *message_pos, *message_size, "view", 0)
        self.message_window.update_row_max(self.message_window._max_msg_rows + 1)
        # 移動中ルート情報から脅威度を取得
        route: Route = di.ref.pt.get_current_route()
        threat = route.threat
        # 出現エネミーの決定
        candidate_list = di.ref.enmrps.get_threat_enemies(threat)
        enemy_id = candidate_list[px.rndi(0, len(candidate_list) - 1)]
        enemy_data = di.ref.enmrps.get_enemy(enemy_id)
        path = check_file(f"assets/image/{enemy_id}.bmp")
        if path is None:
            path = check_file("assets/image/unknown.bmp")
        enemy_image = px.Image.from_image(str(path))
        # エネミー出現数の算出
        from_size = min(enemy_data["bodysize"], diceroll(1))
        # 低脅威度で集団に襲われないよう調整
        from_threat = min(from_size, px.ceil(threat / 1.5) + 1)
        enemy_count = from_threat
        # エネミーインスタンスの生成
        sprite_offset = enemy_image.width // 8
        sprite_x = SceneBattle._disp_addr_center - (
            (enemy_image.width * enemy_count + sprite_offset * (enemy_count - 1)) // 2
        )

        self.enemy_list: list[Enemy] = []
        for i in range(enemy_count):
            # ベースパラメータ
            suffix = ""
            if enemy_count > 1:
                suffix = SceneBattle._enemy_name_suffix[i]
            base_param = EntityParam(
                name=enemy_data["name"] + suffix,
                strength=enemy_data["strength"],
                arcane=enemy_data["arcane"],
                endurance=enemy_data["endurance"],
                speed=enemy_data["speed"],
                luck=enemy_data["luck"],
                max_hp=diceroll(enemy_data["threat"] + enemy_data["level"]),
                max_mp=diceroll(enemy_data["threat"] + enemy_data["level"]),
                exp=enemy_data["exp"],
            )
            enemy_param = EnemyParam(
                threat=enemy_data["threat"],
                gold=diceroll(enemy_data["gold"]),
                hitdice=enemy_data["hitdice"],
                defvalue=enemy_data["defvalue"],
                magpenalty=enemy_data["magpenalty"],
                guardtype=enemy_data["guardtype"],
                weaktype=enemy_data["weaktype"],
                action_pattern=enemy_data["action_pattern"],
            )
            # スプライト
            enemy_sprite = BaseSprite(
                sprite_x,
                SceneBattle._sprite_under - enemy_image.height,
                enemy_image,
                0,
                0,
                enemy_image.width,
                enemy_image.height,
                px.COLOR_GREEN,
            )
            # 次のスプライト描画位置を更新
            sprite_x += enemy_image.width + sprite_offset
            # インスタンスをリストに追加
            self.enemy_list.append(Enemy(base_param, enemy_param, enemy_sprite, i + ENEMY_ID_BASE))
            # スキル定義
            for skill_name in enemy_data["skills"]:
                if len(skill_name):
                    skill_id = SkillID[skill_name]
                    self.enemy_list[-1].skills.learn_skill(skill_id)

        # メンバーステータスウインドウの生成
        status_offset = Window._chip_size // 2
        pt_mems = di.ref.pt.get_member_count()
        status_x = SceneBattle._disp_addr_center - (
            (SceneBattle._status_width * pt_mems + status_offset * (pt_mems - 1)) // 2
        )
        self.status_windows: list[Window] = []
        for i in range(0, pt_mems):
            self.status_windows.append(
                Window(
                    "basic",
                    status_x,
                    0,
                    SceneBattle._status_width,
                    SceneBattle._status_height,
                    "once",
                )
            )
            status_x += SceneBattle._status_width + status_offset
        self.barwidth = self.status_windows[0].width - (Window._chip_size * 2)

        # スプライトアドレスをステータスウインドウに準拠
        for i, mem in enumerate(di.ref.pt.get_allmember()):
            mem.sprite.x = self.status_windows[i].x
            mem.sprite.y = self.status_windows[i].y
            mem.sprite.w = self.status_windows[i].width
            mem.sprite.h = self.status_windows[i].height

        self.load_bgm()

    def load_bgm(self) -> None:
        """シーン切替時のBGMロード"""
        di.ref.sndmgr.request_bgm("battle")

    def select_enemy_target(self) -> tuple[Character, list[Character]]:
        """エネミーエンティティの敵対ターゲット決定"""
        target_list = di.ref.pt.get_active_member()
        target = choice(target_list)
        return target, target_list

    def calc_initiative(self):
        """全員のイニシアチブ値を算出してリスト化"""
        self.initiative_dict = {}
        all_member = di.ref.pt.get_allmember() + self.enemy_list
        for member in all_member:
            if member.is_alive:
                # イニシアチブデバフが掛かってる時は強制的に0値
                initiative = (
                    0
                    if member.debuff_list.get(DebuffType.INITIATIVE_ZERO, None)
                    else diceroll(3) + member.bonus_spd
                )
                self.initiative_dict[member.chara_id] = initiative

    def command_enemy_basic(self, enemy: Enemy, action: ActionPattern) -> btl_cmd.CommandBaseBattle:
        """エネミー物理系コマンドの生成"""
        target, target_list = self.select_enemy_target()
        ctx = self.build_context(enemy, target, self.enemy_list, target_list)
        enemy_command = SceneBattle._enemy_commands.get(action)
        if enemy_command is None:
            raise NameError
        return enemy_command(ctx, self.message_window)

    def command_enemy_skill(self, enemy: Enemy, action: ActionPattern) -> btl_cmd.CommandBaseBattle:
        """エネミー技系コマンドの生成"""

        # skill_id = choice(list(enemy.skills.get_learned_skill_id()))
        skill_id = choice(enemy.skills.get_learned_skill_id())
        skill_def = di.ref.sklrps.get_def(skill_id)
        if skill_def.target_type in (SkillTargetType.ALLY, SkillTargetType.ALLIES):  # type: ignore
            target = choice(self.enemy_list)
            target_list = self.enemy_list
        else:
            target, target_list = self.select_enemy_target()
        ctx = self.build_context(enemy, target, self.enemy_list, target_list)
        # enemy_command = getattr(btl_cmd, skill_def.effect_func)  # type: ignore
        # if enemy_command is None:
        #     raise NameError
        # return enemy_command(ctx, self.message_window, {"skillinfo": skill_def})
        return btl_cmd.CastSpellBattle(
            ctx, self.message_window, sel_cmd_dict={"skillinfo": skill_def}
        )

    def generate_enemy_commands(self):
        """エネミーのコマンドオブジェクト生成"""
        for enemy in self.enemy_list:
            if enemy.is_alive:
                action_index = diceroll(1) - 1
                action = enemy.eparam.action_pattern[action_index]
                if action in (ActionPattern.SKILL, ActionPattern.SPECIAL):
                    cmd = self.command_enemy_skill(enemy, action)
                else:
                    cmd = self.command_enemy_basic(enemy, action)
                self.battle_commands[enemy.chara_id] = cmd

    def update(self):
        """更新処理
        - 戦闘終了フラグ時は戦闘報酬コマンド発行
        - 生存エネミーが0の場合に戦闘終了フラグON
        - コマンドスタックがある場合はコマンド処理へ抜ける
          - ない場合は生存PTメンバー分のコマンド生成をループ実行
          - コマンド数が揃ったらエネミー側コマンドと行動順を決定してコマンドスタック追加
        """
        if di.ref.pt.get_pt_efx("escape_battle"):
            # 煙幕弾使用状態だと戦闘を抜ける
            di.ref.pt.remove_pt_efx("escape_battle")
            di.ref.scnmgr.previous_scene()
            return

        if self.is_battle_over and di.ref.cmdmgr.is_empty:
            # 戦闘限定デバフの解除
            [member.clear_battle_debuff() for member in di.ref.pt.get_active_member()]
            # 経験値取得＆レベルアップ処理シーンへ遷移
            di.ref.scnmgr.next_scene("afterbattle")
            return

        # 生存エネミーが0匹になったら戦闘終了して前のシーンに戻る
        if len([1 for enemy in self.enemy_list if enemy.is_alive]) == 0 and di.ref.cmdmgr.is_empty:
            # 戦闘終了フラグON
            self.is_battle_over = True
            return

        # パーティメンバーの死亡を考慮し先頭キャラ再チェック
        di.ref.pt.update_top_index()

        # コマンドスタックが存在する場合はシーンを抜けてコマンド処理へ
        if di.ref.cmdmgr.is_empty:
            # パーティメンバーが全員死亡したら初期ポイントへ連行
            if di.ref.pt.get_active_member_count() < 1:
                di.ref.cmdmgr.push_command(
                    PartyDefeated(
                        self.message_window, bgimage=self.bgimage, enemies=self.enemy_list
                    )
                )
                return
            # コマンドリストにアクティブメンバー数のコマンドが揃うまでループ
            if len(self.battle_commands.keys()) < di.ref.pt.get_active_member_count():
                di.ref.scnmgr.next_scene("battlemenu")
            else:
                # エネミー行動コマンドの生成
                self.generate_enemy_commands()
                # イニシアチブ値の計算
                self.calc_initiative()
                # イニシアチブ値の大きいコマンドがスタック上位に来るようpush
                # イニシアチブ値が同じ場合は、キャラクタIDの小さい方が先に行動する
                initiative_list = [
                    k
                    for k, _ in sorted(
                        self.initiative_dict.items(), key=lambda item: (item[1], -item[0])
                    )
                ]
                # ターンの最後（＝コマンドスタックリストの戦闘）にデバフ抵抗ロールを実行
                di.ref.cmdmgr.push_command(
                    ent_cmd.DebuffRecoverCheck(
                        self.build_context(
                            di.ref.pt.get_active_member()[0],
                            di.ref.pt.get_active_member()[0],
                            di.ref.pt.get_active_member(),
                            di.ref.pt.get_active_member(),
                        ),
                        self.message_window,
                    )
                )
                # バトルコマンドの定義
                for member_id in initiative_list:
                    di.ref.cmdmgr.push_command(self.battle_commands[member_id])
                self.battle_commands.clear()
        else:
            return None

    def draw(self):
        """描画処理
        - 背景（直前画面のスクリーンコピー）
        - メニュースタック
        - PTメンバーステータス
        - エネミー
        """
        # 背景描画
        px.blt(0, 0, self.bgimage, 0, 0, self.bgimage.width, self.bgimage.height)
        # ステータスウインドウ
        for i, wnd in enumerate(self.status_windows):
            wnd.draw()
            member = di.ref.pt.get_member(i)
            wnd.set_message([f"{member.param.name}"])
            state = [[text, px.COLOR_WHITE] for text in wnd.message_list]
            wnd.drawText(wnd.x + 6, wnd.y + 4, state)
            # HPゲージ
            gauge_hp = member.param.hp / member.max_hp * self.gaugesize[0]
            px.blt(
                wnd.x + self.baroffset[0],
                wnd.y + self.baroffset[1][0],
                0,
                *self.baraddress,
                *self.barsize,
                colkey=px.COLOR_BLACK,
            )
            px.rect(
                wnd.x + self.gaugeoffset[0],
                wnd.y + self.gaugeoffset[1][0],
                gauge_hp,
                self.gaugesize[1],
                self.gaugecolor["hp"],
            )
            px.text(
                wnd.x + self.gaugeoffset[0] + 1,
                wnd.y + self.gaugeoffset[1][0],
                f"HP:{member.param.hp}",
                px.COLOR_BLACK,
            )

            gauge_mp = member.param.mp / member.max_mp * self.gaugesize[0]
            px.blt(
                wnd.x + self.baroffset[0],
                wnd.y + self.baroffset[1][1],
                0,
                *self.baraddress,
                *self.barsize,
                colkey=px.COLOR_BLACK,
            )
            px.rect(
                wnd.x + self.gaugeoffset[0],
                wnd.y + self.gaugeoffset[1][1],
                gauge_mp,
                self.gaugesize[1],
                self.gaugecolor["mp"],
            )
            px.text(
                wnd.x + self.gaugeoffset[0] + 1,
                wnd.y + self.gaugeoffset[1][1],
                f"MP:{member.param.mp}",
                px.COLOR_BLACK,
            )

            # デバフアイコン
            icon_x, icon_y = self.debufficonoffset
            for dbf_id in member.debuff_list:
                px.blt(
                    wnd.x + icon_x + Window._chip_size * dbf_id,
                    wnd.y + icon_y,
                    0,
                    self.debufficonaddress[0] + Window._chip_size * dbf_id,
                    self.debufficonaddress[1],
                    Window._chip_size,
                    Window._chip_size,
                    colkey=px.COLOR_BLACK,
                )

        # エネミー
        for enemy in self.enemy_list:
            if enemy.is_alive:
                enemy.sprite.draw()

    def build_context(
        self,
        actor: EntityBase,
        target: EntityBase,
        ally_list: list,
        target_list: list,
    ) -> EntityContext:
        """エンティティコマンド用コンテキスト生成"""
        ctx = EntityContext(
            situation=self.situation,
            actor=actor,
            target=target,
            allies=ally_list,
            targets=target_list,
        )
        return ctx

    def transfer_battledata(self) -> tuple[EntityContext, dict, Window, px.Image]:
        """サブシーンへの戦闘関連データ受け渡し用"""
        member_list = di.ref.pt.get_allmember()
        member = [
            member
            for member in member_list
            if member.chara_id not in self.battle_commands.keys() and member.is_alive
        ]
        actor = target = member[0]

        ctx = self.build_context(actor, target, member_list, self.enemy_list)

        return (ctx, self.battle_commands, self.message_window, self.bgimage)


class SceneFixedBattle(BaseScene):
    """固定バトルシーン"""

    _disp_addr_center: int = 128  # エネミースプライト配置のセンター位置
    _sprite_under: int = 156
    _status_width: int = 80
    _status_height: int = 48
    _enemy_name_suffix: list = ["Ａ", "Ｂ", "Ｃ", "Ｄ", "Ｅ", "Ｆ"]
    # _enemy_commands: dict[ActionPattern, type[btl_cmd.CommandBaseEntity]] = {
    _enemy_commands: dict[ActionPattern, type[btl_cmd.CommandBaseBattle]] = {
        ActionPattern.ATTACK: btl_cmd.Attack,
        ActionPattern.ESCAPE: btl_cmd.EnemyEscape,
        ActionPattern.SKILL: btl_cmd.EnemySpecial,
        ActionPattern.SPECIAL: btl_cmd.EnemySpecial,
        ActionPattern.DEFEND: btl_cmd.DefenceMode,
    }

    def __init__(self, enemy_count: int, enemy_id: str, after_event_class=None):
        super().__init__()
        self.situation = "battle"
        self.initiative_dict: dict = {}  # イニシアチブ値格納辞書
        self.battle_commands: dict = {}  # 行動コマンド格納辞書
        self.is_battle_over: bool = False  # 戦闘終了フラグ
        self.afterbattle_evt_cmd = after_event_class
        # # 背景用に直前画面のスクリーンポインタからイメージ生成
        # self.bgimage: px.Image = px.Image(px.width, px.height)
        # bgpointer = self.bgimage.data_ptr()
        # bgpointer[:] = px.screen.data_ptr()
        # 背景用に直前画面からディザ済イメージ生成
        self.bgimage: px.Image = px.Image(px.width, px.height)
        self.bgimage.dither(0.3)
        self.bgimage.blt(0, 0, px.screen, 0, 0, px.width, px.height)
        # HP/MPバー
        self.baraddress = (0, 16)
        self.barsize = (70, 8)
        self.baroffset = (5, (17, 25))
        self.gaugeoffset = (
            self.baroffset[0] + 3,
            (self.baroffset[1][0] + 1, self.baroffset[1][1] + 1),
        )
        self.gaugesize = (64, 5)
        self.gaugecolor = {"hp": px.COLOR_LIME, "mp": px.COLOR_DARK_BLUE}
        # デバフアイコン
        self.debufficonaddress = (0, 8)
        self.debufficonoffset = (6, 35)
        # 戦闘メッセージ用ウインドウの生成
        message_pos = (0, 184)
        message_size = (px.width, 72)
        self.message_window = Window("basic", *message_pos, *message_size, "view", 0)
        self.message_window.update_row_max(self.message_window._max_msg_rows + 1)

        # # 移動中ルート情報から脅威度を取得
        # route: Route = di.ref.pt.get_current_route()
        # threat = route.threat
        # 出現エネミーの決定
        # candidate_list = di.ref.enmrps.get_threat_enemies(threat)
        # enemy_index = px.rndi(0, len(candidate_list) - 1)
        # enemy_data = candidate_list[enemy_index]
        # 引数からエネミー決定
        enemy_data = di.ref.enmrps.get_enemy(enemy_id)
        path = check_file(f"assets/image/{enemy_id}.bmp")
        if path is None:
            path = check_file("assets/image/unknown.bmp")
        enemy_image = px.Image.from_image(str(path))
        # # エネミー出現数の算出
        # from_size = min(enemy_data["bodysize"], diceroll(1))
        # # 低脅威度で集団に襲われないよう調整
        # from_threat = min(from_size, px.ceil(threat / 1.5) + 1)
        # enemy_count = from_threat

        # エネミーインスタンスの生成
        sprite_offset = enemy_image.width // 8
        sprite_x = SceneFixedBattle._disp_addr_center - (
            (enemy_image.width * enemy_count + sprite_offset * (enemy_count - 1)) // 2
        )

        self.enemy_list: list[Enemy] = []
        for i in range(enemy_count):
            # ベースパラメータ
            suffix = ""
            if len(self.enemy_list) > 1:
                suffix = SceneBattle._enemy_name_suffix[i]
            base_param = EntityParam(
                name=enemy_data["name"] + suffix,
                strength=enemy_data["strength"],
                arcane=enemy_data["arcane"],
                endurance=enemy_data["endurance"],
                speed=enemy_data["speed"],
                luck=enemy_data["luck"],
                max_hp=diceroll(enemy_data["threat"] + enemy_data["level"]),
                max_mp=diceroll(enemy_data["threat"] + enemy_data["level"]),
                exp=enemy_data["exp"],
            )
            enemy_param = EnemyParam(
                threat=enemy_data["threat"],
                gold=diceroll(enemy_data["gold"]),
                hitdice=enemy_data["hitdice"],
                defvalue=enemy_data["defvalue"],
                magpenalty=enemy_data["magpenalty"],
                guardtype=enemy_data["guardtype"],
                weaktype=enemy_data["weaktype"],
                action_pattern=enemy_data["action_pattern"],
            )
            # スプライト
            enemy_sprite = BaseSprite(
                sprite_x,
                SceneBattle._sprite_under - enemy_image.height,
                enemy_image,
                0,
                0,
                enemy_image.width,
                enemy_image.height,
                px.COLOR_GREEN,
            )
            # 次のスプライト描画位置を更新
            sprite_x += enemy_image.width + sprite_offset
            # インスタンスをリストに追加
            self.enemy_list.append(Enemy(base_param, enemy_param, enemy_sprite, i + ENEMY_ID_BASE))
            # スキル定義
            # self.enemy_list[-1].skills._learned_skills = enemy_data["skills"]
            for skill_name in enemy_data["skills"]:
                skill_id = SkillID[skill_name]
                self.enemy_list[-1].skills.learn_skill(skill_id)

        # メンバーステータスウインドウの生成
        status_offset = Window._chip_size // 2
        pt_mems = di.ref.pt.get_member_count()
        status_x = SceneBattle._disp_addr_center - (
            (SceneBattle._status_width * pt_mems + status_offset * (pt_mems - 1)) // 2
        )
        self.status_windows: list[Window] = []
        for i in range(0, pt_mems):
            self.status_windows.append(
                Window(
                    "basic",
                    status_x,
                    0,
                    SceneBattle._status_width,
                    SceneBattle._status_height,
                    "once",
                )
            )
            status_x += SceneBattle._status_width + status_offset

        # スプライトアドレスをステータスウインドウに準拠
        for i, mem in enumerate(di.ref.pt.get_allmember()):
            mem.sprite.x = self.status_windows[i].x
            mem.sprite.y = self.status_windows[i].y
            mem.sprite.w = self.status_windows[i].width
            mem.sprite.h = self.status_windows[i].height

        self.load_bgm()

        # # バトルシーンでは決定キーの入力を連打状態に更新する
        # # バトルシーンから抜ける際に復旧関数で元に戻す
        # _hold_frames, _repeat_frames = 4, 2
        # WindowInputHandler._wrapper.decide = lambda: (
        #     px.btnp(px.KEY_Z, _hold_frames, _repeat_frames)
        #     or px.btnp(px.GAMEPAD1_BUTTON_A, _hold_frames, _repeat_frames)
        # )

    def load_bgm(self) -> None:
        """シーン切替時のBGMロード"""
        di.ref.sndmgr.request_bgm("battle")

    # def select_enemy_target(self) -> tuple[int, list[Character]]:
    #     """エネミーエンティティの敵対ターゲット決定"""
    #     target_list = di.ref.pt.get_active_member()
    #     target_index = px.rndi(0, len(target_list) - 1)
    #     # return [target_list[target_index]]
    #     return target_index, target_list
    def select_enemy_target(self) -> tuple[Character, list[Character]]:
        """エネミーエンティティの敵対ターゲット決定"""
        target_list = di.ref.pt.get_active_member()
        target = choice(target_list)
        return target, target_list

    # def calc_initiative(self):
    #     """全員のイニシアチブ値を算出してリスト化"""
    #     self.initiative_dict = {}
    #     all_member = di.ref.pt.get_allmember() + self.enemy_list
    #     for member in all_member:
    #         if member.is_alive:
    #             initiative = diceroll(2) + member.bonus_spd
    #             self.initiative_dict[member.chara_id] = initiative
    def calc_initiative(self):
        """全員のイニシアチブ値を算出してリスト化"""
        self.initiative_dict = {}
        all_member = di.ref.pt.get_allmember() + self.enemy_list
        for member in all_member:
            if member.is_alive:
                # イニシアチブデバフが掛かってる時は強制的に0値
                initiative = (
                    0
                    if member.debuff_list.get(DebuffType.INITIATIVE_ZERO, None)
                    else diceroll(2) + member.bonus_spd
                )
                self.initiative_dict[member.chara_id] = initiative

    # def generate_enemy_commands(self):
    #     """エネミーのコマンドオブジェクト生成"""
    #     for enemy in self.enemy_list:
    #         if enemy.is_alive:
    #             action_index = diceroll(1) - 1
    #             action = enemy.eparam.action_pattern[action_index]

    #             target_index, target_list = self.select_enemy_target()
    #             ctx = self.build_context(
    #                 enemy, target_list[target_index], self.enemy_list, target_list
    #             )
    #             enemy_command = SceneBattle._enemy_commands.get(action)
    #             if enemy_command is None:
    #                 raise NameError
    #             self.battle_commands[enemy.chara_id] = enemy_command(ctx, self.message_window)
    def command_enemy_basic(self, enemy: Enemy, action: ActionPattern) -> btl_cmd.CommandBaseBattle:
        """エネミー物理系コマンドの生成"""
        target, target_list = self.select_enemy_target()
        ctx = self.build_context(enemy, target, self.enemy_list, target_list)
        enemy_command = SceneBattle._enemy_commands.get(action)
        if enemy_command is None:
            raise NameError
        return enemy_command(ctx, self.message_window)

    def command_enemy_skill(self, enemy: Enemy, action: ActionPattern) -> btl_cmd.CommandBaseBattle:
        """エネミー技系コマンドの生成"""

        skill_id = choice(list(enemy.skills.get_learned_skill_id()))
        skill_def = di.ref.sklrps.get_def(skill_id)
        if skill_def.target_type in (SkillTargetType.ALLY, SkillTargetType.ALLIES):  # type: ignore
            target = choice(self.enemy_list)
            target_list = self.enemy_list
        else:
            target, target_list = self.select_enemy_target()
        ctx = self.build_context(enemy, target, self.enemy_list, target_list)
        enemy_command = getattr(btl_cmd, skill_def.effect_func)  # type: ignore
        if enemy_command is None:
            raise NameError
        return enemy_command(ctx, self.message_window, {"skillinfo": skill_def})

    def generate_enemy_commands(self):
        """エネミーのコマンドオブジェクト生成"""
        for enemy in self.enemy_list:
            if enemy.is_alive:
                action_index = diceroll(1) - 1
                action = enemy.eparam.action_pattern[action_index]
                if action in (ActionPattern.SKILL, ActionPattern.SPECIAL):
                    cmd = self.command_enemy_skill(enemy, action)
                else:
                    cmd = self.command_enemy_basic(enemy, action)
                self.battle_commands[enemy.chara_id] = cmd

    def update(self):
        """更新処理
        - 戦闘終了フラグ時は戦闘報酬コマンド発行
        - 生存エネミーが0の場合に戦闘終了フラグON
        - コマンドスタックがある場合はコマンド処理へ抜ける
          - ない場合は生存PTメンバー分のコマンド生成をループ実行
          - コマンド数が揃ったらエネミー側コマンドと行動順を決定してコマンドスタック追加
          - 固定バトルは退却不能
        """
        if self.is_battle_over and di.ref.cmdmgr.is_empty:
            # 戦闘限定デバフの解除
            [member.clear_battle_debuff() for member in di.ref.pt.get_active_member()]
            # 指定イベントがある場合は勝利後イベントへ
            if self.afterbattle_evt_cmd:
                di.ref.cmdmgr.push_command(
                    self.afterbattle_evt_cmd(
                        self.build_context(
                            di.ref.pt.get_member(),
                            self.enemy_list[0],
                            di.ref.pt.get_allmember(),
                            self.enemy_list,
                        ),
                        self.message_window,
                        bgimage=self.bgimage,
                        enemy_list=self.enemy_list,
                    )
                )
                # 経験値取得＆レベルアップ処理シーンへ遷移
                di.ref.cmdmgr.set_on_empty([lambda: di.ref.scnmgr.next_scene("afterbattle")])
            else:
                di.ref.scnmgr.next_scene("afterbattle")
            return

        # 生存エネミーが0匹になったら戦闘終了して前のシーンに戻る
        if len([1 for enemy in self.enemy_list if enemy.is_alive]) == 0 and di.ref.cmdmgr.is_empty:
            # 戦闘終了フラグON
            self.is_battle_over = True
            return

        # # パーティメンバーが全員死亡したら初期ポイントへ連行
        # if di.ref.pt.get_active_member_count() < 1:
        #     di.ref.cmdmgr.push_command(
        #         PartyDefeated(self.message_window, bgimage=self.bgimage, enemies=self.enemy_list)
        #     )
        #     return

        # パーティメンバーの死亡を考慮し先頭キャラ再チェック
        di.ref.pt.update_top_index()

        # コマンドスタックが存在する場合はシーンを抜けてコマンド処理へ
        if di.ref.cmdmgr.is_empty:
            # パーティメンバーが全員死亡したら初期ポイントへ連行
            if di.ref.pt.get_active_member_count() < 1:
                di.ref.cmdmgr.push_command(
                    PartyDefeated(
                        self.message_window, bgimage=self.bgimage, enemies=self.enemy_list
                    )
                )
                return
            # コマンドリストにアクティブメンバー数のコマンドが揃うまでループ
            if len(self.battle_commands.keys()) < di.ref.pt.get_active_member_count():
                di.ref.scnmgr.next_scene("battlemenu")
            else:
                # エネミー行動コマンドの生成
                self.generate_enemy_commands()
                # イニシアチブ値の計算
                self.calc_initiative()
                # イニシアチブ値の大きいコマンドがスタック上位に来るようpush
                initive_list = [
                    k for k, _ in sorted(self.initiative_dict.items(), key=lambda item: item[1])
                ]
                # ターンの最後（＝コマンドスタックリストの戦闘）にデバフ抵抗ロールを実行
                di.ref.cmdmgr.push_command(
                    ent_cmd.DebuffRecoverCheck(
                        self.build_context(
                            di.ref.pt.get_active_member()[0],
                            di.ref.pt.get_active_member()[0],
                            di.ref.pt.get_active_member(),
                            di.ref.pt.get_active_member(),
                        ),
                        self.message_window,
                    )
                )
                # バトルコマンドの定義
                for member_id in initive_list:
                    di.ref.cmdmgr.push_command(self.battle_commands[member_id])
                self.battle_commands.clear()
        else:
            return None

    def draw(self):
        """描画処理
        - 背景（直前画面のスクリーンコピー）
        - メニュースタック
        - PTメンバーステータス
        - エネミー
        """
        # 背景描画
        # px.dither(0.3)
        px.blt(0, 0, self.bgimage, 0, 0, self.bgimage.width, self.bgimage.height)
        # px.dither(1)
        # ステータスウインドウ
        for i, wnd in enumerate(self.status_windows):
            wnd.draw()
            member = di.ref.pt.get_member(i)
            wnd.set_message([f"{member.param.name}"])
            state = [[text, px.COLOR_WHITE] for text in wnd.message_list]
            wnd.drawText(wnd.x + 6, wnd.y + 4, state)
            # HPゲージ
            gauge_hp = member.param.hp / member.max_hp * self.gaugesize[0]
            px.blt(
                wnd.x + self.baroffset[0],
                wnd.y + self.baroffset[1][0],
                0,
                *self.baraddress,
                *self.barsize,
                colkey=px.COLOR_BLACK,
            )
            px.rect(
                wnd.x + self.gaugeoffset[0],
                wnd.y + self.gaugeoffset[1][0],
                gauge_hp,
                self.gaugesize[1],
                self.gaugecolor["hp"],
            )
            px.text(
                wnd.x + self.gaugeoffset[0] + 1,
                wnd.y + self.gaugeoffset[1][0],
                f"HP:{member.param.hp}",
                px.COLOR_BLACK,
            )

            gauge_mp = member.param.mp / member.max_mp * self.gaugesize[0]
            px.blt(
                wnd.x + self.baroffset[0],
                wnd.y + self.baroffset[1][1],
                0,
                *self.baraddress,
                *self.barsize,
                colkey=px.COLOR_BLACK,
            )
            px.rect(
                wnd.x + self.gaugeoffset[0],
                wnd.y + self.gaugeoffset[1][1],
                gauge_mp,
                self.gaugesize[1],
                self.gaugecolor["mp"],
            )
            px.text(
                wnd.x + self.gaugeoffset[0] + 1,
                wnd.y + self.gaugeoffset[1][1],
                f"MP:{member.param.mp}",
                px.COLOR_BLACK,
            )

            # デバフアイコン
            icon_x, icon_y = self.debufficonoffset
            for dbf_id in member.debuff_list:
                px.blt(
                    wnd.x + icon_x + Window._chip_size * dbf_id,
                    wnd.y + icon_y,
                    0,
                    self.debufficonaddress[0] + Window._chip_size * dbf_id,
                    self.debufficonaddress[1],
                    Window._chip_size,
                    Window._chip_size,
                    colkey=px.COLOR_BLACK,
                )

        # エネミー
        for enemy in self.enemy_list:
            if enemy.is_alive:
                enemy.sprite.draw()

    def build_context(
        self,
        actor: EntityBase,
        target: EntityBase,
        ally_list: list,
        target_list: list,
    ) -> EntityContext:
        """エンティティコマンド用コンテキスト生成"""
        ctx = EntityContext(
            situation=self.situation,
            actor=actor,
            target=target,
            allies=ally_list,
            targets=target_list,
        )
        return ctx

    def transfer_battledata(self) -> tuple[EntityContext, dict, Window, px.Image]:
        """サブシーンへの戦闘関連データ受け渡し用"""
        member_list = di.ref.pt.get_allmember()
        member = [
            member
            for member in member_list
            if member.chara_id not in self.battle_commands.keys() and member.is_alive
        ]
        actor = target = member[0]

        ctx = self.build_context(actor, target, member_list, self.enemy_list)

        return (ctx, self.battle_commands, self.message_window, self.bgimage)
