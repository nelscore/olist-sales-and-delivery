"""Monthly, as-of evaluation on previously examined historical data."""

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import brier_score_loss, roc_auc_score, average_precision_score


def evaluate(data):
    day = pd.to_datetime(data.day)
    due = day + pd.to_timedelta(data.allowance, unit="D")
    late = data.late.to_numpy()
    assert (due >= day).all()
    frames = []
    # At midnight the day after the promise expires we can tell whether
    # a parcel missed the deadline. No future duration or actual arrival as feature.
    for cutoff in pd.date_range("2018-01-01", "2018-08-01", freq="MS"):
        idx = (day >= cutoff) & (day < cutoff + pd.offsets.MonthBegin(1))
        hist = (due < cutoff) & (day < cutoff)
        recent = hist & (due >= cutoff - pd.Timedelta(days=28))
        assert due[hist].max() < day[idx].min()
        assert not (hist & idx).any()
        prev = late[recent].mean()
        # Regularize relative geographic and shipping risk. Missing distance
        # is flagged and imputed with the past median only.
        km = data.km.fillna(data.km[hist].median())
        weekend = data.weekday.ge(6)
        x = pd.DataFrame(
            dict(
                allowance=np.log1p(data.allowance),
                km=np.log1p(km),
                unknown=data.km.isna(),
                freight=np.log1p(data.freight),
                gmv=np.log1p(data.gmv),
                items=np.log1p(data.units),
                multi=data.sellers.gt(1),
                weekend=weekend,
            )
        )
        x = pd.concat(
            [x, pd.get_dummies(data.state).loc[:, sorted(data.state[hist].unique())]],
            axis=1,
        )
        scale = StandardScaler().fit(x[hist])
        model = LogisticRegression(C=0.01, max_iter=500)
        model.fit(scale.transform(x[hist]), late[hist])
        z = model.decision_function(scale.transform(x[idx]))
        raw = 1 / (1 + np.exp(-z))
        # Correct intercept for the most recent four weeks of matured promises.
        # Estimate shift against scores in that same past window.
        base = model.predict_proba(scale.transform(x[recent]))[:, 1].mean()
        offset = np.log(prev / (1 - prev)) - np.log(base / (1 - base))
        prob = 1 / (1 + np.exp(-z - offset))
        # Mean-preserving recalibration against the last 14 purchase days.
        # This reference set requires only carts, never their future outcomes.
        from scipy.optimize import brentq
        from scipy.special import expit

        ref = (day < cutoff) & (day >= cutoff - pd.Timedelta(days=14))
        zref = model.decision_function(scale.transform(x[ref]))

        def centered(temp):
            intercept = brentq(lambda b: expit(temp * zref + b).mean() - prev, -60, 60)
            return expit(temp * z + intercept)

        frames.append(
            pd.DataFrame(
                dict(
                    day=day[idx],
                    late=late[idx],
                    month=cutoff.strftime("%Y-%m"),
                    last_due=due[hist].max().strftime("%Y-%m-%d"),
                    ntrain=hist.sum(),
                    expanding=late[hist].mean(),
                    recent=prev,
                    logit=raw,
                    adjusted=prob,
                    centered=centered(1.0),
                    damped=centered(0.5),
                    due=due[idx],
                )
            )
        )

    def metrics(frame):
        y = frame.late.to_numpy()
        return {
            k: dict(
                brier=brier_score_loss(y, frame[k]),
                auc=roc_auc_score(y, frame[k]),
                ap=average_precision_score(y, frame[k]),
                mean=frame[k].mean(),
            )
            for k in ["expanding", "recent", "logit", "adjusted", "centered", "damped"]
        }

    both = pd.concat(frames)
    dev = both[(both.month < "2018-05") & (both.due < "2018-06-01")]
    test = both[both.month >= "2018-06"]
    assert len(test) == 18603 and test.index.is_unique
    validation = metrics(dev)
    selected = min(
        ["logit", "adjusted", "centered", "damped"],
        key=lambda name: validation[name]["brier"],
    )

    def summary(frame):
        y = frame.late.to_numpy()
        p = frame[selected].to_numpy()
        g = np.array_split(np.argsort(-p, kind="stable"), 10)
        return dict(
            n=len(y),
            late=int(y.sum()),
            scores=metrics(frame),
            capture=y[g[0]].sum() / y.sum(),
            bands=[
                dict(
                    n=len(b), late=int(y[b].sum()), actual=y[b].mean(), pred=p[b].mean()
                )
                for b in g
            ],
        )

    # Block resampling by purchase week, paired differences vs dynamic baselines.
    intervals = {}
    for key in ["recent", "expanding"]:
        change = (test[key] - test.late) ** 2 - (test[selected] - test.late) ** 2
        a = change.groupby(test.day.dt.to_period("W")).agg(["sum", "size"]).to_numpy()
        ix = np.random.default_rng(61).integers(0, len(a), (3000, len(a)))
        b = a[ix].sum(axis=1)
        intervals[key] = list(np.quantile(b[:, 0] / b[:, 1], [0.025, 0.975]))
    return dict(
        selected=selected,
        validation=validation,
        dev_n=len(dev),
        test=summary(test),
        intervals=intervals,
        folds=[
            dict(
                month=x.month.iloc[0],
                last_due=x.last_due.iloc[0],
                train=int(x.ntrain.iloc[0]),
                n=len(x),
                late=int(x.late.sum()),
                scores=metrics(x),
            )
            for x in frames
        ],
    )


