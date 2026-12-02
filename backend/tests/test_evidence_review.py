import json
import pytest
from app.core import evidence_review as er
from app.integrations.github_source import fetch_source

@pytest.mark.asyncio
@pytest.mark.parametrize("quote,valid", [("Python is used", True), ("Java is used", False)])
async def test_evidence_quote(monkeypatch, quote, valid):
    class Provider:
        async def generate(self, prompt, messages):
            return json.dumps({"findings":[{"claim":"Language finding","evidence_id":1,"quote":quote}],"limitations":"One source"})
    monkeypatch.setattr(er, "select_provider", lambda *args: Provider())
    evidence = [er.Evidence(label="README", content="Python is used")]
    if valid:
        result = await er.review_evidence("Language?", evidence)
        assert result["verification"] == "quote_match_only"
    else:
        with pytest.raises(ValueError):
            await er.review_evidence("Language?", evidence)

@pytest.mark.asyncio
async def test_source_requires_commit():
    with pytest.raises(ValueError):
        await fetch_source("axel4u", "J.A.R.V.I.S", "README.md", "main")

@pytest.mark.asyncio
async def test_source_rejects_traversal():
    with pytest.raises(ValueError):
        await fetch_source("axel4u", "J.A.R.V.I.S", "../README.md", "a"*40)
