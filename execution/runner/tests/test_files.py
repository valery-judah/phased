"""An environment against the real registry and cases. Records go to a temporary folder."""

from __future__ import annotations

import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
import yaml
from artifacts import (
    CaseRef,
    Invalid,
    ModelRef,
    Name,
    PackageRef,
    PromptRef,
    RunManifestRef,
    SystemRef,
    TestSetRef,
    read,
)
from phased import InputName, PhaseId

from runner.domain import (
    SUT,
    ChatConfig,
    ClaudeCodeConfig,
    Execution,
    RecordName,
    RunId,
    RunManifest,
    RunRecord,
    ScriptedConfig,
    TestSet,
)
from runner.files import (
    ARTIFACTS,
    LOCAL_FILE,
    REPO,
    Environment,
    NoRecord,
    RecordTaken,
    answer_extension,
    indented,
    local,
)
from runner.run import ENGINE, RUNNER

STARTED = datetime(2025, 11, 5, 12, 0, tzinfo=UTC)
ENDED = datetime(2025, 11, 5, 12, 1, tzinfo=UTC)


def env_writing_to(tmp_path: Path) -> Environment:
    data = yaml.safe_load(LOCAL_FILE.read_text(encoding="utf-8"))
    data["runs"] = str(tmp_path / "runs")
    file = tmp_path / "local.yaml"
    file.write_text(yaml.safe_dump(data), encoding="utf-8")
    return Environment(file)


def with_two_phases(env: Environment, tmp_path: Path) -> SystemRef:
    """A registry of systems in tmp_path that holds two@1: je-understanding@3.3 with a second
    phase, which receives the first one's answer. No system in the registry has two phases yet."""
    data = yaml.safe_load((REPO / "artifacts/registry/systems/je-understanding/3.3.yaml").read_text(encoding="utf-8"))
    data["id"], data["version"] = "two", "1"
    data["phases"].append({"id": "review", "prompt": "understanding@3.1", "receives": ["understanding"]})
    env.registries["systems"] = tmp_path / "systems"
    (tmp_path / "systems/two").mkdir(parents=True)
    (tmp_path / "systems/two/1.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")
    return SystemRef.parse("two@1")


def test_reads_the_registry_and_the_cases(tmp_path: Path) -> None:
    env = env_writing_to(tmp_path)
    assert env.system(SystemRef.parse("je-streams@2.0")).engine == PackageRef.parse("phased@0.13.0")
    assert env.testset(TestSetRef.parse("ap-minimal@1.0")).cases == (CaseRef.parse("ap-minimal-fy25@1"),)
    assert env.prompt(PromptRef.parse("streams@2.0")).startswith("# Transaction streams")
    case = env.case(CaseRef.parse("ap-minimal-fy25@1"), env.system(SystemRef.parse("je-streams@2.0")))
    assert set(case.inputs.root) == {InputName("population")}
    assert {str(phase) for phase in env.scripted_answers(ModelRef.parse("scripted@2"), case.ref)} == {"streams"}
    assert {str(phase) for phase in env.scripted_answers(ModelRef.parse("scripted@3"), case.ref)} == {"streams"}
    assert env.model(ModelRef.parse("scripted@3")).api == "scripted"


def test_plans_a_run_reading_only(tmp_path: Path) -> None:
    env = env_writing_to(tmp_path)
    plan = env.plan(local().run_manifest(RunManifestRef.parse("ap-streams-haiku-claude-code@1")))
    assert plan.manifest.ref == RunManifestRef.parse("ap-streams-haiku-claude-code@1")
    assert plan.system.ref == SystemRef.parse("je-streams@2.0")
    assert isinstance(plan.model, ClaudeCodeConfig)
    assert [case.ref for case in plan.cases] == [
        CaseRef.parse("ap-minimal-fy25@1"),
        CaseRef.parse("ap-changed-fy25@1"),
        CaseRef.parse("ap-multi-stream-fy25@1"),
    ]
    assert set(plan.prompts) == {phase.prompt for phase in plan.system.phases}  # read, all of them
    assert plan.read_prompt(PromptRef.parse("streams@2.0")).startswith("# Transaction streams")
    assert not (tmp_path / "runs").exists()


