from enum import Enum


class Tool(str, Enum):
    SELECT = "select"
    COMPONENT = "component"
    WIRE = "wire"
    DIRECT_WIRE = "direct_wire"
    TEXT = "text"
    ARROW = "arrow"
    HIGHLIGHT = "highlight"
