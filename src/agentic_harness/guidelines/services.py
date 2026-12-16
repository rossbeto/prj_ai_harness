"""Use cases over the guideline pack: lookup, scoping and search."""

import difflib
import re

from agentic_harness.guidelines.domain import GuidelinePack, Rule, UnknownRuleError

_TOKEN = re.compile(r"[a-z0-9]+")
# Weights for where a query token matches. An exact id match beats everything.
_W_ID, _W_TITLE, _W_TEXT = 10, 3, 1


def _tokens(text: str) -> set[str]:
    return set(_TOKEN.findall(text.lower()))


class GuidelineService:
    def __init__(self, pack: GuidelinePack) -> None:
        self.pack = pack
        self._by_id = {r.id: r for r in pack.rules}

    def all_rules(self) -> tuple[Rule, ...]:
        return self.pack.rules

    def get_rule(self, rule_id: str) -> Rule:
        rule = self._by_id.get(rule_id.strip().upper())
        if rule is None:
            close = difflib.get_close_matches(rule_id.upper(), list(self._by_id), n=3)
            raise UnknownRuleError(rule_id, close)
        return rule

    def rules_for(self, path: str) -> tuple[Rule, ...]:
        """Rules that cover a repo-relative path."""
        return tuple(r for r in self.pack.rules if r.applies_to_path(path))

    def search(self, query: str, limit: int = 5) -> list[Rule]:
        """Rank rules by token overlap with id, title and text; ties: must first, then id."""
        wanted = _tokens(query)
        if not wanted:
            raise ValueError("search query is empty")
        scored: list[tuple[int, Rule]] = []
        for rule in self.pack.rules:
            score = (
                _W_ID * len(wanted & _tokens(rule.id.replace("-", "")))
                + _W_ID * (query.strip().upper() == rule.id)
                + _W_TITLE * len(wanted & _tokens(rule.title))
                + _W_TEXT * len(wanted & _tokens(rule.text))
            )
            if score:
                scored.append((score, rule))
        scored.sort(key=lambda sr: (-sr[0], sr[1].level != "must", sr[1].id))
        return [rule for _, rule in scored[:limit]]