def test_a_prompt_edited_in_place_changes_its_digest_and_a_comment_changes_none(tmp_path: Path) -> None:
    """The prompt is sent as the system prompt, which no trace keeps, so its digest is the only
    place a prompt edited under the same ref shows (E2). A YAML file's `#` comments may be
    edited."""
    env = env_writing_to(tmp_path)
    for registry in ("prompts", "systems"):
        shutil.copytree(env.registries[registry], tmp_path / registry)
        env.registries[registry] = tmp_path / registry
    manifest = local().run_manifest(RunManifestRef.parse("ap-streams-scripted@4"))
    before = env.plan(manifest).digests
    assert set(before.cases) == set(before.answers) == set(manifest_cases(env, manifest))
    assert set(before.code) == {ENGINE, RUNNER, ARTIFACTS}
    with (tmp_path / "systems/je-streams/3.4.yaml").open("a", encoding="utf-8") as system:
        system.write("# A comment, which no model, prompt or record sees.\n")
    with (tmp_path / "prompts/streams/3.3.md").open("a", encoding="utf-8") as prompt:
        prompt.write("Name every stream twice.\n")
    plan = env.plan(manifest)
    after = plan.digests
    assert after.prompts[PromptRef.parse("streams@3.3")] != before.prompts[PromptRef.parse("streams@3.3")]
    assert after.model_copy(update={"prompts": before.prompts}) == before
    assert plan.record(RunId.new(), STARTED).digests == after


def manifest_cases(env: Environment, manifest: RunManifest) -> tuple[CaseRef, ...]:
    return env.testset(manifest.testset).cases


def test_every_missing_prompt_is_listed_before_a_run(tmp_path: Path) -> None:
    env = env_writing_to(tmp_path)
    system = with_two_phases(env, tmp_path)
    env.registries["prompts"] = tmp_path / "prompts"  # none there
    manifest = read(
        RunManifest,
        {
            "kind": "run",
            "id": "check",
            "version": "1",
            "environment": "local",
            "system": str(system),
            "model": "qwen3.8-27b-runpod@2",
            "testset": "ap-understanding@3.2",
        },
        "check@1",
    )
    with pytest.raises(Invalid) as missing:
        env.plan(manifest)
    lines = str(missing.value).splitlines()
    assert lines[0].startswith("prompt understanding@3.2 of phase understanding: no ")
    assert lines[1].startswith("prompt understanding@3.1 of phase review: no ")
    assert len(lines) == 2  # every phase's prompt, in one look


def test_every_case_that_does_not_fit_its_system_is_listed(tmp_path: Path) -> None:
    env = env_writing_to(tmp_path)
    env.cases = tmp_path / "cases"
    bundle = json.loads((REPO / "data/cases/ap-minimal-fy25/1/bundle.json").read_text())
    no_currency = json.loads(json.dumps(bundle))
    del no_currency["population"]["scope"]["currency"]
    for name, data in (
        ("fits", bundle),
        ("no-currency", no_currency),
        ("one-more", {**bundle, "x": 1}),
    ):
        (tmp_path / "cases" / name / "1").mkdir(parents=True)
        (tmp_path / "cases" / name / "1" / "bundle.json").write_text(json.dumps(data))
    testset = read(
        TestSet,
        {
            "kind": "testset",
            "id": "t",
            "version": "1",
            "cases": ["fits@1", "no-currency@1", "one-more@1"],
        },
        "t@1",
    )
    system = env.system(SystemRef.parse("je-streams@2.0"))

    with pytest.raises(Invalid) as e:
        env.cases_of(testset, system)

    problems = str(e.value)
    assert "fits@1" not in problems
    assert "case no-currency@1" in problems and "'currency' is a required property" in problems
    assert "case one-more@1" in problems and "x: not expected" in problems


