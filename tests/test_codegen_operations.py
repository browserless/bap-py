from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest
from graphql import build_schema, parse, specified_rules, validate
from graphql.language import ObjectTypeDefinitionNode

from browserless_bap.graphql.builder import build_operation, selection_for
from browserless_bap.graphql.mutations import (
    ARG_TYPES,
    OPTIONAL_FIELDS,
    RESPONSE_FIELDS,
)
from browserless_bap.graphql.subscriptions import SUBSCRIPTIONS

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.codegen import schema as schema_module  # noqa: E402
from scripts.codegen.emit_events import emit_subscriptions  # noqa: E402
from scripts.codegen.emit_operations import emit as emit_operations  # noqa: E402
from scripts.codegen.generate import generate  # noqa: E402
from scripts.codegen.schema import Schema, named_type  # noqa: E402

SOURCE = (ROOT / "src/browserless_bap/mutations.graphql").read_text(encoding="utf-8")
GRAPHQL_SCHEMA = build_schema(SOURCE)
CODEGEN_SCHEMA = Schema.load(ROOT / "src/browserless_bap/mutations.graphql")


def _assert_valid(query: str) -> None:
    errors = validate(GRAPHQL_SCHEMA, parse(query))
    assert not errors, f"{query}\n" + "\n".join(error.message for error in errors)


def _assert_valid_fragment(query: str) -> None:
    rules = [
        rule for rule in specified_rules if rule.__name__ != "NoUnusedFragmentsRule"
    ]
    errors = validate(GRAPHQL_SCHEMA, parse(query), rules=rules)
    assert not errors, f"{query}\n" + "\n".join(error.message for error in errors)


def test_every_mutation_argument_table_declares_every_argument() -> None:
    for mutation, arg_types in ARG_TYPES.items():
        field = CODEGEN_SCHEMA.mutation_fields[mutation]
        response_name = CODEGEN_SCHEMA.response_name(named_type(field.type))
        fields = RESPONSE_FIELDS.get(response_name, "__typename")
        query, _ = build_operation(
            mutation,
            dict.fromkeys(arg_types),
            fields,
            arg_types,
        )
        _assert_valid(query)


def test_every_default_and_opt_in_response_selection_is_valid() -> None:
    owner_by_response = {
        CODEGEN_SCHEMA.response_name(name): name
        for name in CODEGEN_SCHEMA.response_objects
    }
    for response_name, fields in RESPONSE_FIELDS.items():
        owner = owner_by_response[response_name]
        _assert_valid_fragment(f"fragment CodegenSelection on {owner} {{ {fields} }}")
    for response_name, groups in OPTIONAL_FIELDS.items():
        owner = owner_by_response[response_name]
        fields = selection_for(response_name, groups)
        _assert_valid_fragment(f"fragment CodegenSelection on {owner} {{ {fields} }}")


def test_every_subscription_document_is_valid() -> None:
    for event, spec in SUBSCRIPTIONS.items():
        query, _ = build_operation(
            event,
            dict.fromkeys(spec["arg_types"]),
            spec["fields"],
            spec["arg_types"],
            "subscription",
        )
        _assert_valid(query)


def test_parameterized_response_fields_are_omitted() -> None:
    assert RESPONSE_FIELDS["MapSelectorResponse"] == "innerHTML innerText id class"


def test_codegen_bounds_total_selection_work(monkeypatch: pytest.MonkeyPatch) -> None:
    node = parse("type Sample { label: String }").definitions[0]
    assert isinstance(node, ObjectTypeDefinitionNode)
    schema = Schema("", {}, {}, {"Sample": node}, set(), node, None, {})
    monkeypatch.setattr(schema_module, "MAX_SELECTION_WORK", 14)

    assert schema.response_selection("Sample") == "label"
    assert schema.response_selection("Sample") == "label"
    with pytest.raises(ValueError, match="response selection budget"):
        schema.response_selection("Sample")


