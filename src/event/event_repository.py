"""
イベント情報管理モジュール
- マスタ定義ファイルの情報を保持
- 指定したEventTypeとEventIDのイベント情報を提供
"""

import logging
from gameutils.base.file.file_system import check_file, read_json
from assets.asset_map import AssetID, AssetMap
from .event_protocol import EventType, EventID, Event

# ロギング設定
logger = logging.getLogger(__name__)


class EventRepository:
    _master_def: dict[tuple[EventType, EventID], Event]

    def __init__(self) -> None:
        """JSONファイルを読み込んでイベント定義を初期化する"""
        # イベント定義
        path_check = AssetMap.get_assetpath(AssetID.DATA_EVENT)
        json_path = check_file(path_check)
        if json_path:
            event_data = read_json(json_path)
        else:
            errmsg = "イベント定義データファイルが見つかりません"
            logger.critical(errmsg, exc_info=True)
            raise FileNotFoundError(errmsg)
        # イベントメッセージ
        path_check = AssetMap.get_assetpath(AssetID.DATA_EVENT_MESSAGE)
        json_path = check_file(path_check)
        if json_path:
            event_message = read_json(json_path)
        else:
            errmsg = "イベントメッセージ定義データファイルが見つかりません"
            logger.critical(errmsg, exc_info=True)
            raise FileNotFoundError(errmsg)

        # イベントリポジトリ構築
        EventRepository._master_def = {}
        for event in event_data:
            type_str = event.get("event_type")
            id_str = event.get("event_id")

            if hasattr(EventType, type_str) and hasattr(EventID, id_str):
                event_type = EventType[type_str]
                event_id = EventID[id_str]

                # データ不備時の救済措置
                event_text = event_message.get(id_str, {}).get(type_str)
                if event_text is None:
                    logger.warning(
                        f"キー[{event_type, event_id}]に該当するメッセージデータがありません"
                    )
                    event_text = {}
                event_obj = Event(
                    event_type=event_type,
                    event_id=event_id,
                    event_value=event.get("event_value", 0),
                    event_name=event_text.get("event_name", "Unknown"),
                    event_messages=event_text.get("messages", ["Undefined"]),
                )

                EventRepository._master_def[(event_type, event_id)] = event_obj
            else:
                if not hasattr(EventType, type_str):
                    logger.warning(f"Warning: EventType.{type_str} is not defined.")
                if not hasattr(EventID, id_str):
                    logger.warning(f"Warning: EventID.{id_str} is not defined.")

    @classmethod
    def get_event(cls, event_type: EventType, event_id: EventID) -> Event | None:
        """指定されたEventTypeとEventIDのイベント定義を取得する"""
        return cls._master_def.get((event_type, event_id))

    @classmethod
    def get_all_definitions(cls) -> list[Event]:
        """すべてのイベント定義を取得する"""
        return [evt for evt in cls._master_def.values()]

    @classmethod
    def get_defs_by_type(cls, event_type: EventType) -> list[Event]:
        """指定されたイベント種類のすべてのイベント定義を取得する"""
        return [evt for evt in cls._master_def.values() if evt.event_type == event_type]