def test_keeps_the_record_as_the_run_goes_and_never_overwrites(tmp_path: Path) -> None:
    env = env_writing_to(tmp_path)
    run_id = RunId("20251105T120000Z-0000aa")
    record = RunRecord(
        run=run_id,
        manifest=RunManifestRef.parse("try@1"),
        sut=SUT(
            system=SystemRef.parse("sys@1"),
            model=ModelRef.parse("scripted@2"),
            engine=PackageRef.parse("phased@0"),
            environment=Name("local"),
        ),
        testset=TestSetRef.parse("set@1"),
        runner=PackageRef.parse("runner@0"),
        python=PackageRef.parse("python@3"),
        cases=(CaseRef.parse("c1@1"),),
        execution=Execution(status="running", started=STARTED),
    )
    assert env.records.new(run_id).folder == tmp_path / "runs" / "20251105T120000Z-0000aa"
    other = env.records.new(RunId("20251105T120000Z-0000bb"), RecordName("t1"))
    with pytest.raises(ValueError, match="begun as run 20251105T120000Z-0000aa"):
        other.begin(record)  # a record keeps the run it was made for
    record_folder = env.records.new(run_id, RecordName("t1"))
    folder = record_folder.folder
    assert folder == tmp_path / "runs" / "t1"

    def what_ran() -> dict[str, Any]:
        return yaml.safe_load((folder / "run.yaml").read_text(encoding="utf-8"))

    assert not folder.exists()  # nothing until the run begins: a model that never wakes leaves none
    with pytest.raises(NoRecord, match="no record of run 20251105T120000Z-0000aa"):
        env.records.get(run_id)
    record_folder.begin(record)
    assert what_ran() == {
        "run": "20251105T120000Z-0000aa",
        "manifest": "try@1",
        "sut": {"system": "sys@1", "model": "scripted@2", "engine": "phased@0", "environment": "local"},
        "testset": "set@1",
        "cases": ["c1@1"],
        "runner": "runner@0",
        "python": "python@3",
        "execution": {"status": "running", "started": "2025-11-05T12:00:00Z", "phases": []},
    }
    record_folder.answered(CaseRef.parse("c1@1"), PhaseId("streams"), "<note>\nn\n</note>\n", "s", 1.0)
    trace = folder / "c1@1"  # a case's trace, under its ref
    assert (trace / "streams.sent.md").read_text(encoding="utf-8") == "<note>\nn\n</note>\n"
    assert (trace / "streams.md").read_text(encoding="utf-8") == "s"
    record_folder.end("timed-out", ENDED)
    assert what_ran()["execution"] == {
        "status": "timed-out",
        "started": "2025-11-05T12:00:00Z",
        "ended": "2025-11-05T12:01:00Z",
        "phases": [{"case": "c1@1", "phase": "streams", "seconds": 1.0}],
    }
    # Read back by the run's id, though its folder is named t1: the record that was written.
    assert env.records.get(run_id) == record.answered(CaseRef.parse("c1@1"), PhaseId("streams"), 1.0).ended(
        "timed-out", ENDED
    )
    with pytest.raises(RecordTaken, match="pick another --into"):
        env.records.new(RunId.new(), RecordName("t1"))


