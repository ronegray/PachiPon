from dataclasses import dataclass, field
from command.command_protocol import CommandContext
from scene.scene_protocol import SITUATION
from entity.entity_base import EntityBase


@dataclass
class EntityContext(CommandContext):
    """Entityの行うCommandに対応するContext"""

    situation: SITUATION
    actor: EntityBase
    target: EntityBase
    allies: list[EntityBase] = field(default_factory=list)
    targets: list[EntityBase] = field(default_factory=list)
