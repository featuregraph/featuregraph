import pandas as pd
import pytest

from featuregraph_core.behaviors.accumulation import AccumulationConfig


def test_tep_pressure():
    cfg = AccumulationConfig("pressure", 2690, min_shape_len=3)
    runs = {"a": [2690,2695,2690,2696,2699,2689], "b": [2698,2690,2690,2691,2691,2691],
            "c": [2690]*6}
    df = pd.DataFrame([(r,i,p) for r,v in runs.items() for i,p in enumerate(v,1)],
                      columns=["run","sample","pressure"])
    samples, objects = cfg.build(df.iloc[::-1], "run", "sample")
    assert len(objects) == 3
    a = objects.loc[("a",1)]
    assert (a.start_sample, a.end_sample, a.duration, a.bridged_samples) == (2,5,3,1)
    assert a.total_auc == 20 and a.peak_exceedance == 9 and not a.is_noise
    assert a.centroid_time == pytest.approx(39/20) and a.half_accumulation_time == 2
    assert objects.loc[("b",1)].left_censored and objects.loc[("b",2)].right_censored
    assert objects.loc["b"].is_noise.all() and objects.loc["b"].centroid_time.isna().all()
    assert samples[cfg.bridge_col].sum() == 1
    assert cfg.build(df[df.run == "c"], "run", "sample")[1].empty
    for bad in (df.drop(2), pd.concat([df, df.iloc[:1]]), df.assign(pressure=float("nan"))):
        with pytest.raises(ValueError):
            cfg.build(bad, "run", "sample")
