"""Guidelines domain: rules, categories, libraries and the pack. Pure, stdlib only."""

from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Literal

from agentic_harness.core.errors import HarnessError

Level = Literal["must", "should"]


class PackError(HarnessError):
    """The pack is invalid. `problems` lists every problem, each with its file and location."""

    def __init__(self, problems: list[str]) -> None:
        self.problems = problems
        super().__init__(f"invalid pack ({len(problems)} problems):\n  " + "\n  ".join(problems))


class UnknownRuleError(HarnessError):
    def __init__(self, rule_id: str, suggestions: list[str]) -> None:
        self.rule_id = rule_id
        self.suggestions = suggestions
        hint = f"; did you mean {', '.join(suggestions)}?" if suggestions else ""
        super().__init__(f"unknown rule id {rule_id!r}{hint}")


@dataclass(frozen=True)
class Check:
    """A deterministic check for a rule. Used by eval graders and the audit evaluator."""

    kind: Literal["regex"]
    pattern: str


@dataclass(frozen=True)
class Rule:
    id: str
    title: str
    level: Level
    text: str
    rationale: str
    category: str
    applies_to: tuple[str, ...] = ("**",)
    exclude: tuple[str, ...] = ()
    check: Check | None = None

    def applies_to_path(self, path: str) -> bool:
        """True if the rule covers this repo-relative POSIX path."""
        p = PurePosixPath(path)
        return any(p.full_match(g) for g in self.applies_to) and not any(
            p.full_match(g) for g in self.exclude
        )


@dataclass(frozen=True)
class Category:
    id: str
    prefix: str
    title: str
    rules: tuple[Rule, ...]

    @property
    def must(self) -> tuple[Rule, ...]:
        return tuple(r for r in self.rules if r.level == "must")

    @property
    def should(self) -> tuple[Rule, ...]:
        return tuple(r for r in self.rules if r.level == "should")


@dataclass(frozen=True)
class Library:
    language: str
    name: str
    purpose: str
    instead_of: tuple[str, ...] = ()


@dataclass(frozen=True)
class PackInfo:
    name: str
    version: str
    description: str
    max_context_lines: int
    targets: tuple[str, ...]

    @property
    def label(self) -> str:
        return f"{self.name}@{self.version}"


@dataclass(frozen=True)
class GuidelinePack:
    info: PackInfo
    categories: tuple[Category, ...]
    libraries: tuple[Library, ...] = field(default=())

    @property
    def rules(self) -> tuple[Rule, ...]:
        """All rules in pack order (category order, then file order)."""
        return tuple(r for c in self.categories for r in c.rules)
