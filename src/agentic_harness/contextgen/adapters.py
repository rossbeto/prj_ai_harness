"""Adapters of the contextgen context: Jinja2 template rendering"""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import jinja2

from agentic_harness.core.errors import HarnessError


class JinjaRenderer:
    def __init__(self, templates_dir: Path) -> None:
        self.env = jinja2.Environment(
            loader=jinja2.FileSystemLoader(templates_dir),
            undefined=jinja2.StrictUndefined,  # a typo is an error, not an empty string
            autoescape=False,  # Markdown output, not HTML  # noqa: S701
            trim_blocks=True,
            lstrip_blocks=True,
            keep_trailing_newline=True,
        )

    def render(self, template: str, context: Mapping[str, Any]) -> str:
        try:
            return self.env.get_template(template).render(context)
        except jinja2.TemplateError as exc:
            raise HarnessError(f"template {template}: {exc}") from exc
