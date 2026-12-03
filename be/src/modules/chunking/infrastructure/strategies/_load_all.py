# Importing a strategy module runs its @register. Add new strategy modules here.
from . import (  # noqa: F401
    code_ast,
    contextual,
    fixed_size,
    markdown_header,
    parent_child,
    proposition,
    recursive,
    semantic,
    sentence,
    table,
    whole_document,
)
