"""Parser for ***plain specification files."""

from plain_parser.plain_file import (
    get_filename_from_module_name,
    get_module_name_from_filename,
    parse_module_chain,
    plain_file_parser,
)

__all__ = ["get_filename_from_module_name", "get_module_name_from_filename", "parse_module_chain", "plain_file_parser"]
