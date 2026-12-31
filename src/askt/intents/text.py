"""Static text inventory. No imports from the inspected bundle."""

from __future__ import annotations

import fnmatch
import os
import re
from functools import lru_cache
from pathlib import Path, PurePosixPath

GRAMMARS = {
    ".py": "python",
    ".pyi": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".ts": "typescript",
    ".mts": "typescript",
    ".cts": "typescript",
    ".tsx": "tsx",
}
DOCUMENTS = {".md", ".markdown", ".txt", ".json", ".yaml", ".yml"}
IGNORE = {"node_modules", "__pycache__", "venv", "dist", "build"}


@lru_cache
def grammar(name):
    import tree_sitter_javascript as js
    import tree_sitter_python as py
    import tree_sitter_typescript as ts
    from tree_sitter import Language

    return Language(
        {
            "python": py.language,
            "javascript": js.language,
            "typescript": ts.language_typescript,
            "tsx": ts.language_tsx,
        }[name]()
    )


def _clean_comment(raw: str) -> str:
    if raw.startswith("/*"):
        inner = re.sub(r"^/\*+|\*+/$", "", raw)
        lines = [re.sub(r"^\s*\*\s?", "", line) for line in inner.splitlines()]
        return "\n".join(lines)
    return re.sub(r"^(?:#|//)\s?", "", raw)


def code(data, language, warn):
    from tree_sitter import Parser

    root = Parser(grammar(language)).parse(data.encode()).root_node
    if root.has_error:
        warn("syntax error, partial parse")
    stack = [root]
    while stack:
        node = stack.pop()
        if node.type in {"comment", "string", "template_string", "jsx_text"}:
            raw = node.text.decode()
            if node.type == "comment":
                value = _clean_comment(raw)
            elif node.type == "jsx_text":
                value = raw
            else:
                opening = re.match(r"(?i)[rubf]*", raw).end()
                width = 3 if raw[opening : opening + 3] in ("'" * 3, '"' * 3) else 1
                if raw[opening : opening + 1] not in {"'", '"', "`"}:
                    continue
                content = node.text
                for child in reversed(node.children):
                    if child.type in {"interpolation", "template_substitution"}:
                        start = child.start_byte - node.start_byte
                        end = child.end_byte - node.start_byte
                        content = content[:start] + b"{...}" + content[end:]
                value = content[opening + width : -width].decode()
            parent = node.parent
            context = {"syntax": parent.type if parent else "root"}
            if parent and parent.type == "expression_statement":
                grand = parent.parent
                if grand and grand.type in {"module", "block"}:
                    context["role"] = "docstring"
            call_args = None
            if parent and parent.type in {"argument_list", "arguments"}:
                call_args = parent
            elif (
                parent
                and parent.type == "keyword_argument"
                and parent.parent
                and parent.parent.type in {"argument_list", "arguments"}
            ):
                arg_name = parent.child_by_field_name("name")
                if arg_name:
                    context["keyword"] = arg_name.text[:64].decode(errors="replace")
                call_args = parent.parent
            if call_args and call_args.parent:
                function = call_args.parent.child_by_field_name("function")
                if function:
                    context["call"] = function.text[:160].decode(errors="replace")
            yield node.start_point.row + 1, node.type, value, context
        else:
            stack.extend(reversed(node.children))


def scalars(data, offset=0):
    import yaml

    # Compose nodes without constructing objects or expanding aliases.
    seen = set()

    def walk(node, path, has_label=False):
        if id(node) in seen:
            return
        seen.add(id(node))
        if isinstance(node, yaml.MappingNode):
            has_label = any(
                k.value == "label"
                and isinstance(v, yaml.ScalarNode)
                and v.value.strip()
                for k, v in node.value
            )
            for key, child in node.value:
                if not isinstance(key, yaml.ScalarNode):
                    yield from walk(key, path)
                    yield from walk(child, path)
                    continue
                field = [*path, key.value]
                yield (
                    offset + key.start_mark.line + 1,
                    "field",
                    key.value,
                    {"path": field},
                )
                yield from walk(child, field, has_label)
        elif isinstance(node, yaml.SequenceNode):
            for index, child in enumerate(node.value):
                yield from walk(child, [*path, index], has_label)
        elif isinstance(node, yaml.ScalarNode):
            yield (
                offset + node.start_mark.line + 1,
                "scalar",
                node.value,
                {"path": path, "has_label": has_label},
            )

    for root in yaml.compose_all(data, Loader=yaml.SafeLoader):
        yield from walk(root, [])


_MD_CONTAINERS = {
    "heading_open": "heading",
    "th_open": "table_header",
    "td_open": "table_cell",
    "list_item_open": "list_item",
    "blockquote_open": "blockquote",
    "paragraph_open": "paragraph",
}
_MD_CLOSERS = {k.replace("_open", "_close"): v for k, v in _MD_CONTAINERS.items()}


