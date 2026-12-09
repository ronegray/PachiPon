"""
CommandProtocolのみを相手にするスタック型Invoker
"""

from typing import Callable
from command.command_base import CommandProtocol
from command.command_protocol import DisplayInfo, CommandPhase


def _render(display_info: DisplayInfo) -> None:
    """DisplayInfoを実際に画面へ出す処理"""
    display_info.target.draw()
    if display_info.message:
        if display_info.is_change:
            if isinstance(display_info.message, list):
                for message in display_info.message:
                    display_info.target.add_message(message)
            else:
                display_info.target.add_message(display_info.message)
            display_info.is_change = False
        display_info.target.draw_message()

    if display_info.graphic_command:
        for cmd in display_info.graphic_command:
            cmd()


class CommandManager:
    """push/popのコマンドスタックを持つ、唯一の共通Invoker。"""

    _commands: list[CommandProtocol]
    _on_empty: list[Callable] | None
    is_pause: bool = False

    def __init__(self) -> None:
        CommandManager._commands = []
        CommandManager._on_empty = None

    @property
    def stack_count(self) -> int:
        """スタックに積まれたコマンド数"""
        return len(self._commands)

    @property
    def is_empty(self) -> bool:
        """スタックが空かどうか。ターン進行等は呼び出し元がこれだけを見て
        判断する（空になった理由がEntity系かSystem系かは関知しない）。
        """
        return len(self._commands) == 0

    def pause_command(self, set_pause: bool) -> None:
        """コマンドマネージャの実行を抑止する"""
        CommandManager.is_pause = set_pause

    def set_on_empty(self, callbacks: list[Callable] | None) -> None:
        """スタックが空になった時に実行する関数を登録"""
        self._on_empty = callbacks

    def push_command(self, command: CommandProtocol) -> None:
        """新しいCommandをスタックの最上段に積む。
        どの具象Commandかは一切問わない。型としてCommandProtocolを
        満たしてさえいれば、Entity系・System系を問わず受け入れる。
        """
        self._commands.append(command)

    def clear_commands(self) -> None:
        """コマンドスタックのクリア"""
        self._commands.clear()
        self._on_empty = None

    def update(self) -> None:
        """スタック最上段のみを1フレーム分進行させる。"""
        if CommandManager.is_pause:
            # ポーズ中は早期リターン
            return
        if self.is_empty:
            return
        if self._commands[-1].update() == CommandPhase.FIN:
            self._commands.pop()
            if self._on_empty and self.is_empty:
                for cmd in self._on_empty:
                    cmd()
                self._on_empty = None

    def draw(self) -> None:
        """スタック最上段のみ描画"""
        if CommandManager.is_pause:
            # ポーズ中は早期リターン
            return
        if self.is_empty:
            return
        display_info = self._commands[-1].draw()
        _render(display_info)
