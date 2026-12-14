from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator


Category = Literal["objective", "audience", "scope", "timeline", "budget", "acceptance"]
Answer = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=700)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    @model_validator(mode="after")
    def valid_unicode(self):
        # Reject lone surrogates before passing to SQLite, JSON or document writers.
        self.model_dump_json()
        return self


class AnalysisRequest(StrictModel):
    request: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=8000)]
    mode: Literal["local", "gemini"] = "local"
    answers: dict[Category, Answer] = Field(default_factory=dict)
    receipt: str | None = Field(default=None, max_length=32000)


class Finding(StrictModel):
    category: Category
    quote: str = Field(min_length=1, max_length=8000)
    unclear: bool


class Extraction(StrictModel):
    findings: list[Finding] = Field(max_length=60)


class Snapshot(StrictModel):
    consent: Literal[True]
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=90)]
    input: AnalysisRequest
    draft: str = Field(max_length=64000)
    approved: dict[Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{16}$")],
                   Literal["High", "Medium", "Low"]] = Field(default_factory=dict, max_length=126)
    completed: list[str] = Field(default_factory=list, max_length=120)


class Export(StrictModel):
    text: str = Field(min_length=1, max_length=128000)
    edited: bool
    mode: Literal["local", "gemini"]
