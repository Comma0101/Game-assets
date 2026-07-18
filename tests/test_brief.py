from pipeline.artbible import ArtBible, Palette
from pipeline.brief import SpeciesBrief, build_brief


def _bible():
    return ArtBible(
        style="cute low-poly",
        proportions="two heads tall",
        shading="flat toon",
        pose="neutral A-pose facing forward",
        background="plain neutral",
        palette=Palette(colors=["#112233", "#445566"]),
    )


def test_build_brief_is_deterministic():
    b1 = build_brief(_bible(), "slime")
    b2 = build_brief(_bible(), "slime")
    assert b1 == b2
    assert isinstance(b1, SpeciesBrief)


def test_build_brief_contains_key_fields():
    brief = build_brief(_bible(), "bat", extra="with big ears")
    p = brief.prompt
    assert brief.name == "bat"
    assert "cute low-poly" in p
    assert "flat toon" in p
    assert "plain neutral" in p
    assert "front, side, back" in p
    assert "#112233" in p
    assert "bat" in p
    assert "with big ears" in p
