"""Build the ISO tool library from the tables in ``tool_library/data``.

Run with ``python -m tool_assigner.library``.
"""

from .build import build_library, format_library, write_library

__all__ = ["build_library", "format_library", "write_library"]
