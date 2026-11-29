# import sys
# import os
# # カレントディレクトリにsrcを追加
# sys.path.append(os.path.abspath("src"))
# os.chdir("src")

# from entity.party import Party

# def test_クランプなしはダメージをそのまま返す():
#     assert Party.field_damage(10, 0) == 0
#     assert Party.field_damage(10, 10) == 10
#     assert Party.field_damage(10, 11) == 11
#     assert Party.field_damage(0, 0) == 11
#     assert Party.field_damage(0, 1) == 11

# def test_クランプありは最大値マイナス1で止まる():
#     assert Party.field_damage(10, 0, True) == 0
#     assert Party.field_damage(10, 9, True) == 9
#     assert Party.field_damage(10, 10, True) == 9
#     assert Party.field_damage(10, 11, True) == 9
#     assert Party.field_damage(0, 1, True) == 0
#     assert Party.field_damage(0, 0, True) == 11
