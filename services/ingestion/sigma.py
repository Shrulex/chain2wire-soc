"""Safe, deterministic evaluator for a deliberately bounded Sigma YAML subset.

Supported: simple field selections, lists (OR), lists of alternative maps,
AND within a selection, OR across alternatives, contains/startswith/endswith,
exists, cased, cidr, parentheses, boolean operators and N/all-of patterns.
Regex, pipelines, aggregations, correlation rules, timeframe and arbitrary
backend processing are rejected rather than guessed.
"""
from __future__ import annotations

import fnmatch
import hashlib
import ipaddress
import re
import uuid
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Mapping

import yaml
from yaml.events import AliasEvent
from yaml.nodes import MappingNode
from yaml.constructor import ConstructorError

MAX_RULE_BYTES = 16 * 1024
MAX_YAML_NODES = 2_000
MAX_YAML_DEPTH = 12
MAX_YAML_ALIASES = 64
MAX_SELECTIONS = 20
MAX_FIELDS_PER_SELECTION = 80
MAX_VALUES_PER_FIELD = 32
MAX_ACTIVE_RULES = 50
MAX_REPLAY_EVENTS = 5_000
SUPPORTED_MODIFIERS = {"contains", "startswith", "endswith", "exists", "all", "cased", "cidr"}
SUPPORTED_LEVELS = {"informational", "low", "medium", "high", "critical"}
SUPPORTED_STATUS = {"stable", "test", "experimental", "deprecated", "unsupported"}
SUPPORTED_WINDOWS_SERVICES = {"security", "application", "system"}
SUPPORTED_CATEGORIES = {
    "process_creation", "network_connection", "authentication", "account_logon",
    "process", "network", "unknown",
}


class SigmaRuleValidationError(ValueError):
    """A rule uses malformed YAML or a Sigma feature outside the safe subset."""


class _BoundedSafeLoader(yaml.SafeLoader):
    def __init__(self, stream: Any):
        self._alias_count = 0
        super().__init__(stream)

    def compose_node(self, parent: Any, index: Any) -> Any:
        if self.check_event(AliasEvent):
            self._alias_count += 1
            if self._alias_count > MAX_YAML_ALIASES:
                raise SigmaRuleValidationError(
                    f"YAML exceeds the {MAX_YAML_ALIASES}-alias import limit"
                )
        return super().compose_node(parent, index)

    def construct_mapping(self, node: MappingNode, deep: bool = False) -> dict[str, Any]:
        if not isinstance(node, MappingNode):
            raise ConstructorError(None, None, "expected a YAML mapping", node.start_mark)
        result: dict[str, Any] = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str):
                raise SigmaRuleValidationError("all YAML mapping keys must be strings")
            if key in result:
                raise SigmaRuleValidationError(f"duplicate YAML key: {key}")
            result[key] = self.construct_object(value_node, deep=deep)
        return result


@dataclass(frozen=True)
class FieldMatcher:
    field: str
    modifiers: tuple[str, ...]
    values: tuple[Any, ...]


@dataclass(frozen=True)
class CompiledSigmaRule:
    rule_id: str
    title: str
    level: str
    status: str
    tags: tuple[str, ...]
    logsource: dict[str, str]
    sha256: str
    yaml_text: str
    selections: dict[str, tuple[tuple[FieldMatcher, ...], ...]]
    condition_ast: Any

    def metadata(self, *, version: int | None = None, enabled: bool = True) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "title": self.title,
            "level": self.level,
            "status": self.status,
            "tags": list(self.tags),
            "logsource": dict(self.logsource),
            "sha256": self.sha256,
            "version": version,
            "enabled": enabled,
        }


_TOKEN = re.compile(
    r"\s*(?:(?P<left>\()|(?P<right>\))|(?P<number>\d+)|"
    r"(?P<word>[A-Za-z_][A-Za-z0-9_.*-]*|\*))"
)
_SELECTION_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]{0,63}$")
_FIELD_NAME = re.compile(r"^[A-Za-z0-9_.$:-]{1,128}$")


