"""Read every system, read the inputs of ap-fictitious-vendor-fy25@10 against je-understanding@3.3,
and execute a system of two phases, made from it, on them with scripted answers.

The test does the caller's part: it reads the manifest, the prompts and the case,
and it plays the model.
"""

import json
from pathlib import Path

import pytest
import yaml
from artifacts import Invalid, PackageRef, PromptRef, SchemaRef, SystemRef, read
from phased import Answered, Expected, InputName, Inputs, PhaseId, Received, System, execute

REPO = Path(__file__).resolve().parents[3]
CASE = REPO / "data/cases/ap-fictitious-vendor-fy25/10"
UNDERSTANDING = REPO / "artifacts/registry/systems/je-understanding/3.3.yaml"


def system(name: str, version: str) -> System:
    path = REPO / "artifacts/registry/systems" / name / f"{version}.yaml"
    return read(System, yaml.safe_load(path.read_text(encoding="utf-8")), str(path))


def two_phases() -> dict:
    """je-understanding@3.3 with a second phase, which receives the first one's answer and a part
    of the context: no system in the registry has two phases yet."""
    data = yaml.safe_load(UNDERSTANDING.read_text(encoding="utf-8"))
    data["phases"].append(
        {"id": "review", "prompt": "understanding@3.2", "receives": ["context.objective", "understanding"]}
    )
    return data


def read_prompt(ref: PromptRef) -> str:
    return (REPO / "artifacts/registry/prompts" / str(ref.name) / f"{ref.version}.md").read_text(encoding="utf-8")


def read_schema(ref: SchemaRef) -> dict:
    return yaml.safe_load(
        (REPO / "artifacts/registry/schemas" / str(ref.name) / f"{ref.version}.yaml").read_text(encoding="utf-8")
    )


def test_every_system_in_the_registry_reads():
    for path in sorted((REPO / "artifacts/registry/systems").glob("*/*.yaml")):
        read(System, yaml.safe_load(path.read_text(encoding="utf-8")), str(path))
    latest = system("je-understanding", "3.3")
    assert latest.ref == SystemRef.parse("je-understanding@3.3")
    assert latest.engine == PackageRef.parse("phased@0.13.0")
    assert latest.phases[0].prompt == PromptRef.parse("understanding@3.2")


def test_inputs_can_be_named_without_schemas():
    data = yaml.safe_load(UNDERSTANDING.read_text(encoding="utf-8"))
    data["inputs"] = ["population", "context"]
    assert read(System, data, "s").inputs == {InputName("population"): None, InputName("context"): None}


def test_a_received_name_is_an_earlier_phase_or_an_input_or_a_part_of_one():
    assert Received("streams").phase == PhaseId("streams")
    assert Received("streams").input == InputName("streams")  # which it is, the system says
    objective = Received("context.objective")
    assert (objective.phase, objective.input, objective.parts) == (None, InputName("context"), ("objective",))
    with pytest.raises(ValueError, match="is not a name a phase receives"):
        Received("context..objective")


def test_a_mistake_in_a_system_fails_when_it_is_read():
    data = two_phases()
    data["version"] = 3.3
    data["engine"] = "phased:0.3.0"
    data["phases"][0]["max_output_token"] = 6000
    data["phases"][1]["id"] = "Review.2"
    data["inputs"]["Population"] = data["inputs"].pop("population")
    data["phases"][1]["receives"].append("understanding:all")

    with pytest.raises(Invalid) as e:
        read(System, data, "je-understanding@3.3")

    assert str(e.value).splitlines() == [
        "je-understanding@3.3 is not valid:",
        "  version: Input should be a valid string",
        "  engine: 'phased:0.3.0' is not name@version",
        (
            "  inputs.Population: 'Population' is not an input name (lowercase letters, digits and '-', starting"
            " with a letter)"
        ),
        "  phases.0.max_output_token: Extra inputs are not permitted",
        "  phases.1.id: 'Review.2' is not a phase id (lowercase letters, digits and '-', starting with a letter)",
        (
            "  phases.1.receives.2: 'understanding:all' is not a name a phase receives (an input or a phase by name,"
            " then any parts of an input after '.', such as context.objective)"
        ),
    ]
    data = two_phases()
    data["phases"][1]["receives"].append("understandin")
    with pytest.raises(Invalid, match="phase review receives 'understandin': not an input"):
        read(System, data, "je-understanding@3.3")


def test_a_cases_inputs_are_checked_against_the_schemas_the_system_names_as_they_are_read():
    expected = Expected(system("je-understanding", "3.3"), read_schema)
    data = json.loads((CASE / "bundle.json").read_text(encoding="utf-8"))
    assert set(read(Inputs, data, "ap-fictitious-vendor-fy25@10", context=expected).root) == {
        InputName("population"),
        InputName("context"),
    }

    del data["population"]["scope"]["currency"]
    data["context"]["owner"] = "someone"
    data["extra"] = {}
    with pytest.raises(Invalid) as e:
        read(Inputs, data, "ap-fictitious-vendor-fy25@10", context=expected)

    assert str(e.value).splitlines() == [
        "ap-fictitious-vendor-fy25@10 is not valid:",
        "  extra: not expected",
        "  population: scope: 'currency' is a required property (je-population@5)",
        "  context: (top): Additional properties are not allowed ('owner' was unexpected) (audit-context@3)",
    ]
    with pytest.raises(Invalid, match="read with context=Expected"):
        read(Inputs, data, "ap-fictitious-vendor-fy25@10")
    with pytest.raises(Invalid, match="  Extra: 'Extra' is not an input name"):
        read(Inputs, {**data, "Extra": {}}, "ap-fictitious-vendor-fy25@10", context=expected)


def test_runs_the_phases_in_order():
    manifest = read(System, two_phases(), "two phases")
    data = json.loads((CASE / "bundle.json").read_text(encoding="utf-8"))
    inputs = read(Inputs, data, "ap-fictitious-vendor-fy25@10", context=Expected(manifest, read_schema))
    sent: dict[str, str] = {}
    reports: list[Answered] = []

    def scripted_model(phase: PhaseId, prompt: str, message: str) -> str:
        sent[str(phase)] = message
        return f"findings of {phase}"

    answers = execute(manifest, inputs, read_prompt, scripted_model, reports.append)

    assert list(answers) == [PhaseId("understanding"), PhaseId("review")]
    # Each phase is reported as it is answered: what was sent, what came back.
    assert reports == [Answered(p, sent[str(p)], answers[p]) for p in answers]
    assert "<population.views>" in sent["understanding"] and "<understanding>" not in sent["understanding"]
    assert "<understanding>\nfindings of understanding" in sent["review"]
    assert "<population.views>" not in sent["review"] and "<context.objective>" in sent["review"]
