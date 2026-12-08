"""Load and validate Agent Skills–style skill packages."""

from __future__ import annotations

from pathlib import Path

from askt.skill.models import SkillPackage

# Documented size guard (bytes of scanned skill content).
MAX_SKILL_BYTES = 2_000_000


class SkillLoadError(ValueError):
    """Invalid or oversized skill package."""


def _total_scanned_bytes(skill_doc: Path, scripts: list[Path]) -> int:
    total = skill_doc.stat().st_size if skill_doc.is_file() else 0
    for script in scripts:
        try:
            total += script.stat().st_size
        except OSError:
            continue
    return total


def load_skill(path: str | Path) -> SkillPackage:
    """Validate ``path`` as a skill package requiring ``SKILL.md``."""
    root = Path(path).expanduser().resolve()
    if not root.exists():
        raise SkillLoadError(f"Skill path does not exist: {root}")
    if not root.is_dir():
        raise SkillLoadError(f"Skill path is not a directory: {root}")

    skill_doc = root / "SKILL.md"
    if not skill_doc.is_file():
        raise SkillLoadError(
            f"Invalid skill package: missing SKILL.md under {root}"
        )

    scripts: list[Path] = []
    scripts_dir = root / "scripts"
    if scripts_dir.is_dir():
        scripts = sorted(scripts_dir.rglob("*.py"))

    total = _total_scanned_bytes(skill_doc, scripts)
    if total > MAX_SKILL_BYTES:
        raise SkillLoadError(
            f"Skill too large: scanned {total} bytes exceeds limit "
            f"{MAX_SKILL_BYTES} (document bound: ~2MB of SKILL.md + scripts)"
        )

    return SkillPackage(path=root, skill_doc=skill_doc, scripts=scripts)
