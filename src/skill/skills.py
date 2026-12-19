"""
スキル管理モジュール

キャラクタエンティティ毎に保持する、
所持スキルのリストおよびデータ取得
"""

import logging
from dataclasses import dataclass
from helper import diceroll
from scene.scene_protocol import SITUATION
from skill.skill_protocol import SkillID, SkillDef
from skill.skill_repository import SkillRepository

# ロギング設定
logger = logging.getLogger(__name__)


@dataclass
class Skills:
    """スキル管理クラス（Chacacter/Enemyのコンポーネント）"""

    def __init__(self, owner_id: int):
        self.owner: int = owner_id
        # self._learned_skills: set[SkillID] = set()
        self._learned_skills: dict[SkillID, None] = {}

    def change_owner(self, new_owner_id: int) -> None:
        """インスタンス自体を他キャラの持ち物へ変更"""
        self.owner = new_owner_id

    def learn_skill(self, skill_id: SkillID):
        """指定したスキルを習得済リストに追加"""
        if skill_id not in SkillID:
            errmsg = f"スキルIDが定義されていません：ID={skill_id}"
            logger.critical(errmsg, exc_info=True)
            raise ValueError(errmsg)
        # self._learned_skills.add(skill_id)
        self._learned_skills[skill_id] = None

    # def inherit_skill(self, skill_ids: set[SkillID]) -> set[SkillID]:
    #     """スキルの継承"""
    #     self._learned_skills = skill_ids
    #     return self._learned_skills

    def get_skills(self, skill_id: SkillID) -> SkillDef | None:
        """指定したIDのスキル情報を取得"""
        if skill_id not in self._learned_skills:
            errmsg = f"未習得のスキルIDが指定されました：ID={skill_id}"
            logger.warning(errmsg)
            exit()
        return SkillRepository.get_def(skill_id)

    # def get_learned_skill_id(self) -> set[SkillID]:
    #     """習得済スキルのIDセット情報を取得"""
    #     return self._learned_skills
    def get_learned_skill_id(self) -> list[SkillID]:
        """習得済スキルのIDセット情報を取得"""
        return list(self._learned_skills.keys())

    # def get_learned_skill_def(self, situation: SITUATION = "system") -> set[SkillDef]:
    #     """習得済スキルの定義情報を取得"""
    #     criteria = {
    #         "field": 0b0010,
    #         "battle": 0b0110,
    #     }  # シチュエーション毎条件のマスク値
    #     result: set = set()  # 結果格納用セット
    #     for skill_id in self._learned_skills:
    #         skill_def = self.get_skills(skill_id)
    #         if skill_def is None:
    #             continue
    #         else:
    #             if (skill_def.target_type & criteria.get(situation, 0b1111)) > 0b1:
    #                 result.add(skill_def)
    #     return result
    def get_learned_skill_def(self, situation: SITUATION = "system") -> list[SkillDef]:
        """習得済スキルの定義情報を取得"""
        criteria = {
            "field": 0b0010,
            "battle": 0b0110,
        }  # シチュエーション毎条件のマスク値
        result: list = []  # 結果格納用セット
        for skill_id in self._learned_skills:
            skill_def = self.get_skills(skill_id)
            if skill_def is None:
                continue
            else:
                if (skill_def.target_type & criteria.get(situation, 0b1111)) > 0b1:
                    result.append(skill_def)
        return result

    def calc_damage(self, skill_def: SkillDef) -> int:
        """魔法ダメージ計算（実処理）"""
        return diceroll(int(skill_def.effect_value))

    def save_skill(self) -> list:
        """セーブデータに保存するパラメタをlist形式で返す
        ※jsonはsetをdump出来ない為"""
        # skill_list = list(self._learned_skills)
        # return skill_list
        return self.get_learned_skill_id()

    """スキルデータロードはlearn_skillで行う為ロード用関数は無し"""
