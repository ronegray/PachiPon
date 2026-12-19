"""
テキスト処理管理マネージャ

- 指定フォントサイズに対応するフォントファイルの定義
- 影付きテキスト描画関数
"""

import re

# from dataclasses import dataclass
from functools import lru_cache
# from typing import Dict, Tuple, Union

# import pyxel

from dataclasses import dataclass
import pyxel as px
from ...libconfig import ResourcePath
from gameutils.base.text.text_protocol import FONT_SIZE_NAME


@dataclass
class FontData:
    """フォント名とフォントオブジェクトの対応付け"""

    name: FONT_SIZE_NAME  # サイズ名
    font: px.Font | None  # フォントオブジェクト
    height: int = 6  # フォントの高さ


class FontManager:
    """フォント管理クラス"""

    _fontdata: dict[FONT_SIZE_NAME, FontData] = {}

    @classmethod
    def initialize(cls):
        """フォント情報を設定(BDFフォントの場合はフォントファイルのSIZEを取得)"""
        font_file_name: dict[FONT_SIZE_NAME, str] = {
            "small": "default",
            "basic": ResourcePath.FONT_BASIC,
            "large": ResourcePath.FONT_LARGE,
        }
        for size_name, file_name in font_file_name.items():
            if size_name == "small":
                cls._fontdata[size_name] = FontData(size_name, None, 4)
                continue

            if file_name.endswith(".bdf"):
                with open(file_name, mode="r", encoding="utf-8") as f:
                    data = f.readline()
                    while data.find("SIZE") == -1:
                        data = f.readline()
                tmpdata = FontData(
                    size_name,
                    px.Font(file_name),
                    int(data.split(" ")[1]),
                )
                cls._fontdata[size_name] = tmpdata
            else:
                match size_name:
                    case "basic":
                        cls._fontdata[size_name].height = 9
                    case "large":
                        cls._fontdata[size_name].height = 13

    @classmethod
    def get_fontdata(cls, size_name: FONT_SIZE_NAME) -> FontData:
        """フォント"""
        return cls._fontdata[size_name]


def shadowed_text(
    x: float,
    y: float,
    txt: str,
    col: int,
    font: px.Font | None = None,
    shadow_col: int = px.COLOR_BLACK,
    shadow_hr: int = 1,
    shadow_vt: int = 1,
) -> None:
    """影付き文字の描画"""
    px.text(x + shadow_hr, y + shadow_vt, txt, shadow_col, font)  # 影文字の描画
    px.text(x, y, txt, col, font)  # 影文字の描画


"""Pyxel: 文字列の途中にアイコンや色変更を挟んで描画するサンプル（B方式: セグメント列）

書式:
    {icon:名前}     アイコン1個。名前は alias で付けた別名、または番号（0始まり）
    {color:色}      以降の文字色を変更。色はパレット番号 または COLORS の名前
    {color:reset}   文字色を基準色（draw_text に渡した col）に戻す
    {{              リテラルの '{'

使い方（px.init 後、日本語BDFフォントを読み込んだ状態で）:

    font = px.Font("misaki_gothic.bdf")           # 使用するBDFフォント

    # 用途ごとにIconSetを作る（画像は1枚。バンク番号 または px.Image）
    # w, h はシート上の1マスのサイズ（= 全角1文字サイズ）
    attr = IconSet(img=0, w=font.text_width("あ"), h=8, colkey=0)   # 属性アイコン
    attr.alias("fire", 0)
    attr.alias("water", 1)

    kind = IconSet(img=px.images[1], w=8, h=8, colkey=0)          # アイテム種別アイコン
    kind.alias("sword", 0)

    # draw 内
    draw_text(10, 10, "弱点: {icon:fire}{icon:water}", 7, font, attr)
    draw_text(10, 20, "武器: {icon:sword}  番号指定: {icon:3}", 7, font, kind)
    draw_text(10, 30, "{color:red}警告{color:reset}: {color:10}黄色{color:reset}に戻る", 7, font, attr)

    # 中央寄せ
    segs = parse("{icon:fire}火属性")
    draw(x - measure(segs, font, attr) // 2, y, segs, 7, font, attr)

    # 既存の文字数チェックには、アイコンを＿1文字・色指定を空にした文字列を渡す
    len(to_plain("HP {icon:fire} {color:red}10"))   # -> 8

新しいマークの追加手順:
    1. セグメントのクラスを作り、width / draw / plain を実装する
    2. TAGS に「タグ名: 引数(str)からセグメントを作る関数」を1行足す
    （正規表現と parse / draw / measure / to_plain は触らなくてよい）

前提（守られている限り、コメントアウトした検証コードは不要）:
    - 画像はマスのサイズ w x h で割り切れ、マスより小さくない
    - 別名は英数字・かな漢字・_ のみで、数字だけの名前にしない
    - 別名の番号、{icon:番号} の番号は 0 〜 マス総数-1 の範囲内
    - {icon:名前} の名前は、alias 済みの別名か番号である
    - {種類:引数} の種類は TAGS にあるもの、{color:名前} の名前は COLORS にあるもの
    ※ コメントアウトした行は、行頭の "# "（2文字）を消せば元に戻る
"""


