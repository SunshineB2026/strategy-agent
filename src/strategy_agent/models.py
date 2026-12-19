"""The shape of site-map.json."""

from pydantic import BaseModel, Field


class FormField(BaseModel):
    name: str
    type: str
    label: str
    required: bool
    visible: bool = True


class Form(BaseModel):
    action: str
    method: str
    fields: list[FormField]
    submit_text: str


class ApiCall(BaseModel):
    """A background request. Query values are left out because they can hold private data."""

    method: str
    url: str
    query_names: list[str] = Field(default_factory=list)
    status: int | None = None


class FailedRequest(BaseModel):
    url: str
    reason: str


class AccessibilityIssue(BaseModel):
    rule: str
    impact: str
    description: str
    count: int


class PageRecord(BaseModel):
    url: str
    status: int | None
    title: str = ""
    load_ms: int = 0
    headings: list[str] = Field(default_factory=list)
    buttons: list[str] = Field(default_factory=list)
    forms: list[Form] = Field(default_factory=list)
    loose_fields: list[FormField] = Field(default_factory=list)
    internal_links: list[str] = Field(default_factory=list)
    external_links: list[str] = Field(default_factory=list)
    api_calls: list[ApiCall] = Field(default_factory=list)
    console_errors: list[str] = Field(default_factory=list)
    failed_requests: list[FailedRequest] = Field(default_factory=list)
    accessibility_issues: list[AccessibilityIssue] = Field(default_factory=list)
    accessibility_checked: bool = False


class SkippedUrl(BaseModel):
    url: str
    reason: str


class SiteMap(BaseModel):
    start_url: str
    crawled_at: str
    max_pages: int
    hit_page_limit: bool = False
    pages: list[PageRecord] = Field(default_factory=list)
    skipped: list[SkippedUrl] = Field(default_factory=list)
    not_visited: list[str] = Field(default_factory=list)