def test_a_record_is_checked_against_its_capture_contract(tmp_path: Path) -> None:
    env = env_writing_to(tmp_path)
    run_id, case = RunId("20251105T120000Z-0000cc"), CaseRef.parse("ap-fictitious-vendor-fy25@9")
    later = CaseRef.parse("ap-fictitious-vendor-fy25@10")  # another version of the same case
    system = env.system(with_two_phases(env, tmp_path))
    record = RunRecord(
        run=run_id,
        manifest=RunManifestRef.parse("try@1"),
        sut=SUT(
            system=system.ref,
            model=ModelRef.parse("scripted@2"),
            engine=PackageRef.parse("phased@0"),
            environment=Name("local"),
        ),
        testset=TestSetRef.parse("ap-understanding@3.2"),
        runner=PackageRef.parse("runner@0"),
        python=PackageRef.parse("python@3"),
        cases=(case, later),
        execution=Execution(status="completed", started=STARTED),
    )
    record_folder = env.records.new(run_id, answer_ext=answer_extension(system))
    record_folder.begin(record)
    first, second, *rest = system.phases
    record_folder.answered(case, first.id, "sent", "answer", 1.0)
    assert (record_folder.folder / str(case) / f"{first.id}.json").is_file()

    capture = env.capture(run_id)  # every phase but the first lacks both files
    assert not capture.complete
    assert capture.missing[:2] == (
        f"ap-fictitious-vendor-fy25@9, phase {second.id}: no message sent",
        f"ap-fictitious-vendor-fy25@9, phase {second.id}: no answer",
    )
    assert len(capture.missing) == 2 * (1 + len(rest)) + 2 * len(system.phases)
    for phase in (second, *rest):
        record_folder.answered(case, phase.id, "sent", "answer", 1.0)
    # The one version's whole trace does not count for the other: each has a folder of its own.
    still = env.capture(run_id).missing
    assert len(still) == 2 * len(system.phases)
    assert all(missing.startswith("ap-fictitious-vendor-fy25@10, ") for missing in still)
    for phase in system.phases:
        record_folder.answered(later, phase.id, "sent", "answer", 1.0)
    assert env.capture(run_id).complete


def test_answer_extension_follows_system_output_format(tmp_path: Path) -> None:
    env = env_writing_to(tmp_path)
    md_system = env.system(SystemRef.parse("je-streams@1.0"))
    json_system = env.system(SystemRef.parse("je-streams@2.0"))
    assert answer_extension(md_system) == ".md"
    assert answer_extension(json_system) == ".json"

    case = CaseRef.parse("ap-minimal-fy25@1")
    for idx, (system, expected) in enumerate(((md_system, "streams.md"), (json_system, "streams.json"))):
        run_id = RunId(f"20251105T12000{idx}Z-0000dd")
        folder = env.records.new(run_id, answer_ext=answer_extension(system))
        folder.begin(
            RunRecord(
                run=run_id,
                manifest=RunManifestRef.parse("try@1"),
                sut=SUT(
                    system=system.ref,
                    model=ModelRef.parse("scripted@2"),
                    engine=PackageRef.parse("phased@0"),
                    environment=Name("local"),
                ),
                testset=TestSetRef.parse("ap-minimal@1.0"),
                runner=PackageRef.parse("runner@0"),
                python=PackageRef.parse("python@3"),
                cases=(case,),
                execution=Execution(status="completed", started=STARTED),
            )
        )
        folder.answered(case, PhaseId("streams"), "sent", "{}", 1.0)
        assert (folder.folder / str(case) / expected).is_file()
        assert env.capture(run_id).complete


def test_a_json_answer_is_indented_and_any_other_kept_as_it_came() -> None:
    expected = '{\n  "streams": [\n    {\n      "id": "S1",\n      "n": 2\n    }\n  ]\n}\n'
    assert indented('{"streams":[{"id":"S1","n":2}]}') == expected
    assert indented('{"streams": [') == '{"streams": ['


def test_duplicate_scripted_answer_extensions_fail(tmp_path: Path) -> None:
    env = env_writing_to(tmp_path)
    env.registries["models"] = tmp_path / "models"
    case_dir = tmp_path / "models/scripted/9/ap-minimal-fy25@1"
    case_dir.mkdir(parents=True)
    (case_dir / "streams.md").write_text("md", encoding="utf-8")
    (case_dir / "streams.json").write_text("{}", encoding="utf-8")
    with pytest.raises(Invalid, match="duplicate answer for phase streams"):
        env.scripted_answers(ModelRef.parse("scripted@9"), CaseRef.parse("ap-minimal-fy25@1"))


