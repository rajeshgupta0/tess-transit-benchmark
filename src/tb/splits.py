import numpy as np, pandas as pd

def make_split(tic_ids, sizes: dict, seed: int) -> pd.DataFrame:
    """Star-disjoint split by TIC ID. sizes e.g. {'train':4000,'val':1500,'test':2500}."""
    ids = np.array(sorted(set(tic_ids)))
    assert len(ids) == len(tic_ids), "duplicate TIC IDs in input; deduplicate first"
    assert sum(sizes.values()) <= len(ids), "not enough stars for requested sizes"
    rng = np.random.default_rng(seed)
    rng.shuffle(ids)
    out, start = [], 0
    for name, n in sizes.items():
        out += [(int(t), name) for t in ids[start:start + n]]
        start += n
    df = pd.DataFrame(out, columns=["tic_id", "split"])
    assert_disjoint(df)
    return df

def assert_disjoint(df: pd.DataFrame):
    assert df["tic_id"].is_unique, "a TIC ID appears in more than one split"