def document(data, suffix, warn):
    import yaml
    from markdown_it import MarkdownIt

    lines = data.splitlines(keepends=True)
    if suffix in {".json", ".yaml", ".yml"}:
        try:
            yield from scalars(data)
            return
        except yaml.YAMLError:
            warn("invalid structured text, using paragraphs")
    offset = 0
    if lines and lines[0].strip() == "---":
        for i, line in enumerate(lines[1:], 1):
            if line.strip() in {"---", "..."}:
                try:
                    yield from scalars("".join(lines[1:i]), 1)
                    offset = i + 1
                except yaml.YAMLError:
                    warn("invalid frontmatter")
                break
    row = 0
    containers: list[str] = []
    for token in MarkdownIt().enable("table").parse("".join(lines[offset:])):
        if token.type in _MD_CONTAINERS:
            containers.append(_MD_CONTAINERS[token.type])
        elif token.type in _MD_CLOSERS:
            if containers and containers[-1] == _MD_CLOSERS[token.type]:
                containers.pop()
        elif token.type in {"inline", "fence", "code_block", "html_block"}:
            line_no = offset + ((token.map or [row])[0]) + 1
            if token.type == "inline":
                if "heading" in containers:
                    yield line_no, "heading", token.content
                else:
                    if "table_header" in containers:
                        role = "table_header"
                    elif "table_cell" in containers:
                        role = "table_cell"
                    elif "blockquote" in containers:
                        role = "blockquote"
                    elif "list_item" in containers:
                        role = "list_item"
                    else:
                        role = "paragraph"
                    yield line_no, "inline", token.content, {"role": role}
            else:
                yield line_no, token.type, token.content
        if token.map:
            row = token.map[0]


def is_excluded(path: Path, rel: str, exclude=()) -> bool:
    """Match a bundle file or directory against Path objects or glob/path patterns."""
    if not exclude:
        return False
    posix_rel = PurePosixPath(rel)
    parts = posix_rel.parts
    for entry in exclude:
        if isinstance(entry, Path):
            if path == entry:
                return True
            try:
                if path.resolve() == entry.resolve():
                    return True
            except OSError:
                pass
            continue
        if not isinstance(entry, str):
            continue
        raw = entry.strip()
        if not raw:
            continue
        raw_path = Path(raw)
        if raw_path.is_absolute():
            if path == raw_path:
                return True
            try:
                if path.resolve() == raw_path.resolve():
                    return True
            except OSError:
                pass
            continue
        pattern = raw.replace("\\", "/")
        while pattern.startswith("./"):
            pattern = pattern[2:]
        pattern = pattern.rstrip("/")
        if not pattern:
            continue
        if "/" in pattern:
            if (
                rel == pattern
                or rel.startswith(pattern + "/")
                or fnmatch.fnmatch(rel, pattern)
                or posix_rel.match(pattern)
            ):
                return True
        else:
            if (
                path.name == pattern
                or fnmatch.fnmatch(path.name, pattern)
                or any(fnmatch.fnmatch(part, pattern) for part in parts[:-1])
            ):
                return True
    return False


def collect(root: Path, *, exclude=()):
    if not root.is_dir() or root.is_symlink():
        raise ValueError("Expected a skill directory")
    spans, notes = [], []

    def error(exc):
        notes.append(f"Unreadable directory: {exc.filename}")

    for folder, dirs, files in os.walk(root, onerror=error):
        folder_path = Path(folder)
        dirs[:] = sorted(
            d
            for d in dirs
            if not d.startswith(".")
            and d not in IGNORE
            and not (folder_path / d).is_symlink()
            and not is_excluded(
                folder_path / d,
                (folder_path / d).relative_to(root).as_posix(),
                exclude,
            )
        )
        for name in sorted(files):
            path = folder_path / name
            rel = path.relative_to(root).as_posix()
            if is_excluded(path, rel, exclude):
                continue
            ext = path.suffix.lower()

            def warn(reason, source=rel):
                notes.append(f"{source}: {reason}")

            if (
                name.startswith(".")
                or path.is_symlink()
                or not path.is_file()
                or ext not in GRAMMARS.keys() | DOCUMENTS
            ):
                warn("skipped")
                continue
            try:
                with path.open("rb") as stream:
                    raw = stream.read(1_000_001)
                if len(raw) > 1_000_000 or b"\0" in raw:
                    warn("oversized or binary")
                    continue
                data = raw.decode("utf-8-sig")
                rows = (
                    code(data, GRAMMARS[ext], warn)
                    if ext in GRAMMARS
                    else document(data, ext, warn)
                )
                for line, kind, value, *context in rows:
                    if value.strip():
                        spans.append(
                            {
                                "file": rel,
                                "line": line,
                                "kind": kind,
                                "text": value.strip(),
                                **(context[0] if context else {}),
                            }
                        )
            except (OSError, UnicodeError, RecursionError) as exc:
                warn(type(exc).__name__)
    return spans, notes


collect.version = 3
