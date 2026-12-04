"""Weighted least squares with several absorbed fixed effects, plus clustered SEs. No heavy dependencies."""
import numpy as np, pandas as pd
from scipy import stats

def demean(X, groups, w, tol=1e-9, maxit=5000):
    X = X.copy(); sw = [np.bincount(g, w) for g in groups]
    for _ in range(maxit):
        delta = 0.0
        for g, s in zip(groups, sw):
            for j in range(X.shape[1]):
                m = np.bincount(g, w*X[:, j], minlength=len(s))/s
                X[:, j] -= m[g]; delta = max(delta, np.abs(m).max())
        if delta < tol: return X
    raise RuntimeError("fixed-effect demeaning did not converge")

class Fit: pass

def fit(d, y, xs, fes, weight=None):
    """Drops rows with missing values; drops regressors that the fixed effects (or other regressors) explain."""
    d = d.dropna(subset=[y]+xs); groups = [pd.factorize(d[f])[0] for f in fes]
    w = np.ones(len(d)) if weight is None else d[weight].to_numpy(float)
    Z = d[[y]+xs].to_numpy(float); sd0 = Z.std(axis=0); sd0[sd0 == 0] = 1
    Z = demean(Z/sd0, groups, w); yy, X = Z[:, 0], Z[:, 1:]; rw = np.sqrt(w)
    keep = []
    for j in range(X.shape[1]):                      # sequential rank check: the first regressor has priority
        v = X[:, j]*rw
        if keep:
            A = X[:, keep]*rw[:, None]; v = v - A@np.linalg.lstsq(A, v, rcond=None)[0]
        if np.sqrt((v**2).mean()) > 1e-5: keep.append(j)
    X = X[:, keep]; XtX = np.linalg.inv((X*w[:, None]).T@X); b = XtX@((X*w[:, None]).T@yy); e = yy-X@b
    r = Fit(); r.d = d; r.names = [xs[j] for j in keep]; r.dropped = [x for x in xs if x not in r.names]
    sc = sd0[0]/sd0[1:][keep]; r.b = pd.Series(b*sc, r.names); r.resid = e*sd0[0]; r.n = len(d)
    r._X, r._w, r._e, r._XtX, r._sc = X, w, e, XtX, sc
    r.k = len(keep)+sum(g.max()+1 for g in groups if not _nested(g, groups[0]))
    return r

def _nested(g, base):  # the first FE (station) is nested in every cluster level used; do not count it
    return g is base

def vcov(r, cluster):
    g, u = pd.factorize(r.d[cluster]); G = len(u)
    s = (r._X*(r._w*r._e)[:, None]); S = np.zeros((G, s.shape[1])); np.add.at(S, g, s)
    V = r._XtX@(S.T@S)@r._XtX*(G/(G-1))*((r.n-1)/(r.n-r.k))
    return pd.DataFrame(V*np.outer(r._sc, r._sc), r.names, r.names), G

def test(r, x, cluster):
    V, G = vcov(r, cluster); b = r.b[x]; se = np.sqrt(V.loc[x, x]); t = b/se; c = stats.t.ppf(.975, G-1)
    return dict(coef=b, se=se, t=t, p_one=stats.t.cdf(t, G-1), p_two=2*stats.t.sf(abs(t), G-1),
                lo=b-c*se, hi=b+c*se, G=G)