class _ConditionParser:
    def __init__(self, expression: str, selection_names: set[str]):
        if not isinstance(expression, str) or not expression.strip() or len(expression) > 512:
            raise SigmaRuleValidationError("Sigma condition must be a non-empty string of at most 512 characters")
        self.tokens: list[str] = []
        position = 0
        while position < len(expression):
            match = _TOKEN.match(expression, position)
            if not match:
                raise SigmaRuleValidationError(
                    f"unsupported condition syntax at character {position + 1}"
                )
            token = match.group("left") or match.group("right") or match.group("number") or match.group("word")
            self.tokens.append(token)
            position = match.end()
        self.position = 0
        self.selection_names = selection_names

    def _peek(self) -> str | None:
        return self.tokens[self.position] if self.position < len(self.tokens) else None

    def _take(self) -> str:
        token = self._peek()
        if token is None:
            raise SigmaRuleValidationError("unexpected end of Sigma condition")
        self.position += 1
        return token

    def _accept(self, value: str) -> bool:
        if (self._peek() or "").casefold() == value:
            self.position += 1
            return True
        return False

    def parse(self) -> Any:
        result = self._parse_or()
        if self._peek() is not None:
            raise SigmaRuleValidationError(f"unexpected token in Sigma condition: {self._peek()}")
        return result

    def _parse_or(self) -> Any:
        node = self._parse_and()
        while self._accept("or"):
            node = ("or", node, self._parse_and())
        return node

    def _parse_and(self) -> Any:
        node = self._parse_not()
        while self._accept("and"):
            node = ("and", node, self._parse_not())
        return node

    def _parse_not(self) -> Any:
        if self._accept("not"):
            return ("not", self._parse_not())
        return self._parse_primary()

    def _parse_primary(self) -> Any:
        if self._accept("("):
            node = self._parse_or()
            if not self._accept(")"):
                raise SigmaRuleValidationError("unclosed parenthesis in Sigma condition")
            return node

        token = self._take()
        if token.casefold() == "all" or token.isdigit():
            if not self._accept("of"):
                raise SigmaRuleValidationError("quantified condition must use 'all of' or 'N of'")
            pattern = self._take()
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.*-]{0,80}|\*", pattern):
                raise SigmaRuleValidationError("invalid selection wildcard in Sigma condition")
            matching = [name for name in self.selection_names if fnmatch.fnmatchcase(name, pattern)]
            if not matching:
                raise SigmaRuleValidationError(
                    f"Sigma condition wildcard '{pattern}' does not match any declared selection"
                )
            count = None if token.casefold() == "all" else int(token)
            if count is not None and (count < 1 or count > MAX_SELECTIONS):
                raise SigmaRuleValidationError("quantified Sigma condition count must be between 1 and 20")
            return ("of", count, pattern)

        if not _SELECTION_NAME.fullmatch(token):
            raise SigmaRuleValidationError(f"invalid selection name in Sigma condition: {token}")
        if token not in self.selection_names:
            raise SigmaRuleValidationError(f"Sigma condition references unknown selection '{token}'")
        return ("selection", token)


def _validate_yaml_tree(value: Any) -> None:
    nodes = 0
    active: set[int] = set()

    def visit(item: Any, depth: int) -> None:
        nonlocal nodes
        nodes += 1
        if nodes > MAX_YAML_NODES:
            raise SigmaRuleValidationError(f"YAML exceeds the {MAX_YAML_NODES}-node import limit")
        if depth > MAX_YAML_DEPTH:
            raise SigmaRuleValidationError(f"YAML nesting exceeds the {MAX_YAML_DEPTH}-level import limit")
        if isinstance(item, (dict, list)):
            identity = id(item)
            if identity in active:
                raise SigmaRuleValidationError("recursive YAML aliases are not supported")
            active.add(identity)
            if isinstance(item, dict):
                if len(item) > 256:
                    raise SigmaRuleValidationError("YAML mapping contains too many entries")
                for key, child in item.items():
                    if not isinstance(key, str):
                        raise SigmaRuleValidationError("all YAML mapping keys must be strings")
                    visit(child, depth + 1)
            else:
                if len(item) > 256:
                    raise SigmaRuleValidationError("YAML list contains too many entries")
                for child in item:
                    visit(child, depth + 1)
            active.remove(identity)
        elif item is None or isinstance(item, (str, int, float, bool)):
            if isinstance(item, str) and len(item) > 2_000:
                raise SigmaRuleValidationError("YAML scalar exceeds the 2,000-character limit")
        else:
            # SafeLoader may create date/datetime objects; they are metadata-only,
            # never valid detection field values.
            if item.__class__.__module__ == "datetime":
                return
            raise SigmaRuleValidationError(
                f"unsupported YAML scalar type: {type(item).__name__}"
            )

    visit(value, 0)


