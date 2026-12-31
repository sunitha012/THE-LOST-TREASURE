"""Domain models for suspects and branching interrogation dialogues."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class DialogueChoice:
    """A player dialogue option leading to another node and optional side effects."""

    label: str
    next_node_id: str | None
    decision_key: str | None = None
    decision_value: str | None = None
    requires_clue: str | None = None
    grants_clue_id: str | None = None
    grants_clue_title: str | None = None
    grants_clue_desc: str | None = None
    is_critical_clue: bool = False


@dataclass(frozen=True)
class DialogueNode:
    """A single line/beat in a suspect's interrogation tree."""

    node_id: str
    speaker: str
    mood: str  # "neutral" | "defensive" | "guarded" | "relieved"
    text: str
    choices: list[DialogueChoice] = field(default_factory=list)


@dataclass(frozen=True)
class Suspect:
    """Character metadata and dialogue graph for Richard, Eleanor, or Victor."""

    suspect_id: str
    name: str
    role: str
    personality: str
    motive_summary: str
    portrait_key: str
    nodes: dict[str, DialogueNode]
    start_node_id: str = "start"

    def get_node(self, node_id: str) -> DialogueNode:
        return self.nodes.get(node_id, self.nodes[self.start_node_id])
