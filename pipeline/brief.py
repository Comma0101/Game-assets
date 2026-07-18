from pydantic import BaseModel

from pipeline.artbible import ArtBible


class SpeciesBrief(BaseModel):
    name: str
    prompt: str


def build_brief(bible: ArtBible, species: str, extra: str = "") -> SpeciesBrief:
    views = ", ".join(bible.views)
    colors = ", ".join(bible.palette.colors)
    prompt = (
        f"A {bible.style} game character: a {species}. "
        f"Proportions: {bible.proportions}. Shading: {bible.shading}. "
        f"Pose: {bible.pose}. Background: {bible.background}. "
        f"Full turnaround sheet showing {views} views of the same character, "
        f"consistent across all views. "
        f"Restrict colors to this palette: {colors}."
    )
    if extra:
        prompt += f" Extra direction: {extra}."
    return SpeciesBrief(name=species, prompt=prompt)