def _scalar(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        if isinstance(value, str) and len(value) > 512:
            raise SigmaRuleValidationError("Sigma detection values cannot exceed 512 characters")
        return value
    if value.__class__.__module__ == "datetime":
        return value.isoformat()
    raise SigmaRuleValidationError("Sigma detection values must be scalar strings, numbers, booleans or null")


def _parse_field_matcher(field_expression: str, expected: Any) -> FieldMatcher:
    pieces = field_expression.split("|")
    field = pieces[0].strip()
    modifiers = tuple(piece.strip().lower() for piece in pieces[1:])
    if not _FIELD_NAME.fullmatch(field):
        raise SigmaRuleValidationError(f"unsupported Sigma field expression: {field_expression}")
    if len(modifiers) > 4 or len(set(modifiers)) != len(modifiers):
        raise SigmaRuleValidationError(f"invalid or repeated Sigma modifiers: {field_expression}")
    unknown = set(modifiers) - SUPPORTED_MODIFIERS
    if unknown:
        raise SigmaRuleValidationError(
            "unsupported Sigma modifier(s): " + ", ".join(sorted(unknown))
        )
    if "exists" in modifiers:
        if len(modifiers) != 1 or not isinstance(expected, bool):
            raise SigmaRuleValidationError("exists modifier requires a single boolean value")
        values = (expected,)
    else:
        if isinstance(expected, list):
            if not expected or len(expected) > MAX_VALUES_PER_FIELD:
                raise SigmaRuleValidationError(
                    f"Sigma field lists must contain between 1 and {MAX_VALUES_PER_FIELD} values"
                )
            values = tuple(_scalar(item) for item in expected)
        else:
            values = (_scalar(expected),)
        if "all" in modifiers and len(values) < 2:
            raise SigmaRuleValidationError("all modifier requires at least two candidate values")
        if "cidr" in modifiers:
            for value in values:
                try:
                    ipaddress.ip_network(str(value), strict=False)
                except ValueError as exc:
                    raise SigmaRuleValidationError(f"invalid CIDR network in Sigma rule: {value}") from exc
    return FieldMatcher(field=field, modifiers=modifiers, values=values)


def _condition_ast(condition: Any, selections: dict[str, Any]) -> Any:
    names = set(selections)
    if isinstance(condition, list):
        if not condition or len(condition) > 10 or any(not isinstance(item, str) for item in condition):
            raise SigmaRuleValidationError("Sigma condition lists must contain 1 to 10 strings")
        expression = " or ".join(f"({item})" for item in condition)
    elif isinstance(condition, str):
        expression = condition
    else:
        raise SigmaRuleValidationError("Sigma detection.condition must be a string or a list of strings")
    return _ConditionParser(expression, names).parse()


@lru_cache(maxsize=100)
def compile_sigma_rule(rule_text: str) -> CompiledSigmaRule:
    """Validate and compile one bounded Sigma YAML rule."""
    if not isinstance(rule_text, str):
        raise SigmaRuleValidationError("Sigma rule must be UTF-8 YAML text")
    encoded = rule_text.encode("utf-8")
    if not encoded or len(encoded) > MAX_RULE_BYTES:
        raise SigmaRuleValidationError(f"Sigma rule must be between 1 byte and {MAX_RULE_BYTES} bytes")

    try:
        raw = yaml.load(rule_text, Loader=_BoundedSafeLoader)
    except SigmaRuleValidationError:
        raise
    except (yaml.YAMLError, UnicodeError, RecursionError) as exc:
        raise SigmaRuleValidationError("Sigma rule is malformed YAML or contains unsupported YAML constructs") from exc
    _validate_yaml_tree(raw)
    if not isinstance(raw, dict):
        raise SigmaRuleValidationError("Sigma rule document must be a YAML mapping")

    title = raw.get("title")
    if not isinstance(title, str) or not title.strip() or len(title) > 256:
        raise SigmaRuleValidationError("Sigma rule title must contain 1 to 256 characters")
    title = title.strip()
    status = str(raw.get("status", "test")).strip().lower()
    if status not in SUPPORTED_STATUS:
        raise SigmaRuleValidationError("Sigma status must be stable, test, experimental, deprecated or unsupported")
    level = str(raw.get("level", "medium")).strip().lower()
    if level not in SUPPORTED_LEVELS:
        raise SigmaRuleValidationError("Sigma level must be informational, low, medium, high or critical")
    tags_value = raw.get("tags", []) or []
    if not isinstance(tags_value, list) or len(tags_value) > 100:
        raise SigmaRuleValidationError("Sigma tags must be a list of at most 100 strings")
    if any(not isinstance(tag, str) or len(tag) > 128 for tag in tags_value):
        raise SigmaRuleValidationError("each Sigma tag must be a string of at most 128 characters")

    declared_id = raw.get("id")
    digest = hashlib.sha256(encoded).hexdigest()
    if declared_id:
        if not isinstance(declared_id, str):
            raise SigmaRuleValidationError("Sigma id must be a UUID string")
        try:
            rule_id = str(uuid.UUID(declared_id))
        except ValueError as exc:
            raise SigmaRuleValidationError("Sigma id must be a valid UUID string") from exc
    else:
        rule_id = "local-" + digest[:32]

    logsource_raw = raw.get("logsource", {}) or {}
    if not isinstance(logsource_raw, dict):
        raise SigmaRuleValidationError("Sigma logsource must be a mapping")
    logsource = {}
    for key in ("product", "service", "category"):
        value = logsource_raw.get(key)
        if value is not None:
            if not isinstance(value, str) or len(value) > 64:
                raise SigmaRuleValidationError(f"Sigma logsource {key} must be a short string")
            logsource[key] = value.strip().lower()
    product = logsource.get("product")
    if product and product != "windows":
        raise SigmaRuleValidationError(
            "this evaluator currently supports Sigma product: windows; other products are rejected, not silently ignored"
        )
    service = logsource.get("service")
    if service and service not in SUPPORTED_WINDOWS_SERVICES:
        raise SigmaRuleValidationError(
            "supported Windows Sigma services are security, application and system"
        )
    category = logsource.get("category")
    if category and category not in SUPPORTED_CATEGORIES:
        raise SigmaRuleValidationError(
            "unsupported Sigma category; supported categories are process_creation, network_connection and authentication"
        )

    detection = raw.get("detection")
    if not isinstance(detection, dict) or "condition" not in detection:
        raise SigmaRuleValidationError("Sigma rule requires detection selections and a condition")
    selections: dict[str, tuple[tuple[FieldMatcher, ...], ...]] = {}
    for name, definition in detection.items():
        if name == "condition":
            continue
        if not _SELECTION_NAME.fullmatch(name):
            raise SigmaRuleValidationError(f"invalid Sigma selection name: {name}")
        alternatives = definition if isinstance(definition, list) else [definition]
        if not alternatives or len(alternatives) > 10:
            raise SigmaRuleValidationError(f"selection '{name}' must contain 1 to 10 alternative mappings")
        compiled_alternatives: list[tuple[FieldMatcher, ...]] = []
        for alternative in alternatives:
            if not isinstance(alternative, dict) or not alternative:
                raise SigmaRuleValidationError(f"selection '{name}' must contain non-empty field mappings")
            if len(alternative) > MAX_FIELDS_PER_SELECTION:
                raise SigmaRuleValidationError(
                    f"selection '{name}' exceeds the {MAX_FIELDS_PER_SELECTION}-field limit"
                )
            compiled_alternatives.append(tuple(
                _parse_field_matcher(field, value)
                for field, value in alternative.items()
            ))
        selections[name] = tuple(compiled_alternatives)
        if len(selections) > MAX_SELECTIONS:
            raise SigmaRuleValidationError(f"Sigma rule exceeds the {MAX_SELECTIONS}-selection limit")
    if not selections:
        raise SigmaRuleValidationError("Sigma rule must contain at least one detection selection")

    condition = _condition_ast(detection["condition"], selections)
    return CompiledSigmaRule(
        rule_id=rule_id,
        title=title,
        level=level,
        status=status,
        tags=tuple(tags_value),
        logsource=logsource,
        sha256=digest,
        yaml_text=rule_text,
        selections=selections,
        condition_ast=condition,
    )


_FIELD_ALIASES = {
    "eventid": "action",
    "computer": "host_name",
    "username": "user_name",
    "targetusername": "user_name",
    "subjectusername": "user_name",
    "image": "executable",
    "processname": "process_name",
    "processid": "process_id",
    "commandline": "command_line",
    "sourceip": "src_ip",
    "ipaddress": "src_ip",
    "destinationip": "dst_ip",
    "sourceport": "src_port",
    "destinationport": "dst_port",
}


def _field_map(event: Any) -> dict[str, Any]:
    payload = event.model_dump(mode="json") if hasattr(event, "model_dump") else event
    if not isinstance(payload, Mapping):
        return {}
    fields: dict[str, Any] = {}

    def visit(mapping: Mapping[str, Any], prefix: str = "") -> None:
        for key, value in mapping.items():
            if not isinstance(key, str):
                continue
            normalized = key.casefold()
            path = f"{prefix}.{normalized}" if prefix else normalized
            fields[normalized] = value
            fields[path] = value
            if isinstance(value, Mapping):
                visit(value, path)

    visit(payload)
    for alias, canonical in _FIELD_ALIASES.items():
        if canonical in fields:
            fields[alias] = fields[canonical]
    if "eventid" not in fields and "action" in fields:
        fields["eventid"] = fields["action"]
    return fields


def _logsource_matches(rule: CompiledSigmaRule, fields: dict[str, Any]) -> bool:
    logsource = rule.logsource
    if not logsource:
        return True
    source_format = str(fields.get("source_format") or "").casefold()
    attributes = fields.get("attributes") if isinstance(fields.get("attributes"), Mapping) else {}
    provider = str(attributes.get("provider_name", "")).casefold()
    channel = str(attributes.get("log_channel", "")).casefold()
    windows_evidence = (
        source_format == "xml"
        or bool(attributes.get("windows_event_id"))
        or bool(channel)
        or provider.startswith("microsoft-windows")
    )
    if logsource.get("product") == "windows" and not windows_evidence:
        return False
    if logsource.get("service"):
        expected_service = logsource["service"]
        if channel and channel != expected_service:
            return False
        if not channel:
            if not (
                expected_service == "security"
                and provider == "microsoft-windows-security-auditing"
            ):
                return False
    expected_category = logsource.get("category")
    if expected_category:
        actual = str(fields.get("category") or "").casefold()
        equivalents = {
            "process_creation": {"process_creation", "process"},
            "network_connection": {"network_connection", "network"},
            "authentication": {"authentication", "account_logon"},
            "account_logon": {"authentication", "account_logon"},
        }
        allowed = equivalents.get(expected_category, {expected_category})
        if actual not in allowed:
            return False
    return True


def _string_compare(actual: Any, expected: Any, modifiers: tuple[str, ...]) -> bool:
    if actual is None:
        return expected is None
    if expected is None:
        return actual is None
    if isinstance(actual, bool) or isinstance(expected, bool):
        return actual == expected
    if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
        return actual == expected
    left = str(actual)
    right = str(expected)
    if "cased" not in modifiers:
        left, right = left.casefold(), right.casefold()
    if "contains" in modifiers:
        return right in left
    if "startswith" in modifiers:
        return left.startswith(right)
    if "endswith" in modifiers:
        return left.endswith(right)
    if "*" in right or "?" in right:
        return fnmatch.fnmatchcase(left, right)
    return left == right


def _field_matches(matcher: FieldMatcher, fields: dict[str, Any]) -> bool:
    actual = fields.get(matcher.field.casefold())
    if "exists" in matcher.modifiers:
        return (actual is not None and actual != "") is matcher.values[0]
    if "cidr" in matcher.modifiers:
        try:
            address = ipaddress.ip_address(str(actual))
        except ValueError:
            return False
        matches = []
        for value in matcher.values:
            try:
                matches.append(address in ipaddress.ip_network(str(value), strict=False))
            except ValueError:
                matches.append(False)
        return all(matches) if "all" in matcher.modifiers else any(matches)
    outcomes = [
        _string_compare(actual, expected, matcher.modifiers)
        for expected in matcher.values
    ]
    return all(outcomes) if "all" in matcher.modifiers else any(outcomes)


def _selection_matches(
    alternatives: tuple[tuple[FieldMatcher, ...], ...],
    fields: dict[str, Any],
) -> bool:
    return any(
        all(_field_matches(matcher, fields) for matcher in alternative)
        for alternative in alternatives
    )


def _evaluate_condition(ast: Any, selection_results: dict[str, bool]) -> bool:
    operator = ast[0]
    if operator == "selection":
        return selection_results.get(ast[1], False)
    if operator == "not":
        return not _evaluate_condition(ast[1], selection_results)
    if operator == "and":
        return _evaluate_condition(ast[1], selection_results) and _evaluate_condition(ast[2], selection_results)
    if operator == "or":
        return _evaluate_condition(ast[1], selection_results) or _evaluate_condition(ast[2], selection_results)
    if operator == "of":
        count, pattern = ast[1], ast[2]
        names = [name for name in selection_results if fnmatch.fnmatchcase(name, pattern)]
        if not names:
            return False
        matched = sum(1 for name in names if selection_results[name])
        return matched == len(names) if count is None else matched >= count
    return False


ATTACK_TACTIC_TAGS = frozenset({
    "attack.reconnaissance",
    "attack.resource-development",
    "attack.initial-access",
    "attack.execution",
    "attack.persistence",
    "attack.privilege-escalation",
    "attack.defense-evasion",
    "attack.credential-access",
    "attack.discovery",
    "attack.lateral-movement",
    "attack.collection",
    "attack.command-and-control",
    "attack.exfiltration",
    "attack.impact",
})


def _attack_tag_context(tags: tuple[str, ...]) -> dict[str, Any]:
    """Expose rule-authored ATT&CK tags as references, never as inferred behavior."""
    tactics: set[str] = set()
    techniques: dict[str, dict[str, str]] = {}
    for raw_tag in tags:
        tag = str(raw_tag).strip().casefold()
        technique_match = re.fullmatch(r"attack\.(t\d{4}(?:\.\d{3})?)", tag)
        if technique_match:
            technique_id = technique_match.group(1).upper()
            base_id, _, sub_id = technique_id.partition(".")
            url = (
                f"https://attack.mitre.org/techniques/{base_id}/{sub_id}/"
                if sub_id else f"https://attack.mitre.org/techniques/{base_id}/"
            )
            techniques[technique_id] = {
                "tag": tag,
                "technique_id": technique_id,
                "url": url,
                "source": "sigma_rule_tag",
            }
            continue
        if tag in ATTACK_TACTIC_TAGS:
            tactics.add(tag)

    return {
        "attack_tactics": sorted(tactics),
        "attack_techniques": [
            techniques[key] for key in sorted(techniques)
        ],
        "attack_mapping_source": "sigma_rule_tags",
        "attack_mapping_note": (
            "ATT&CK references are supplied by the Sigma rule author. They are not "
            "inferred from this event and do not confirm adversary behavior."
        ),
    }


def evaluate_sigma_rule(rule: CompiledSigmaRule, event: Any) -> dict[str, Any] | None:
    """Return a bounded evidence-backed match summary, or None."""
    fields = _field_map(event)
    if not _logsource_matches(rule, fields):
        return None
    results = {
        name: _selection_matches(alternatives, fields)
        for name, alternatives in rule.selections.items()
    }
    if not _evaluate_condition(rule.condition_ast, results):
        return None
    matched = [name for name, is_match in results.items() if is_match]
    payload = event.model_dump(mode="json") if hasattr(event, "model_dump") else dict(event)
    attack_context = _attack_tag_context(rule.tags)
    return {
        "rule_id": rule.rule_id,
        "title": rule.title,
        "level": rule.level,
        "status": rule.status,
        "tags": list(rule.tags),
        **attack_context,
        "matched_selections": matched,
        "event_id": payload.get("event_id"),
        "source_name": payload.get("source_name"),
        "source_format": payload.get("source_format"),
        "timestamp": payload.get("timestamp"),
        "category": payload.get("category"),
        "action": payload.get("action"),
        "severity": payload.get("severity"),
        "host_name": payload.get("host_name"),
        "user_name": payload.get("user_name"),
        "evidence_refs": payload.get("evidence_refs", []),
    }
