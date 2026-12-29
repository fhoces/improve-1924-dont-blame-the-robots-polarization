"""Smoothing and fit statistics.
lowess_stata follows the method of Stata's lowess command as documented in the Stata manual ([R] lowess):
running-line least squares with tricube weights over the k = floor((N*bwidth - 0.5)/2) points on each
side (truncated at the ends), Delta = 1.0001 * the largest distance in the window, no robustness passes.
The lowess R-squared is the paper's footnote 24."""
import numpy as np


def lowess_stata(x, y, bw):
    x = np.asarray(x, float); y = np.asarray(y, float)
    o = np.argsort(x, kind="mergesort"); xs, ys = x[o], y[o]
    n = len(xs); k = int(np.floor((n * bw - 0.5) / 2))
    fit = np.empty(n)
    for i in range(n):
        lo, hi = max(0, i - k), min(n - 1, i + k)
        xx, yy = xs[lo:hi + 1], ys[lo:hi + 1]
        delta = 1.0001 * max(xs[hi] - xs[i], xs[i] - xs[lo])
        w = (1 - (np.abs(xx - xs[i]) / delta) ** 3) ** 3
        sw = w.sum(); mx = (w * xx).sum() / sw; my = (w * yy).sum() / sw
        sxx = (w * (xx - mx) ** 2).sum()
        b = (w * (xx - mx) * (yy - my)).sum() / sxx if sxx > 0 else 0.0
        fit[i] = my + b * (xs[i] - mx)
    out = np.empty(n); out[o] = fit
    return out


def lowess_sm(x, y, bw):
    from statsmodels.nonparametric.smoothers_lowess import lowess
    return lowess(y, x, frac=bw, it=0, return_sorted=False)


def lowess_r2(y, fit):
    y = np.asarray(y, float); fit = np.asarray(fit, float)
    return float(((fit - fit.mean()) ** 2).sum() / ((y - y.mean()) ** 2).sum())


def quad_fit(x, y):
    """OLS of y on x and x squared: R-squared, t on each term (usual standard errors), F of both terms."""
    x = np.asarray(x, float); y = np.asarray(y, float)
    X = np.column_stack([np.ones_like(x), x, x ** 2])
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ b; n, p = X.shape
    s2 = (e @ e) / (n - p)
    se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))
    tss = ((y - y.mean()) ** 2).sum(); r2 = 1 - (e @ e) / tss
    F = (r2 / 2) / ((1 - r2) / (n - p))
    return {"quad_r2": float(r2), "t_linear": float(b[1] / se[1]), "t_quadratic": float(b[2] / se[2]), "F_joint": float(F)}
