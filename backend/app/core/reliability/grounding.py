"""Unified grounding validator for free-text LLM output.

Every lever that phrases natural language (kiosk upsell, win-back campaigns,
discovery reasons) needs the same discipline: reject any output that
mentions a fact (item, restaurant, price, percentage) not present in what we
actually handed the model. Before this module, each lever had its own
hand-rolled `_validate_grounding` doing the same three checks slightly
differently. This module is the one place that logic lives now.

`churn_search.py`'s query-parsing validation is a different shape (a
whitelist-drop over structured enum fields, not text-scanning for invented
facts) and is not migrated here. It's already the right pattern for
structured, non-prose LLM output; forcing it through this text-oriented API
would be a worse fit, not a simplification.
"""

import re
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class NumericCheck:
    """A regex pattern extracting numeric claims from text (e.g. dollar
    amounts, percentages), and the set of values actually allowed to appear.
    Any match not in allowed_values fails validation.
    """

    pattern: str
    allowed_values: set[str]
    tolerance: float = 0.001

    def find_violations(self, text: str) -> list[str]:
        matches = re.findall(self.pattern, text)
        violations = []
        for match in matches:
            if self._is_allowed(match):
                continue
            violations.append(match)
        return violations

    def _is_allowed(self, matched_value: str) -> bool:
        try:
            matched_float = float(matched_value)
        except ValueError:
            return matched_value in self.allowed_values
        for allowed in self.allowed_values:
            try:
                if abs(matched_float - float(allowed)) <= self.tolerance:
                    return True
            except ValueError:
                continue
        return False


@dataclass
class GroundingSpec:
    required_substrings: list[str] = field(default_factory=list)
    numeric_checks: list[NumericCheck] = field(default_factory=list)
    max_field_lengths: dict[str, int] = field(default_factory=dict)


@dataclass
class GroundingResult:
    passed: bool
    reason: Optional[str] = None
    repaired: bool = False  # reserved: this validator only rejects, never repairs in place


def validate(fields: dict[str, str], spec: GroundingSpec) -> GroundingResult:
    """Validate a dict of LLM output fields (e.g. {"headline": ..., "subtext": ...})
    against a GroundingSpec. Returns the first failure found, or passed=True.
    """
    combined_text = " ".join(str(v) for v in fields.values())

    for required in spec.required_substrings:
        if required.lower() not in combined_text.lower():
            return GroundingResult(passed=False, reason=f"missing required mention: {required!r}")

    for check in spec.numeric_checks:
        violations = check.find_violations(combined_text)
        if violations:
            return GroundingResult(passed=False, reason=f"unexpected value(s) not in allowed set: {violations}")

    for field_name, max_length in spec.max_field_lengths.items():
        value = fields.get(field_name, "")
        if len(value) > max_length:
            return GroundingResult(passed=False, reason=f"{field_name} exceeds max length {max_length}")

    return GroundingResult(passed=True)
