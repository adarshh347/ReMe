"""Verify the offline citation evaluation against both persistent stores."""

import pytest

from benchmark.citations.__main__ import BACKENDS, CASES, evaluate


@pytest.mark.parametrize("backend", BACKENDS)
@pytest.mark.parametrize("case", CASES)
async def test_citation_lifecycle(tmp_path, backend, case):
    row = await evaluate(tmp_path, backend, case)
    assert row["passed"], row
    assert row["pending"] == ("accepted" if case == "unchanged" else "expired")
    assert row["live_citation"] == {"unchanged": "original", "replace": "modified", "delete": "unavailable"}[case]


async def test_unknown_case_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="Unknown backend or case"):
        await evaluate(tmp_path, "local", "unknown")
