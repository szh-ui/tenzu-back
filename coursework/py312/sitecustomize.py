"""Compatibility for the production snapshot, enabled only by environment.sh."""
import __future__
from importlib.machinery import SourceFileLoader
import sys
import uuid

if sys.version_info[:2] == (3, 12):
    from uuid6 import uuid7

    import mimetypes
    import os
    from urllib.parse import quote

    uuid.uuid7 = uuid7

    def guess_file_type(path, *, strict=True):
        return mimetypes.guess_type(quote(os.fsdecode(path)), strict=strict)

    mimetypes.guess_file_type = guess_file_type
    original_compile = SourceFileLoader.source_to_code

    def compile_source(self, data, path, *, _optimize=-1):
        if "/src/" in path and path.endswith("/commons/validators/fields/emails.py"):
            data = data.replace(b'AfterValidator(methodcaller("lower"))',
                                b'AfterValidator(lambda value: value.lower())')
        if "/src/" in path and (b"if TYPE_CHECKING:" in data or b" | {}" in data or b"Generator[" in data):
            return compile(data, path, "exec", flags=__future__.annotations.compiler_flag,
                           dont_inherit=True, optimize=_optimize)
        return original_compile(self, data, path, _optimize=_optimize)

    SourceFileLoader.source_to_code = compile_source
