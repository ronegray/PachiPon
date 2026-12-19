from gameutils.lib.window.window_base import Window
from helper import format_leftright, upper_int
import service_locater as di
from skill.skill_protocol import SkillDef, SkillType


def change_target_item(cmd):
    """選択アイテムを示す内部情報の変更"""
    try:
        cmd.target_item = cmd.skill_list[cmd.cursor_position[1]][cmd.cursor_position[0]]
        # self.set_description_string()
        set_description_string(cmd, cmd.windows["sub"])
    except IndexError:
        pass


def get_item_desc(target_item) -> list[str]:
    if isinstance(target_item["args"][0], SkillDef):
        desc = target_item["args"][0].description  # type: ignore
    else:
        desc = target_item["args"][0]
    return [desc]


def set_description_string(cmd, window: Window):
    """詳細ウインドウに表示する文字列を設定"""
    item_desc = get_item_desc(cmd.target_item)
    text_area_width = window.width - (Window._chip_size * 2)
    message_list = []
    i = start_row = 0

    for desc_string in item_desc:
        for i in range(0, len(desc_string) + 1):
            if (
                window.fontdata.font.text_width(  # type: ignore
                    desc_string[start_row : i + 1]
                )
                > text_area_width
            ):
                message_list.append(desc_string[start_row:i])
                start_row = i
        # 最後の残りを結合
        message_list.append(desc_string[start_row:i])
    window.set_message(message_list)


def generate_item_list(cmd, rank: int = -1, is_learn: bool = False):
    """メニュー項目リストの生成：スキル"""
    # コンテキストシチュエーションに応じてメニューカラム数変更
    # menu_cols = 1
    _menu_col_criteria = {"field": 1, "battle": 2}
    menu_cols = _menu_col_criteria.get(cmd.ctx.situation, 1)

    actor = cmd.ctx.actor
    if is_learn:
        tmplist = di.ref.sklrps.get_def_by_rank(rank)
    else:
        tmplist = actor.skills.get_learned_skill_def(cmd.ctx.situation)

    cmd.item_count = len(tmplist)
    if cmd.item_count <= 0:
        cmd.skill_list = [[{"id": "該当なし", "action": "None", "args": ["習得していない"]}]]
    else:
        if is_learn:
            target = cmd.ctx.target
            tmp_item_list = [
                [
                    {
                        # "id": format_leftright(skill_def.name, upper_int(skill_def.cost)), # type: ignore
                        "id": skill_texts(skill_def),  # type: ignore
                        "action": "None",
                        "args": [skill_def, skill_id],
                    }
                ]
                for skill_id, skill_def in tmplist.items()
                # ターゲットの習得済スキルは一覧に出さない
                if skill_id not in target.skills.get_learned_skill_id()
            ]
        else:
            tmp_item_list = [
                [
                    {
                        # "id": format_leftright(skill_def.name, upper_int(skill_def.cost)), # type: ignore
                        "id": skill_texts(skill_def),  # type: ignore
                        "action": "select_target",
                        "args": [skill_def],
                    }
                ]
                for skill_def in tmplist
            ]
        if len(tmp_item_list) <= 0:
            cmd.skill_list = [[{"id": "該当なし", "action": "None", "args": [""]}]]
        else:
            if menu_cols > 1:
                item_list_multicol(cmd, menu_cols, tmp_item_list)
            else:
                cmd.skill_list = tmp_item_list.copy()

    # cmd.menu_shape = [menu_cols, len(cmd.skill_list)]
    cmd.menu_shape = [min(cmd.item_count, menu_cols), len(cmd.skill_list)]


def skill_texts(skill_def: SkillDef) -> str:
    texts = format_leftright(f"{skill_def.name}", upper_int(skill_def.cost), 18)
    return f"{{icon:{SkillType(skill_def.skill_type).name}}}{texts}"


def item_list_multicol(cmd, menu_cols: int, tmp_item_list: list):
    """シチュエーション毎のメニューカラムに応じたアイテムリスト生成"""
    tmp_list = []
    cnt = 0
    for i, tmp_item in enumerate(tmp_item_list):
        if i % menu_cols == 0:
            tmp_list = [].copy()
        tmp_list.append(tmp_item[0])
        if len(tmp_list) == menu_cols:
            cmd.skill_list.append(tmp_list.copy())
            cnt += 2
    if len(tmp_item_list) != cnt:
        cmd.skill_list.append(tmp_list.copy())


def set_actor_name(cmd, window: Window):
    member = cmd.ctx.actor = cmd.ctx.allies[cmd.member_index]
    window.set_message([member.param.name])
