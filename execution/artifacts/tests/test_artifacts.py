"""A name, a version and a ref are types of their own, each checked by its rule and written as
text. Versions are ordered as numbers. `read` lists every problem in a file."""

import re
from pathlib import Path
from typing import Literal

import pytest
from artifacts import REF_SCHEMA, CaseRef, Digest, Invalid, Name, PromptRef, Ref, Shape, SystemRef, Version, read


class Example(Shape):
    kind: Literal["example"]
    prompt: Ref
    version: str


class Named(Shape):
    id: Name
    version: Version


class Keyed(Shape):
    by: dict[Name, int]


GOOD = ["streams@1.1", "qwen3.8-27b-runpod@2", "ap-minimal-fy25@1", "phased@0.11.0", "a@0"]
BAD = [
    "Streams@1.1",  # a capital letter
    "streams@v1",  # not a number
    "streams@1.01",  # a leading zero
    "streams@1.",  # an empty number
    "streams@1@2",  # two @
    "../streams@1",  # leads out of the registry
    "streams@../1",
    "-streams@1",  # starts with neither a letter nor a digit
    "@1",
    "streams@",
]


@pytest.mark.parametrize("text", GOOD)
def test_a_ref_by_the_rules_reads(text: str):
    assert str(Ref.parse(text)) == text
    assert re.fullmatch(REF_SCHEMA["pattern"], text)  # the JSON Schema says the same


@pytest.mark.parametrize("text", BAD)
def test_a_ref_against_the_rules_does_not(text: str):
    with pytest.raises(ValueError, match="is not name@version"):
        Ref.parse(text)
    assert not re.fullmatch(REF_SCHEMA["pattern"], text)  # the JSON Schema says the same


def test_a_ref_is_a_name_and_a_version_each_checked_when_made():
    ref = Ref.parse("understanding@1.1")
    assert ref == Ref(Name("understanding"), Version("1.1")) == Ref.of("understanding", "1.1")
    assert (str(ref), str(ref.name), str(ref.version)) == ("understanding@1.1", "understanding", "1.1")
    with pytest.raises(ValueError, match="'Understanding' is not a name"):
        Name("Understanding")
    with pytest.raises(ValueError, match="'v1' is not a version"):
        Version("v1")
    with pytest.raises(ValueError) as e:
        Ref.of("streams", "v1")
    assert str(e.value) == (
        "'streams@v1' is not name@version: 'v1' is not a version"
        " (whole numbers separated by dots, such as 1, 1.2 or 0.11.0)"
    )
    with pytest.raises(ValueError, match="'understanding' is not name@version"):
        Ref.parse("understanding")


def test_versions_are_ordered_as_numbers_and_equal_as_text():
    assert Version("0.13.0") > Version("0.9.1")  # numbers, not text
    assert Version("1.10") > Version("1.9")
    assert Version("1.2") >= Version("1.2.0") and Version("1.2") <= Version("1.2.0")
    assert Version("1.2") != Version("1.2.0")  # two files
    assert not Version("1.2") < Version("1.2.0")


def test_a_ref_is_at_least_an_older_version_of_the_same_name():
    phased = Ref.parse("phased@0.13.0")
    assert phased.at_least(Ref.parse("phased@0.13.0"))
    assert phased.at_least(Ref.parse("phased@0.9.1"))
    assert not phased.at_least(Ref.parse("phased@0.13.1"))
    assert not Ref.parse("other@9").at_least(Ref.parse("phased@0.1"))


def test_a_files_own_name_and_version_are_read_into_their_types():
    named = read(Named, {"id": "streams", "version": "1.1"}, "n")
    assert (named.id, named.version) == (Name("streams"), Version("1.1"))
    assert named.model_dump() == {"id": "streams", "version": "1.1"}  # written as text
    with pytest.raises(Invalid) as e:
        read(Named, {"id": "Streams", "version": "1.01"}, "n")
    assert str(e.value).splitlines() == [
        "n is not valid:",
        "  id: 'Streams' is not a name (lowercase letters, digits, '.' and '-', starting with a letter or digit)",
        "  version: '1.01' is not a version (whole numbers separated by dots, such as 1, 1.2 or 0.11.0)",
    ]


def test_a_key_against_its_rule_is_reported_at_the_key():
    assert read(Keyed, {"by": {"streams": 1}}, "k").by == {Name("streams"): 1}
    with pytest.raises(Invalid) as e:
        read(Keyed, {"by": {"Streams": 1}}, "k")
    assert str(e.value).splitlines()[1].startswith("  by.Streams: 'Streams' is not a name")


def test_read_gives_the_kind_or_lists_every_problem():
    example = read(Example, {"kind": "example", "prompt": "streams@1.1", "version": "1"}, "e")
    assert example.prompt == Ref.parse("streams@1.1")
    assert Example(kind="example", prompt=example.prompt, version="1") == example  # or as itself

    with pytest.raises(Invalid) as e:
        read(Example, {"kind": "example", "prompt": "streams", "version": 1, "extra": 0}, "e@1")

    assert str(e.value).splitlines() == [
        "e@1 is not valid:",
        "  prompt: 'streams' is not name@version",
        "  version: Input should be a valid string",
        "  extra: Extra inputs are not permitted",
    ]


class Running(Shape):
    system: SystemRef
    cases: list[CaseRef]


def test_a_ref_type_says_its_kind_and_where_its_file_is():
    """A ref of one kind is read from the text a file writes, never equals a ref of another kind
    with the same text, and is refused where another kind is wanted."""
    running = read(Running, {"system": "je-understanding@3.3", "cases": ["ap-minimal-fy25@2"]}, "here")
    assert running.system == SystemRef.parse("je-understanding@3.3")
    assert running.system != PromptRef.parse("je-understanding@3.3") != Ref.parse("je-understanding@3.3")
    assert running.model_dump(mode="json") == {"system": "je-understanding@3.3", "cases": ["ap-minimal-fy25@2"]}
    assert running.system.within(Path("artifacts/registry/systems")) == Path(
        "artifacts/registry/systems/je-understanding/3.3.yaml"
    )
    assert running.cases[0].within(Path("data/cases")) == Path("data/cases/ap-minimal-fy25/2")  # a folder
    with pytest.raises(Invalid, match="system"):
        read(Running, {"system": PromptRef.parse("je-understanding@3.3"), "cases": []}, "here")
    assert Running.model_json_schema()["properties"]["system"]["description"].startswith("A system")


def test_a_digest_changes_with_one_byte_and_not_with_where_the_files_are(tmp_path: Path):
    for folder in (tmp_path / "a", tmp_path / "b"):
        (folder / "src").mkdir(parents=True)
        (folder / "src/one.py").write_text("x = 1\n")
        (folder / "pyproject.toml").write_text("[project]\n")
    a, b = tmp_path / "a", tmp_path / "b"

    def files(f: Path) -> list[Path]:
        return [f / "pyproject.toml", f / "src/one.py"]

    assert Digest.of_files(a, files(a)) == Digest.of_files(b, reversed(files(b)))
    assert re.fullmatch(Digest.PATTERN, str(Digest.of_file(a / "src/one.py")))
    (b / "src/one.py").write_text("x = 2\n")
    assert Digest.of_files(a, files(a)) != Digest.of_files(b, files(b))
    (b / "src/one.py").write_text("x = 1\n")
    (b / "src/one.py").rename(b / "src/two.py")
    assert Digest.of_files(a, files(a)) != Digest.of_files(b, [b / "pyproject.toml", b / "src/two.py"])
