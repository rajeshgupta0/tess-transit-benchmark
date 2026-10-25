import numpy as np, pandas as pd, pytest, json
from tb.splits import make_split, assert_disjoint
from tb import tracking
from tb.evaluation import clopper_pearson, threshold_at_far, far, period_match

def test_split_disjoint_and_sizes():
    df = make_split(range(1000, 1100), {"train": 60, "val": 20, "test": 20}, seed=1)
    assert df.tic_id.is_unique and df.split.value_counts().to_dict() == {"train": 60, "val": 20, "test": 20}

def test_split_reproducible():
    a = make_split(range(100), {"train": 60, "val": 20, "test": 20}, seed=5)
    b = make_split(range(100), {"train": 60, "val": 20, "test": 20}, seed=5)
    assert a.equals(b)

def test_duplicate_ids_rejected():
    with pytest.raises(AssertionError):
        make_split([1, 2, 2, 3], {"train": 2, "val": 1, "test": 1}, seed=0)

def test_overlap_detected():
    bad = pd.DataFrame({"tic_id": [1, 1], "split": ["train", "test"]})
    with pytest.raises(AssertionError):
        assert_disjoint(bad)

def test_log_is_append_only(tmp_path):
    tracking.append_log({"a": 1}, results_dir=tmp_path); tracking.append_log({"a": 2}, results_dir=tmp_path)
    lines = (tmp_path / "logs" / "experiments.jsonl").read_text().splitlines()
    assert [json.loads(l)["a"] for l in lines] == [1, 2]

def test_run_dirs_unique(tmp_path):
    r1 = tracking.new_run({"x": 1}, results_dir=tmp_path); r2 = tracking.new_run({"x": 1}, results_dir=tmp_path)
    assert r1["meta"]["exp_id"] != r2["meta"]["exp_id"]

def test_test_split_used_once(tmp_path):
    h = tracking.config_hash({"x": 1})
    assert not tracking.test_already_used(h, tmp_path)
    tracking.append_log({"config_hash": h, "split": "test"}, results_dir=tmp_path)
    assert tracking.test_already_used(h, tmp_path)

def test_clopper_pearson_known_values():
    lo, hi = clopper_pearson(25, 2500)         # 1% of 2500
    assert 0.0064 < lo < 0.0066 and 0.0146 < hi < 0.0148

def test_threshold_gives_target_far():
    rng = np.random.default_rng(0); s = rng.normal(size=100000)
    thr = threshold_at_far(s, 0.01); k, n, _ = far(s, thr)
    assert abs(k / n - 0.01) < 0.002

def test_period_match_and_alias():
    assert period_match(5.02, 5.0) and not period_match(5.2, 5.0)
    assert period_match(10.0, 5.0, aliases=(1.0, 2.0)) and not period_match(10.0, 5.0)
