"""Decision rules of existing systems used in research/prior_techniques/compare.py."""
import sys

from trinetra_link.config import REPO_ROOT

sys.path.insert(0, str(REPO_ROOT / "research" / "prior_techniques"))
import compare as C  # noqa: E402


def test_dempster_rule_agrees_and_conflicts():
    c, u, cu = C.ds_combine([(0.9, 0.0, 0.1), (0.8, 0.0, 0.2)])
    assert round(c, 3) == 0.98 and u == 0.0
    c, u, cu = C.ds_combine([(0.9, 0.0, 0.1), (0.0, 0.9, 0.1)])
    assert abs(c - u) < 1e-9 and c < 0.5  # equal, opposite readings leave the checkpoint undecided


def test_first_change_and_return_hub_rules():
    raw = {k: {"weight": ("INTACT", 1.0), "seal": ("INTACT", 1.0), "photo": ("INTACT", 1.0)} for k in range(2, 6)}
    raw[3]["seal"] = ("ANOM", 1.0)
    raw[5]["weight"] = ("ANOM", 1.0)
    assert C.single_reading_rule(raw, "seal") == "ATTR_STAGE_LAST_MILE"
    assert C.return_hub_check(raw) == "ATTR_STAGE_CONSUMER_CUSTODY"
