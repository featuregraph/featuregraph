"""Threshold accumulations on regular sample grids.

Adapted from featuregraph/state-detection 668b6f47993a9d17148b99ab178a1d58a2ba89c9
under Apache-2.0 (LICENSE-Accumulation.txt). Changes include self-contained
primitives, regular-grid validation, and a construction entry point.
"""
from dataclasses import dataclass, replace
import pandas as pd
import numpy as np

@dataclass
class AccumulationConfig:
    signal: str
    threshold: float
    max_gap: int = 1
    min_len: int = 3
    min_peak: float = 5.0
    min_shape_len: int = 10

    @property
    def over_threshold_col(self):
        return f'{self.signal}_over_threshold'

    @property
    def prev_threshold_col(self):
        return f'{self.signal}_prev_threshold'

    @property
    def contribution_col(self):
        return f'{self.signal}_contribution'

    @property
    def enter_excursion_col(self):
        return f'enter_{self.signal}_excursion'

    @property
    def excursion_event_id_col(self):
        return f'{self.signal}_excursion_event_id'

    @property
    def weighted_accumulation_col(self):
        return f'{self.signal}_weighted_accumulation'

    @property
    def running_contribution_col(self):
        return f'{self.signal}_running_contribution'

    @property
    def total_auc_col(self):
        return f'{self.signal}_total_auc'

    @property
    def time_in_excursion_col(self):
        return f'{self.signal}_time_in_excursion'

    @property
    def bridge_col(self):
        return f'{self.signal}_excursion_bridge'


    @property
    def noise_col(self):
        return f'{self.signal}_excursion_is_noise'

    @property
    def normalized_running_col(self):
        return f'{self.signal}_normalized_running_auc'

    @property
    def half_accumulation_time_col(self):
        return f'{self.signal}_half_accumulation_time'


    def build(self, observations, group, sample):
        """Return ordered sample evidence and indexed candidate objects.

        Sample numbers must increase by one per run after sorting. Start/end
        indices address the returned evidence. Duration counts positive
        samples. total_auc is summed excess in sample units. Multiply by
        the sampling interval for rectangular integration.
        """
        if len({group, sample, self.signal}) != 3:
            raise ValueError("Use distinct group, sample and signal columns")
        if not np.isfinite(self.threshold) or not np.isfinite(self.min_peak) or self.min_peak < 0:
            raise ValueError("Invalid threshold or minimum peak")
        for n, minimum in ((self.max_gap, 0), (self.min_len, 1), (self.min_shape_len, 1)):
            if type(n) is not int or n < minimum:
                raise ValueError("Invalid sample count")
        df = observations[[group, sample, self.signal]].sort_values([group, sample]).reset_index(drop=True)
        if df.empty or df.isna().any().any() or df[sample].dtype.kind not in "iu":
            raise ValueError("Expected nonempty, complete observations with integer sample numbers")
        if df[self.signal].dtype.kind not in "iuf" or not np.isfinite(df[self.signal]).all():
            raise ValueError("Expected finite signal values")
        if not df.groupby(group)[sample].diff().dropna().eq(1).all():
            raise ValueError("Missing or duplicate samples within a group")
        df[self.signal] = df[self.signal].astype(float)
        df = self.merge_excursions(self.add_primitives(df, group), group)
        by = [group, self.excursion_event_id_col]
        df = self.add_features(df, by)
        summary = self.null_short_shape(self.add_censoring(df, self.summarize(df, by), group))
        for edge in ("start", "end"):
            summary[edge + "_sample"] = summary[edge + "_index"].map(df[sample])
        summary["bridged_samples"] = summary.end_sample - summary.start_sample + 1 - summary.duration
        return self.flag_noise(df, summary, by)

    def add_primitives(self, df, group):
        over = df[self.signal].gt(self.threshold)
        key = df[group] if group is not None else pd.Series(0, index=df.index)
        prev = over.groupby(key).shift(fill_value=False)
        df[self.over_threshold_col] = over
        df[self.prev_threshold_col] = prev
        df[self.enter_excursion_col] = over & ~prev
        df[self.excursion_event_id_col] = (over & ~prev).groupby(key).cumsum().where(over)
        df[self.contribution_col] = (df[self.signal] - self.threshold).clip(lower=0)

        return df

    def merge_excursions(self, df, group):
        key = (df[group] if group else pd.Series(0, index=df.index)).to_numpy()
        t = pd.DataFrame({'key': key, 'over': df[self.over_threshold_col].astype(bool).to_numpy()})
        g = t.groupby('key')['over']

        # constant-state stretches within each run, and their lengths
        t['stretch'] = (t['over'] != g.shift(fill_value=False)).groupby(t['key']).cumsum()
        t['len'] = t.groupby(['key', 'stretch'])['over'].transform('size')

        # has an over-threshold sample occurred before / after this row, within the run
        t['before'] = t['over'].astype(int).groupby(t['key']).cummax().astype(bool)
        rev = t.iloc[::-1]
        t['after'] = rev['over'].astype(int).groupby(rev['key']).cummax().iloc[::-1].astype(bool)

        # short below-threshold stretches between two excursions become part of the event
        t['bridge'] = ~t['over'] & (t['len'] <= self.max_gap) & t['before'] & t['after']
        t['merged'] = t['over'] | t['bridge']

        prev = t['merged'].astype(int).groupby(t['key']).shift(fill_value=0).astype(bool)
        start = t['merged'] & ~prev
        ids = start.astype(int).groupby(t['key']).cumsum().where(t['merged'])

        df[self.bridge_col] = t['bridge'].to_numpy()
        df[self.excursion_event_id_col] = ids.to_numpy()
        return df

    def add_features(self, df, object_group):
        df[self.time_in_excursion_col] = df.groupby(object_group).cumcount()
        df[self.weighted_accumulation_col] = df[self.time_in_excursion_col] * df[self.contribution_col]
        df[self.running_contribution_col] = df.groupby(object_group)[self.contribution_col].cumsum()
        df[self.total_auc_col] = df.groupby(object_group)[self.contribution_col].transform('sum')
        df[self.normalized_running_col] = df[self.running_contribution_col] / df[self.total_auc_col]
        df[self.half_accumulation_time_col] = np.where(df[self.normalized_running_col] >= (0.5 - 1e-9), df[self.time_in_excursion_col], np.nan)
        return df

    def summarize(self, df, object_group=None):
        summarydf = df.assign(_idx=df.index).groupby(object_group).agg(
            start_index=('_idx', 'first'),
            end_index=('_idx', 'last'),
            duration=(self.over_threshold_col, 'sum'),
            total_auc=(self.contribution_col, 'sum'),
            peak_exceedance=(self.contribution_col, 'max'),
            first_moment=(self.weighted_accumulation_col, 'sum'),
            half_accumulation_time=(self.half_accumulation_time_col, 'min')
        )
        summarydf['accumulation_rate'] = summarydf['total_auc'] / summarydf['duration']
        summarydf['centroid_time'] = (summarydf['first_moment'] / summarydf['total_auc']).where(summarydf['total_auc'] != 0)
        return summarydf

    def flag_noise(self, df, summarydf, object_group):
        keep = (summarydf['duration'] >= self.min_len) & (summarydf['peak_exceedance'] >= self.min_peak)
        summarydf['is_noise'] = ~keep

        keys = pd.MultiIndex.from_frame(df[object_group])
        df[self.noise_col] = (
            summarydf['is_noise'].reindex(keys, fill_value=False).astype(bool).to_numpy()
        )
        return df, summarydf

    def null_short_shape(self, summarydf):
        summarydf['shape_valid'] = (
            (summarydf['duration'] >= self.min_shape_len)
            & ~summarydf['left_censored']
            & ~summarydf['right_censored']
        )
        shape_cols = ['half_accumulation_time', 'centroid_time']
        summarydf[shape_cols] = summarydf[shape_cols].where(summarydf['shape_valid'])
        return summarydf

    def add_censoring(self, df, summarydf, run_group):
        idx = pd.Series(df.index.to_numpy())
        runs_df = df[run_group].to_numpy()
        first = idx.groupby(runs_df).min()
        last = idx.groupby(runs_df).max()

        runs = summarydf.index.get_level_values(run_group)
        summarydf['left_censored'] = summarydf['start_index'].to_numpy() == first.reindex(runs).to_numpy()
        summarydf['right_censored'] = summarydf['end_index'].to_numpy() == last.reindex(runs).to_numpy()
        return summarydf

    def gap_lengths(self, df, group):
        key = (df[group] if group else pd.Series(0, index=df.index)).to_numpy()
        t = pd.DataFrame({'key': key, 'over': df[self.over_threshold_col].astype(bool).to_numpy()})
        t['stretch'] = (t['over'] != t.groupby('key')['over'].shift(fill_value=False)).groupby(t['key']).cumsum()

        t['before'] = t['over'].astype(int).groupby(t['key']).cummax().astype(bool)
        rev = t.iloc[::-1]
        t['after'] = rev['over'].astype(int).groupby(rev['key']).cummax().iloc[::-1].astype(bool)

        between = t[~t['over'] & t['before'] & t['after']]
        return between.groupby(['key', 'stretch']).size().rename('gap_len')

    def real_neighbor_gaps(self, df, group, min_real_len=10, min_real_peak=5.0):
        cols = [group, self.over_threshold_col, self.contribution_col]
        d0 = replace(self, max_gap=0).merge_excursions(df[cols].copy(), group)

        t = pd.DataFrame({
            'run': d0[group].to_numpy(),
            'raw': d0[self.excursion_event_id_col].to_numpy(),
            'over': d0[self.over_threshold_col].astype(int).to_numpy(),
            'c': d0[self.contribution_col].to_numpy(),
            'pos': np.arange(len(d0)),
        }).dropna(subset=['raw'])

        ev = t.groupby(['run', 'raw']).agg(
            start=('pos', 'min'), end=('pos', 'max'),
            dur=('over', 'sum'), peak=('c', 'max'),
        ).reset_index()
        ev['real'] = (ev['dur'] >= min_real_len) & (ev['peak'] >= min_real_peak)

        ev['gap_after'] = ev.groupby('run')['start'].shift(-1) - ev['end'] - 1
        ev['next_real'] = ev.groupby('run')['real'].shift(-1)

        both = ev[ev['real'] & (ev['next_real'] == True)]
        return both[['run', 'raw', 'dur', 'peak', 'gap_after']]
