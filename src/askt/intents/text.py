"""Static text inventory. No imports from the inspected bundle."""

from __future__ import annotations

import os
import re
from functools import lru_cache
from pathlib import Path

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
                value = re.sub(r"^(#|//|/\*+)|\*/$", "", raw)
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
            if (
                parent
                and parent.type in {"argument_list", "arguments"}
                and parent.parent
            ):
                function = parent.parent.child_by_field_name("function")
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
    previous = ""
    for token in MarkdownIt().enable("table").parse("".join(lines[offset:])):
        if token.type in {"inline", "fence", "code_block", "html_block"}:
            kind = "heading" if previous == "heading_open" else token.type
            yield offset + ((token.map or [row])[0]) + 1, kind, token.content
        if token.map:
            row = token.map[0]
        previous = token.type


def collect(root: Path, *, exclude=()):
    if not root.is_dir() or root.is_symlink():
        raise ValueError("Expected a skill directory")
    spans, notes = [], []

    def error(exc):
        notes.append(f"Unreadable directory: {exc.filename}")

    for folder, dirs, files in os.walk(root, onerror=error):
        dirs[:] = sorted(
            d
            for d in dirs
            if not d.startswith(".")
            and d not in IGNORE
            and not (Path(folder) / d).is_symlink()
        )
        for name in sorted(files):
            path = Path(folder) / name
            if path in exclude:
                continue
            rel = path.relative_to(root).as_posix()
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


collect.version = 2