def at_handoff(data):
    """Re-score only after handoff, while intervention remains possible."""
    from sklearn.ensemble import HistGradientBoostingClassifier

    day = pd.to_datetime(data.handoff).dt.normalize()
    due = pd.to_datetime(data.promise)
    purchased = pd.to_datetime(data.purchased)
    assert (data.handoff < data.arrived).all()
    assert (purchased <= data.handoff).all()
    assert (day <= due).all()
    y = data.late
    # Only information available when the parcel first reached the carrier.
    features = pd.DataFrame(
        dict(
            days_left=(due - day).dt.days,
            elapsed=(data.handoff - purchased).dt.total_seconds() / 86400,
            weekday=day.dt.dayofweek,
            km=data.km,
            amount=data.gmv,
            shipping=data.freight,
            items=data.units,
            sellers=data.sellers,
        )
    )
    folds = []
    for start in pd.date_range("2018-01-01", "2018-08-01", freq="MS"):
        history = due < start
        idx = (day >= start) & (day < start + pd.offsets.MonthBegin(1))
        assert day[history].max() < start and not (idx & history).any()
        recent = history & (due >= start - pd.Timedelta(days=28))
        train = features[history]
        future = features[idx]
        cats = pd.get_dummies(data[["state", "origin"]], dtype=float)
        keep = cats.columns[cats[history].sum() > 0]
        train = train.join(cats.loc[history, keep])
        future = future.join(cats.loc[idx, keep])
        model = HistGradientBoostingClassifier(
            max_iter=75,
            max_leaf_nodes=10,
            min_samples_leaf=150,
            l2_regularization=10,
            early_stopping=False,
            random_state=17,
        )
        model.fit(train, y[history])
        p = model.predict_proba(future)[:, 1]
        # Independent operational rule using days remaining, fitted only on prior promises.
        edges = [-1, 2, 5, 10, 15, 20, 30, np.inf]
        band = pd.cut(features.days_left, edges, labels=False)
        rates = y[history].groupby(band[history]).agg(["sum", "size"])
        smoothed = (rates["sum"] + 50 * y[history].mean()) / (rates["size"] + 50)
        # Prevalence correction with no current-month outcomes.
        from scipy.special import expit, logit

        shift = logit(y[recent].mean()) - logit(y[history].mean())
        rule = band[idx].map(smoothed).fillna(y[history].mean())
        folds.append(
            pd.DataFrame(
                dict(
                    month=start.strftime("%Y-%m"),
                    day=day[idx],
                    due=due[idx],
                    last_due=due[history].max().strftime("%Y-%m-%d"),
                    ntrain=history.sum(),
                    late=y[idx],
                    constant=y[history].mean(),
                    recent=y[recent].mean(),
                    remaining=rule,
                    rule_shift=expit(logit(rule) + shift),
                    shifted=expit(logit(p) + shift),
                    boost=p,
                )
            )
        )

    def metrics(t):
        return {
            k: dict(
                brier=brier_score_loss(t.late, t[k]),
                auc=roc_auc_score(t.late, t[k]),
                ap=average_precision_score(t.late, t[k]),
                mean=t[k].mean(),
            )
            for k in [
                "constant",
                "recent",
                "remaining",
                "rule_shift",
                "boost",
                "shifted",
            ]
        }

    both = pd.concat(folds)
    test = both[both.month >= "2018-06"]
    assert test.index.is_unique
    bands = np.array_split(np.argsort(-test.shifted.to_numpy(), kind="stable"), 10)
    pairs = {}
    for k in ["constant", "recent", "remaining", "rule_shift", "boost"]:
        delta = (test.late - test[k]) ** 2 - (test.late - test.shifted) ** 2
        w = delta.groupby(test.day.dt.to_period("W")).agg(["sum", "size"]).to_numpy()
        sample = np.random.default_rng(2026).integers(0, len(w), size=(3000, len(w)))
        sums = w[sample].sum(axis=1)
        pairs[k] = list(np.quantile(sums[:, 0] / sums[:, 1], [0.025, 0.975]))
    return dict(
        n=len(test),
        late=int(test.late.sum()),
        scores=metrics(test),
        ci=pairs,
        capture=test.iloc[bands[0]].late.sum() / test.late.sum(),
        bands=[
            dict(
                n=len(t),
                pred=t.shifted.mean(),
                actual=t.late.mean(),
                late=int(t.late.sum()),
            )
            for t in (test.iloc[b] for b in bands)
        ],
        folds=[
            dict(
                month=t.month.iloc[0],
                n=len(t),
                late=int(t.late.sum()),
                last_due=t.last_due.iloc[0],
                train=int(t.ntrain.iloc[0]),
                scores=metrics(t),
            )
            for t in folds
        ],
    )