def test_reads_run_manifests_and_model_configs() -> None:
    manifest = local().run_manifest(RunManifestRef.parse("ap-streams-haiku-claude-code@1"))
    assert (manifest.ref, manifest.environment, manifest.system, manifest.testset) == (
        RunManifestRef.parse("ap-streams-haiku-claude-code@1"),
        Name("local"),
        SystemRef.parse("je-streams@2.0"),
        TestSetRef.parse("ap-streams@1.0"),
    )
    assert manifest.model == ModelRef.parse("haiku-5.5-claude-code@1")
    env = Environment.of(Name("local"))
    assert isinstance(env.model(manifest.model), ClaudeCodeConfig)
    runpod = env.model(ModelRef.parse("qwen3.8-27b-runpod@2"))
    assert isinstance(runpod, ChatConfig) and runpod.key_from_env == "RUNPOD_API_KEY"
    assert isinstance(env.model(ModelRef.parse("scripted@2")), ScriptedConfig)


def plan(ref: RunManifestRef) -> None:
    manifest = local().run_manifest(ref)
    Environment.of(manifest.environment).plan(manifest)


def test_a_system_runs_only_on_the_engine_it_names_or_a_newer_one(tmp_path: Path) -> None:
    env = env_writing_to(tmp_path)
    env.registries["systems"] = tmp_path / "systems"
    (tmp_path / "systems/je-understanding").mkdir(parents=True)
    data = yaml.safe_load((REPO / "artifacts/registry/systems/je-understanding/3.3.yaml").read_text())
    ref = SystemRef.parse("je-understanding@3.3")

    def written_for(engine: str) -> None:
        text = yaml.safe_dump({**data, "engine": engine})
        (tmp_path / "systems/je-understanding/3.3.yaml").write_text(text, encoding="utf-8")

    for older_or_same in ("phased@0", "phased@0.1", str(ENGINE)):
        written_for(older_or_same)
        assert env.system(ref).ref == ref
    for newer_or_other in ("phased@99", "other@0.1"):
        written_for(newer_or_other)
        with pytest.raises(Invalid, match=f"needs the engine {newer_or_other} or a newer version"):
            env.system(ref)


def test_every_run_manifest_plans_and_every_model_config_reads() -> None:
    manifests = sorted(local().manifests["run-manifests"].glob("*/*.yaml"))
    assert manifests
    for path in manifests:
        plan(RunManifestRef.of(path.parent.name, path.stem))
    for path in sorted((REPO / "artifacts/registry/models").glob("*/*.yaml")):
        Environment().model(ModelRef.of(path.parent.name, path.stem))


def test_a_mistake_in_a_model_config_fails_when_it_is_read(tmp_path: Path) -> None:
    env = env_writing_to(tmp_path)
    env.registries["models"] = tmp_path / "models"
    (tmp_path / "models/qwen3.8-27b-runpod").mkdir(parents=True)
    copy = tmp_path / "models/qwen3.8-27b-runpod/3.yaml"  # 2.yaml copied, its version not changed
    config = yaml.safe_load((REPO / "artifacts/registry/models/qwen3.8-27b-runpod/2.yaml").read_text())
    config["exta"] = config.pop("extra")
    copy.write_text(yaml.safe_dump(config))

    with pytest.raises(Invalid, match=r"exta: Extra inputs are not permitted"):
        env.model(ModelRef.parse("qwen3.8-27b-runpod@3"))

    config["extra"] = config.pop("exta")
    copy.write_text(yaml.safe_dump(config))
    with pytest.raises(Invalid, match=r"@3 \(.*3.yaml\) says it is qwen3.8-27b-runpod@2"):
        env.model(ModelRef.parse("qwen3.8-27b-runpod@3"))


def test_reads_one_secret_from_the_secrets_file(tmp_path: Path) -> None:
    env = env_writing_to(tmp_path)
    env.secrets = tmp_path / ".env"
    assert env.secret("A_KEY") is None
    env.secrets.write_text("# a comment\nA_KEY=abc=def\nOTHER=x\n", encoding="utf-8")
    assert env.secret("A_KEY") == "abc=def"
    assert env.secret("MISSING") is None
