"""Synthetic difference-in-differences (Arkhangelsky, Athey, Hirshberg, Imbens & Wager 2021, AER).

A Python port of the core of the authors' R package `synthdid` (github.com/synth-inference/synthdid):
unit weights and time weights from Frank-Wolfe with the package's default regularisation, then a weighted DiD.
Also returns synthetic control (SC) and plain DiD as special cases, like synthdid's sc_estimate / did_estimate.
Validated in 00_validate_sdid.py against the paper's California Proposition 99 estimates.

Y: (N, T) array, control units first, treated units last (N0 controls); first T0 periods are pre-treatment.
"""
import numpy as np


def _fw_step(A, x, b, eta, alpha=None):
    Ax = A @ x
    half_grad = (Ax - b) @ A + eta * x
    i = int(np.argmin(half_grad))
    if alpha is not None:
        x = x * (1 - alpha); x[i] += alpha
        return x
    d_x = -x.copy(); d_x[i] = 1 - x[i]
    if np.all(d_x == 0):
        return x
    d_err = A[:, i] - Ax
    step = -(half_grad @ d_x) / (d_err @ d_err + eta * (d_x @ d_x))
    step = min(1.0, max(0.0, step))
    return x + step * d_x


def _sc_weight_fw(Y, zeta, intercept=True, lam=None, min_decrease=1e-3, max_iter=1000):
    """Y: (N0, T0+1); last column is the target. Mirrors synthdid::sc.weight.fw."""
    T0 = Y.shape[1] - 1; N0 = Y.shape[0]
    lam = np.full(T0, 1.0 / T0) if lam is None else lam.copy()
    if intercept:
        Y = Y - Y.mean(axis=0)
    A, b = Y[:, :T0], Y[:, T0]
    eta = N0 * zeta ** 2
    vals = []
    for t in range(max_iter):
        lam = _fw_step(A, lam, b, eta)
        err = Y @ np.append(lam, -1.0)
        vals.append(zeta ** 2 * (lam @ lam) + (err @ err) / N0)
        if t >= 1 and vals[-2] - vals[-1] <= min_decrease ** 2:
            break
    return lam


def _sparsify(v):
    v = np.where(v <= v.max() / 4, 0.0, v)
    return v / v.sum()


def _fit_sparse(Ymat, zeta, intercept, min_dec):
    """synthdid default: 100 iterations, sparsify (weights <= max/4 -> 0), then up to 10,000 more."""
    w = _sc_weight_fw(Ymat, zeta, intercept=intercept, min_decrease=min_dec, max_iter=100)
    return _sc_weight_fw(Ymat, zeta, intercept=intercept, lam=_sparsify(w), min_decrease=min_dec, max_iter=10000)


def _weights(Y, N0, T0, kind):
    N, T = Y.shape; N1, T1 = N - N0, T - T0
    noise = np.diff(Y[:N0, :T0], axis=1).std(ddof=1)          # sd of first differences, controls, pre-period
    eta_omega = ((N1 * T1) ** 0.25) if kind == "sdid" else 1e-6
    zeta_omega, zeta_lambda = eta_omega * noise, 1e-6 * noise
    min_dec = 1e-5 * noise
    # time weights (SDID only): pre-period control outcomes -> post-period control mean
    if kind == "sdid":
        Yl = np.column_stack([Y[:N0, :T0], Y[:N0, T0:].mean(axis=1)])           # (N0, T0+1)
        lam = _fit_sparse(Yl, zeta_lambda, True, min_dec)
    else:
        lam = np.full(T0, 1.0 / T0)
    # unit weights: control pre-period paths -> treated pre-period mean path
    Yo = np.column_stack([Y[:N0, :T0].T, Y[N0:, :T0].mean(axis=0)])          # (T0, N0+1)
    om = _fit_sparse(Yo, zeta_omega, kind == "sdid", min_dec)
    return om, lam


def estimate(Y, N0, T0, kind="sdid"):
    """kind: 'sdid', 'sc' or 'did'. Returns dict with tau, unit weights omega, time weights lambda."""
    Y = np.asarray(Y, float); N, T = Y.shape
    if kind == "did":
        om, lam = np.full(N0, 1.0 / N0), np.full(T0, 1.0 / T0)
    else:
        om, lam = _weights(Y, N0, T0, kind)
    if kind == "sc":
        lam = np.zeros(T0)                                      # SC: no pre-period differencing
    om_full = np.concatenate([-om, np.full(N - N0, 1.0 / (N - N0))])
    lam_full = np.concatenate([-lam, np.full(T - T0, 1.0 / (T - T0))])
    with np.errstate(all="ignore"):          # spurious warnings from macOS Accelerate matmul; result checked
        tau = float(np.einsum("i,ij,j->", om_full, Y, lam_full))
    return {"tau": float(tau), "omega": om, "lambda": lam}


def gap_path(Y, N0, T0, res):
    """Treated minus weighted controls in every period, after removing the weighted pre-period level difference
    (SDID/DiD). For SC (lambda all zero) no level shift is removed."""
    Y = np.asarray(Y, float)
    diff = Y[N0:].mean(axis=0) - res["omega"] @ Y[:N0]
    lam = res["lambda"]
    base = lam @ diff[:T0] if lam.sum() > 0 else 0.0
    return diff - base


def placebo_se(Y, N0, T0, kind="sdid", reps=None, rng=0):
    """synthdid 'placebo' variance (Algorithm 4): reassign treatment to random controls, re-estimate.
    With few controls, uses every control once (deterministic) when reps is None."""
    Y = np.asarray(Y, float); N1 = Y.shape[0] - N0
    Yc = Y[:N0]; taus = []
    if reps is None:
        for j in range(N0):
            order = [k for k in range(N0) if k != j] + [j]
            taus.append(estimate(Yc[order], N0 - 1, T0, kind)["tau"])
    else:
        g = np.random.default_rng(rng)
        for _ in range(reps):
            p = g.permutation(N0)
            taus.append(estimate(Yc[p], N0 - N1, T0, kind)["tau"])
    taus = np.array(taus)
    return float(np.sqrt((len(taus) - 1) / len(taus)) * taus.std(ddof=1)), taus