# ---------------------------------------------------------------------------
# アイコンシート
# ---------------------------------------------------------------------------
class IconSet:
    """1枚のアイコンシートと、その名前表"""

    def __init__(self, img: int | px.Image, w: int, h: int, colkey: int, dy: int = 0):
        # バンク番号なら Image に解決し、以後は Image だけを扱う
        self.image = px.images[img] if isinstance(img, int) else img
        self.w = w
        self.h = h
        self.colkey = colkey
        self.dy = dy  # 縦位置の微調整が必要な場合のみ使う

        self.cols = self.image.width // w
        self._aliases: dict[str, int] = {}

    def alias(self, name: str, index: int) -> None:
        """番号 index のアイコンに別名を付ける"""
        self._aliases[name] = index

    def _index_of(self, name: str) -> int:
        idx = self._aliases.get(name)
        if idx is not None:
            return idx
        idx = int(name)
        return idx

    def blt(self, x: int, y: int, name: str) -> None:
        i = self._index_of(name)
        u = (i % self.cols) * self.w
        v = (i // self.cols) * self.h
        px.blt(x, y + self.dy, self.image, u, v, self.w, self.h, self.colkey)


# ---------------------------------------------------------------------------
# 描画時の状態
# ---------------------------------------------------------------------------


class Context:
    """draw / measure の間だけ使う入れ物。フォント・アイコン・現在の色を持つ"""

    def __init__(self, font, icons: IconSet, col: int = 0):
        self.font = font
        self.icons = icons
        self.base_col = col  # 基準色（{color:reset} で戻る先）
        self.col = col  # 現在の色（ColorSeg が書き換える）


# ---------------------------------------------------------------------------
# セグメント（マークの種類ごとに1クラス）
#   width(ctx)  : 表示幅(px)。幅を持たないマークは 0
#   draw(x,y,ctx): 描画（状態を変えるだけのマークは ctx を書き換える）
#   plain(ph)   : to_plain 用の文字。アイコンは ph、幅のないマークは ""
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class TextSeg:
    """通常のテキスト片"""

    text: str

    def width(self, ctx: Context) -> int:
        return ctx.font.text_width(self.text)

    def draw(self, x: int, y: int, ctx: Context) -> None:
        shadowed_text(x, y, self.text, ctx.col, ctx.font)

    def plain(self, placeholder: str) -> str:
        return self.text


@dataclass(frozen=True)
class IconSeg:
    """アイコン1個（名前で IconSet を引く）"""

    name: str

    def width(self, ctx: Context) -> int:
        return ctx.icons.w

    def draw(self, x: int, y: int, ctx: Context) -> None:
        ctx.icons.blt(x, y, self.name)

    def plain(self, placeholder: str) -> str:
        return placeholder


@dataclass(frozen=True)
class ColorSeg:
    """文字色の変更。color が None のときは基準色に戻す（{color:reset}）"""

    color: int | None

    def width(self, ctx: Context) -> int:
        return 0

    def draw(self, x: int, y: int, ctx: Context) -> None:
        ctx.col = ctx.base_col if self.color is None else self.color

    def plain(self, placeholder: str) -> str:
        return ""


Segment = TextSeg | IconSeg | ColorSeg


# ---------------------------------------------------------------------------
# 色の指定
# ---------------------------------------------------------------------------

# {color:名前} で使える色名。ゲーム固有の名前（"weak" など）もここに足せる
COLORS = {
    "black": px.COLOR_BLACK,
    "navy": px.COLOR_NAVY,
    "purple": px.COLOR_PURPLE,
    "green": px.COLOR_GREEN,
    "brown": px.COLOR_BROWN,
    "dark_blue": px.COLOR_DARK_BLUE,
    "light_blue": px.COLOR_LIGHT_BLUE,
    "white": px.COLOR_WHITE,
    "red": px.COLOR_RED,
    "orange": px.COLOR_ORANGE,
    "yellow": px.COLOR_YELLOW,
    "lime": px.COLOR_LIME,
    "cyan": px.COLOR_CYAN,
    "gray": px.COLOR_GRAY,
    "pink": px.COLOR_PINK,
    "peach": px.COLOR_PEACH,
}


def _to_color(arg: str) -> int | None:
    """{color:引数} の引数を色の値にする。reset は None（= 基準色に戻す）"""
    if arg == "reset":
        return None
    if arg.isdigit():
        return int(arg)  # パレット番号
    return COLORS[arg]  # 色名


# ---------------------------------------------------------------------------
# タグの登録（タグ名 → 引数(str)からセグメントを作る関数）
# ---------------------------------------------------------------------------

TAGS = {
    "icon": IconSeg,
    "color": lambda arg: ColorSeg(_to_color(arg)),
}


# ---------------------------------------------------------------------------
# パース関数
# ---------------------------------------------------------------------------

_TAG_RE = re.compile(
    r"""
    \{\{                    # "{{" : リテラルの "{"
    |                       # または
    \{                      # "{種類:引数}" : マーク
        (?P<kind>\w+)       #   種類（タグ名）。TAGS のキー
        :                   #   区切り
        (?P<arg>[^{}]*)     #   引数（{ と } 以外の文字、空でもよい）
    \}
""",
    re.VERBOSE,
)


@lru_cache(maxsize=256)
def parse(s: str) -> tuple[Segment, ...]:
    """マーク入り文字列を、テキスト片とマークのセグメント列に分解する。

    結果はキャッシュされる（同じ文字列を毎フレーム渡してもパースは1回）。
    """
    segs = []
    buf = []  # 連続するテキストを貯める

    def flush() -> None:
        text = "".join(buf)
        if text:
            segs.append(TextSeg(text))
        buf.clear()

    pos = 0
    for m in _TAG_RE.finditer(s):
        buf.append(s[pos : m.start()])
        if m["kind"] is None:  # "{{"
            buf.append("{")
        else:  # "{種類:引数}"
            flush()
            segs.append(TAGS[m["kind"]](m["arg"]))
        pos = m.end()
    buf.append(s[pos:])
    flush()
    return tuple(segs)


# ---------------------------------------------------------------------------
# 文字列長の確認用
# ---------------------------------------------------------------------------

ICON_PLACEHOLDER = "＿"  # アイコン1個を表す全角1文字


def to_plain(s: str, placeholder: str = ICON_PLACEHOLDER) -> str:
    """アイコンを placeholder（既定: 全角＿）1文字に、色指定などを空にした文字列を返す。

    "{{" も "{" 1文字に変換されるので、戻り値の len() が「表示上の文字数」になる。
    文字数チェックなど、既存の str 向け処理に渡す用途。
    ※ 幅(px)の計算には使わず、measure() を使うこと（＿の幅とアイコン幅が
      一致する保証はなく、半角/全角が混在する場合は幅が文字数に比例しないため）。
    """
    return "".join(seg.plain(placeholder) for seg in parse(s))


# ---------------------------------------------------------------------------
# 測定・描画関数
# ---------------------------------------------------------------------------


def measure(segs: tuple[Segment, ...], font, icons: IconSet) -> int:
    """表示幅(px)を返す。中央寄せ・右寄せ・折り返し判定などに使う"""
    ctx = Context(font, icons)
    return sum(seg.width(ctx) for seg in segs)


def draw(x: int, y: int, segs: tuple[Segment, ...], col: int, font, icons: IconSet) -> None:
    """パース済みセグメント列を描画する。x を進めながら順に描く。

    col は基準色。{color:reset} はこの色に戻す。
    """
    ctx = Context(font, icons, col)
    for seg in segs:
        seg.draw(x, y, ctx)
        x += seg.width(ctx)


def draw_text(x: int, y: int, s: str, col: int, font, icons: IconSet) -> None:
    """px.text の置き換え用。マークを含まない文字列は素通しで描く"""
    if "{" not in s:
        shadowed_text(x, y, s, col, font)
        return
    draw(x, y, parse(s), col, font, icons)
