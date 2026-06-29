"""Minimal pure-numpy stats: OLS with std errors, Poisson & logistic IRLS GLMs,
AUC. Written because scipy/statsmodels/sklearn would not install in the build
sandbox; these cover everything the analysis needs.
"""
import numpy as np

def ols(X, y):
    """OLS with HC0-ish (classical) standard errors. X includes intercept col."""
    X = np.asarray(X, float); y = np.asarray(y, float)
    XtX = X.T @ X
    XtX_inv = np.linalg.pinv(XtX)
    beta = XtX_inv @ X.T @ y
    resid = y - X @ beta
    n, k = X.shape
    sigma2 = (resid @ resid) / (n - k)
    se = np.sqrt(np.diag(sigma2 * XtX_inv))
    t = beta / se
    # R^2
    ss_res = resid @ resid; ss_tot = ((y - y.mean())**2).sum()
    r2 = 1 - ss_res/ss_tot
    return dict(beta=beta, se=se, t=t, r2=r2, resid=resid)

def _irls(X, y, link, max_iter=100, tol=1e-8, weights=None):
    X = np.asarray(X, float); y = np.asarray(y, float)
    n, k = X.shape
    beta = np.zeros(k)
    w0 = np.ones(n) if weights is None else np.asarray(weights, float)
    for _ in range(max_iter):
        eta = X @ beta
        if link == "log":      # Poisson
            mu = np.exp(np.clip(eta, -30, 30)); W = mu * w0; z = eta + (y - mu)/np.maximum(mu,1e-9)
        else:                  # logit (Bernoulli)
            mu = 1/(1+np.exp(-np.clip(eta,-30,30))); v = np.maximum(mu*(1-mu),1e-9); W = v*w0
            z = eta + (y - mu)/v
        WX = X * W[:,None]
        XtWX = X.T @ WX
        beta_new = np.linalg.pinv(XtWX) @ (X.T @ (W*z))
        if np.max(np.abs(beta_new - beta)) < tol:
            beta = beta_new; break
        beta = beta_new
    cov = np.linalg.pinv(XtWX)
    se = np.sqrt(np.diag(cov))
    return dict(beta=beta, se=se, t=beta/se)

def poisson(X, y, **kw):  return _irls(X, y, "log", **kw)
def logistic(X, y, **kw): return _irls(X, y, "logit", **kw)

def predict_poisson(beta, X):  return np.exp(np.clip(np.asarray(X,float)@beta, -30, 30))
def predict_logit(beta, X):    return 1/(1+np.exp(-np.clip(np.asarray(X,float)@beta,-30,30)))

def auc(y_true, score):
    y = np.asarray(y_true); s = np.asarray(score, float)
    pos = s[y==1]; neg = s[y==0]
    if len(pos)==0 or len(neg)==0: return float("nan")
    order = np.argsort(s); ranks = np.empty(len(s)); ranks[order]=np.arange(1,len(s)+1)
    # average ranks for ties
    _, inv, counts = np.unique(s, return_inverse=True, return_counts=True)
    csum = np.cumsum(counts); start = csum - counts + 1
    avg = (start + csum)/2.0
    ranks = avg[inv]
    R_pos = ranks[y==1].sum()
    return float((R_pos - len(pos)*(len(pos)+1)/2) / (len(pos)*len(neg)))

def zscore(a):
    a = np.asarray(a, float); return (a - a.mean())/a.std(ddof=0)
