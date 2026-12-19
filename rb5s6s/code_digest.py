"""Digest of the code of a set of package modules, used as a cache key.

`import_closure` lists the package modules that a set of modules imports, directly or indirectly.
`digest` hashes their syntax trees without docstrings, so that a change of a comment or of a
docstring leaves the digest unchanged and a change of the code moves it.
"""
from __future__ import annotations

import ast
import hashlib
import pathlib
from typing import Optional

PACKAGE = pathlib.Path(__file__).resolve().parent

_DIGEST_CACHE: dict = {}


def _stamp(files) -> tuple:
    """(path, modification time, size) of each file: the key under which a digest is reused."""
    out = []
    for f in files:
        try:
            st = f.stat()
            out.append((str(f), st.st_mtime_ns, st.st_size))
        except OSError:
            out.append((str(f), None, None))
    return tuple(out)


def imports_of(path: pathlib.Path) -> set:
    """Package modules that one file imports, with relative or absolute import statements."""
    out: set = set()
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError):
        return out
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom):
            if n.level == 1:
                out |= {n.module.split(".")[0]} if n.module else {a.name for a in n.names}
            elif n.module and n.module.split(".")[0] == "rb5s6s":
                parts = n.module.split(".")
                out |= {parts[1]} if len(parts) > 1 else {a.name for a in n.names}
        elif isinstance(n, ast.Import):
            out |= {a.name.split(".")[1] for a in n.names if a.name.startswith("rb5s6s.")}
    return {m for m in out if (PACKAGE / f"{m}.py").is_file()}


def import_closure(roots, exclude=frozenset()) -> tuple:
    """Paths of every package module that the named modules import, directly or indirectly."""
    seen: set = set()
    todo = list(roots)
    while todo:
        m = todo.pop()
        if m in seen or m in exclude:
            continue
        seen.add(m)
        todo += sorted(imports_of(PACKAGE / f"{m}.py") - seen)
    return tuple(PACKAGE / f"{m}.py" for m in sorted(seen))


def _ast_without_docstrings(src: str) -> str:
    """Dump of the syntax tree of `src` with docstrings and other bare string statements removed."""
    tree = ast.parse(src)

    def prose(stmt) -> bool:
        return isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant) \
            and isinstance(stmt.value.value, str)

    for node in ast.walk(tree):
        for field in ("body", "orelse", "finalbody"):
            stmts = getattr(node, field, None)
            if isinstance(stmts, list) and stmts and any(prose(s) for s in stmts):
                kept = [s for s in stmts if not prose(s)]
                setattr(node, field, kept or ([ast.Pass()] if field == "body" else []))
    return ast.dump(ast.fix_missing_locations(tree), annotate_fields=True, include_attributes=False)


def _code_payload(path: pathlib.Path) -> bytes:
    """Bytes hashed for one module: its syntax tree without docstrings, or the raw bytes if the
    module cannot be parsed."""
    try:
        return _ast_without_docstrings(path.read_text(encoding="utf-8")).encode("utf-8")
    except (SyntaxError, UnicodeDecodeError):
        return path.read_bytes()


def digest(files) -> Optional[str]:
    """First sixteen hexadecimal digits of the sha256 of the code of `files`, or None if a file
    is missing."""
    files = tuple(files)
    if not files or not all(f.is_file() for f in files):
        return None
    key = _stamp(files)
    if key in _DIGEST_CACHE:
        return _DIGEST_CACHE[key]
    h = hashlib.sha256()
    for f in files:
        h.update(f.name.encode("utf-8") + b"\n" + _code_payload(f) + b"\n")
    out = h.hexdigest()[:16]
    if len(_DIGEST_CACHE) > 64:
        _DIGEST_CACHE.clear()
    _DIGEST_CACHE[key] = out
    return out
