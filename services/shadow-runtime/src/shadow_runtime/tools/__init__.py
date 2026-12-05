"""Action tool catalog and admission gate for FEAT-006 planning.

Tools are the admitted action vocabulary a planning turn may propose. The
catalog carries a schema version, the PolicyRule category, the connector service,
and the handler for each tool; the runtime validates one call against that
catalog and never executes the action itself.
"""

from shadow_runtime.tools.catalog import (
    ACTION_TOOLS,
    ToolCall,
    ToolCatalog,
    ToolDispatcher,
    ToolEntry,
    load_tool_catalog,
)
from shadow_runtime.tools.errors import (
    ToolCallRejected,
    ToolRejection,
    ToolSchemaError,
)
from shadow_runtime.tools.handlers import HANDLERS, ToolProposal

__all__ = [
    "ACTION_TOOLS",
    "HANDLERS",
    "ToolCall",
    "ToolCallRejected",
    "ToolCatalog",
    "ToolDispatcher",
    "ToolEntry",
    "ToolProposal",
    "ToolRejection",
    "ToolSchemaError",
    "load_tool_catalog",
]