def test_codegen_shares_selection_budget_across_emitters(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "src/browserless_bap/mutations.graphql"
    path.parent.mkdir(parents=True)
    path.write_text(SOURCE, encoding="utf-8")
    for name in ("README.md", "llms.txt"):
        shutil.copyfile(ROOT / name, tmp_path / name)

    # The vendored schema fits this budget for either emitter alone, not both.
    monkeypatch.setattr(schema_module, "MAX_SELECTION_WORK", 1450)
    assert "RESPONSE_FIELDS" in emit_operations(Schema.load(path))
    assert "SUBSCRIPTIONS" in emit_subscriptions(Schema.load(path))

    with pytest.raises(ValueError, match="response selection budget"):
        generate(tmp_path)
    assert not (path.parent / "graphql").exists()


def test_codegen_bounds_selection_depth(monkeypatch: pytest.MonkeyPatch) -> None:
    objects = {
        node.name.value: node
        for node in parse(
            "type Sample { details: Details } type Details { label: String }"
        ).definitions
        if isinstance(node, ObjectTypeDefinitionNode)
    }
    schema = Schema("", {}, {}, objects, set(), objects["Sample"], None, {})
    monkeypatch.setattr(schema_module, "MAX_SELECTION_DEPTH", 1)

    assert schema.response_selection("Details") == "label"
    with pytest.raises(ValueError, match="response selection nesting limit"):
        schema.response_selection("Sample")


@pytest.mark.parametrize("wait_until", ["load", "domContentLoaded", "networkIdle"])
def test_click_navigation_query_and_enum_validation(wait_until: str) -> None:
    from graphql import Undefined, graphql_sync

    assert GRAPHQL_SCHEMA.mutation_type is not None
    wait_arg = GRAPHQL_SCHEMA.mutation_type.fields["click"].args["waitUntil"]
    assert wait_arg.default_value is Undefined

    query, variables = build_operation(
        "click",
        {"selector": "#go", "waitUntil": wait_until},
        selection_for("ClickResponse", ("navigation",)),
        ARG_TYPES["click"],
    )
    _assert_valid(query)
    result = graphql_sync(GRAPHQL_SCHEMA, query, variable_values=variables)
    assert result.errors is None
    invalid = graphql_sync(
        GRAPHQL_SCHEMA, query, variable_values={**variables, "waitUntil": "invalid"}
    )
    assert invalid.errors is not None
    assert "WaitUntilGoto" in invalid.errors[0].message


def test_plain_click_remains_valid_without_navigation_schema() -> None:
    from graphql import GraphQLObjectType

    legacy = build_schema(SOURCE)
    click_response = legacy.get_type("ClickResponse")
    assert isinstance(click_response, GraphQLObjectType)
    del click_response.fields["navigation"]
    assert legacy.mutation_type is not None
    del legacy.mutation_type.fields["click"].args["waitUntil"]
    query, variables = build_operation(
        "click", {"selector": "#go"}, selection_for("ClickResponse"), ARG_TYPES["click"]
    )
    assert not validate(legacy, parse(query))
    assert variables == {"selector": "#go"}


@pytest.mark.parametrize(
    "args",
    [
        {
            "instructions": "**Sign in**",
            "instructionsTitle": "Login",
            "steps": ["Enter code"],
            "currentStep": 1,
            "instructionsFormat": "markdown",
            "doneLabel": "Continue",
            "failLabel": "Help",
            "requesterName": "Support",
        },
        {
            "instructions": {
                "layout": "panel",
                "format": "markdown",
                "title": "Login",
                "summary": "**Sign in**",
                "steps": ["Enter code"],
                "currentStep": 1,
            },
            "doneLabel": "Continue",
            "failLabel": "Help",
            "requesterName": "Support",
        },
        {"instructions": {"steps": ["Enter code"]}},
    ],
)
def test_live_url_serializes_strings_and_cards_with_the_server_scalar(
    args: dict[str, object],
) -> None:
    query, variables = build_operation(
        "liveURL", args, RESPONSE_FIELDS["LiveURLResponse"], ARG_TYPES["liveURL"]
    )
    assert "$instructions: StringOrInstructions" in query
    _assert_valid(query)
    assert json.loads(json.dumps(variables)) == args
