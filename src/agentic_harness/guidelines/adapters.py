"""Load the pack from YAML files, validating it with pydantic.
"""

import re
from collections.abc import Callable
from pathlib import Path
from typing import Any, Literal, TypeVar

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from agentic_harness.guidelines.domain import (
    Category,
    Check,
    GuidelinePack,
    Library,
    PackError,
    PackInfo,
    Rule,
)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class _ContextModel(_Strict):
    max_lines: int = Field(gt=0)


class _PackModel(_Strict):
    name: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    version: str = Field(pattern=r"^\d+\.\d+\.\d+$")
    description: str
    categories: list[str] = Field(min_length=1)
    context: _ContextModel
    targets: list[Literal["agents-md", "claude-md", "copilot-instructions"]] = Field(min_length=1)


class _CheckModel(_Strict):
    kind: Literal["regex"]
    pattern: str

    @field_validator("pattern")
    @classmethod
    def _compiles(cls, value: str) -> str:
        try:
            re.compile(value)
        except re.error as exc:
            raise ValueError(f"invalid regex: {exc}") from exc
        return value


class _RuleModel(_Strict):
    id: str = Field(pattern=r"^[A-Z]+-\d{3}$")
    title: str = Field(min_length=3)
    level: Literal["must", "should"]
    text: str = Field(min_length=3)
    rationale: str = Field(min_length=3)
    applies_to: list[str] = Field(default_factory=lambda: ["**"], min_length=1)
    exclude: list[str] = Field(default_factory=list)
    check: _CheckModel | None = None


class _CategoryModel(_Strict):
    id: str
    prefix: str = Field(pattern=r"^[A-Z]+$")
    title: str
    rules: list[_RuleModel] = Field(min_length=1)


class _LibraryModel(_Strict):
    name: str
    purpose: str
    instead_of: list[str] = Field(default_factory=list)


_M = TypeVar("_M", bound=BaseModel)


def _format(path: Path, exc: ValidationError) -> list[str]:
    return [
        f"{path}: {'.'.join(str(p) for p in err['loc']) or '<root>'}: {err['msg']}"
        for err in exc.errors()
    ]


class YamlPackSource:
    """Reads `pack.yaml`, the listed `guidelines/<category>.yaml` files and `libraries.yaml`."""

    def __init__(self, root: Path) -> None:
        self.root = root

    def load(self) -> GuidelinePack:
        problems: list[str] = []
        pack = self._parse(self.root / "pack.yaml", _PackModel.model_validate, problems)
        if pack is None:
            raise PackError(problems)

        categories = [self._category(cid, problems) for cid in pack.categories]
        libraries = self._libraries(problems)

        seen: dict[str, str] = {}
        for cat in (c for c in categories if c is not None):
            for rule in cat.rules:
                where = f"guidelines/{cat.id}.yaml"
                if not rule.id.startswith(cat.prefix + "-"):
                    problems.append(f"{where}: {rule.id}: id must start with {cat.prefix}-")
                if rule.id in seen:
                    problems.append(f"{where}: {rule.id}: duplicate id (also in {seen[rule.id]})")
                seen[rule.id] = where
        if problems:
            raise PackError(problems)

        return GuidelinePack(
            info=PackInfo(
                name=pack.name,
                version=pack.version,
                description=pack.description,
                max_context_lines=pack.context.max_lines,
                targets=tuple(pack.targets),
            ),
            categories=tuple(c for c in categories if c is not None),
            libraries=libraries,
        )

    def _category(self, category_id: str, problems: list[str]) -> Category | None:
        path = self.root / "guidelines" / f"{category_id}.yaml"
        model = self._parse(path, _CategoryModel.model_validate, problems)
        if model is None:
            return None
        if model.id != category_id:
            problems.append(f"{path}: id: is {model.id!r}, pack.yaml lists {category_id!r}")
        rules = tuple(
            Rule(
                id=r.id,
                title=r.title,
                level=r.level,
                text=r.text,
                rationale=r.rationale,
                category=category_id,
                applies_to=tuple(r.applies_to),
                exclude=tuple(r.exclude),
                check=Check(kind=r.check.kind, pattern=r.check.pattern) if r.check else None,
            )
            for r in model.rules
        )
        return Category(id=category_id, prefix=model.prefix, title=model.title, rules=rules)

    def _libraries(self, problems: list[str]) -> tuple[Library, ...]:
        path = self.root / "libraries.yaml"
        if not path.exists():
            return ()

        def validate(data: Any) -> dict[str, list[_LibraryModel]]:
            if not isinstance(data, dict):
                raise ValueError("expected a mapping of language -> list of libraries")
            return {
                str(lang): [_LibraryModel.model_validate(item) for item in items or []]
                for lang, items in data.items()
            }

        parsed = self._parse(path, validate, problems)
        if parsed is None:
            return ()
        return tuple(
            Library(language=lang, name=m.name, purpose=m.purpose, instead_of=tuple(m.instead_of))
            for lang, items in sorted(parsed.items())
            for m in items
        )

    @staticmethod
    def _parse[T](path: Path, validate: Callable[[Any], T], problems: list[str]) -> T | None:
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            problems.append(f"{path}: file not found")
            return None
        except yaml.YAMLError as exc:
            problems.append(f"{path}: invalid YAML: {exc}")
            return None
        try:
            return validate(data)
        except ValidationError as exc:
            problems.extend(_format(path, exc))
        except ValueError as exc:
            problems.append(f"{path}: {exc}")
        return None
