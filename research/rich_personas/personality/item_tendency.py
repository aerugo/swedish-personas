"""Research-only ordinal response model; no production integration or Swedish norms."""
import numpy as np
from scipy.optimize import minimize
from scipy.special import ndtr, ndtri

VERSION = "bfas-ordinal-blocks-0.1"
RIDGE = 0.001
ASPECTS = ("compassion", "politeness", "industriousness", "orderliness",
           "assertiveness", "enthusiasm", "volatility", "withdrawal", "intellect", "openness")


def key_responses(values, reverse):
    values = np.asarray(values)
    return np.where(np.asarray(reverse), 6 - values, values)


def block_columns(dictionary, block):
    if type(block) is not int or not 0 <= block < 5:
        raise ValueError("Expected block 0..4")
    targets = [i for i, d in enumerate(dictionary)
               if int(d["column"].rsplit("_", 1)[1]) in (2 * block + 1, 2 * block + 2)]
    anchors = [[i for i, d in enumerate(dictionary) if d["aspect"] == a and i not in targets]
               for a in ASPECTS]
    if len(targets) != 20 or any(len(indices) != 8 for indices in anchors):
        raise ValueError("Incomplete item block")
    return targets, anchors


def predictors(keyed, dictionary, block):
    _, anchors = block_columns(dictionary, block)
    return np.column_stack([keyed[:, indices].mean(axis=1) for indices in anchors])


def unpack(parameters):
    beta = parameters[:10]
    origin, gaps = parameters[10], np.exp(parameters[11:14])
    cuts = np.r_[origin, origin + np.cumsum(gaps)]
    return beta, cuts


def probabilities(x, beta, cuts):
    bounds = np.r_[-np.inf, cuts, np.inf]
    z = bounds[None, :] - np.einsum('ni,i->n', x, beta)[:, None]
    # Upper-tail subtraction through symmetry avoids 1-1 cancellation.
    lower, upper = z[:, :-1], z[:, 1:]
    return np.where(lower > 0, ndtr(-lower) - ndtr(-upper), ndtr(upper) - ndtr(lower))


def objective(parameters, x, y):
    beta, cuts = unpack(parameters)
    bounds = np.r_[-np.inf, cuts, np.inf]
    mu = np.einsum('ni,i->n', x, beta)
    lower, upper = bounds[y] - mu, bounds[y + 1] - mu
    prob = np.where(lower > 0, ndtr(-lower) - ndtr(-upper), ndtr(upper) - ndtr(lower))
    floored = np.maximum(prob, 1e-14)
    density_lower = np.exp(-0.5 * lower ** 2) / np.sqrt(2 * np.pi)
    density_upper = np.exp(-0.5 * upper ** 2) / np.sqrt(2 * np.pi)
    ratio_lower = np.where(prob > 1e-14, density_lower / floored, 0.)
    ratio_upper = np.where(prob > 1e-14, density_upper / floored, 0.)
    n = len(y)
    grad_beta = np.einsum('ni,n->i', x, ratio_upper - ratio_lower) / n + RIDGE * beta
    grad_cut = np.bincount(y[y < 4], weights=-ratio_upper[y < 4], minlength=4)
    grad_cut += np.bincount(y[y > 0] - 1, weights=ratio_lower[y > 0], minlength=4)
    grad_cut /= n
    gradient = np.r_[grad_beta, grad_cut.sum(),
                     np.exp(parameters[11:14]) * np.cumsum(grad_cut[::-1])[::-1][1:]]
    return float(-np.log(floored).mean() + RIDGE * (beta @ beta) / 2), gradient


def fit_item(x, y):
    y = np.asarray(y, dtype=int) - 1
    counts = np.bincount(y, minlength=5) + 0.5
    baseline = counts / counts.sum()
    cuts = ndtri(np.cumsum(baseline)[:-1])
    initial = np.r_[np.zeros(10), cuts[0], np.log(np.diff(cuts))]
    bounds = [(-5., 5.)] * 10 + [(-6., 3.)] + [(-5., 3.)] * 3
    result = minimize(objective, initial, args=(x, y), jac=True, method="L-BFGS-B",
                      bounds=bounds, options={"maxiter": 300, "ftol": 1e-11, "gtol": 1e-6})
    beta, cuts = unpack(result.x)
    return {"beta": beta.tolist(), "cuts": cuts.tolist(), "baseline": baseline.tolist(),
            "converged": bool(result.success), "message": str(result.message),
            "iterations": int(result.nit), "gradient_max": float(np.max(np.abs(result.jac))),
            "bound_hits": [i for i, (v, (lo, hi)) in enumerate(zip(result.x, bounds))
                           if min(v - lo, hi - v) < 1e-6]}


def residual_means(x, keyed_y, fits):
    out = []
    for j, fit in enumerate(fits):
        mu = np.einsum('ni,i->n', x, np.array(fit["beta"]))
        bounds = np.r_[-np.inf, fit["cuts"], np.inf]
        y = keyed_y[:, j].astype(int) - 1
        lower, upper = bounds[y] - mu, bounds[y + 1] - mu
        probs = probabilities(x, np.array(fit["beta"]), np.array(fit["cuts"]))[np.arange(len(x)), y]
        out.append((np.exp(-lower ** 2 / 2) - np.exp(-upper ** 2 / 2)) /
                   (np.sqrt(2 * np.pi) * np.maximum(probs, 1e-14)))
    return np.column_stack(out)


def correlation(values):
    centered = values - values.mean(axis=0)
    products = np.einsum('ni,nj->ij', centered, centered)
    norm = np.sqrt(np.diag(products))
    return products / norm[:, None] / norm[None, :]


def residual_correlation(residuals, shrinkage):
    if not 0 <= shrinkage <= 1:
        raise ValueError("Invalid identity shrinkage")
    empirical = correlation(residuals)
    return (1 - shrinkage) * empirical + shrinkage * np.eye(empirical.shape[0])


def draw(x, fits, correlation, rng):
    beta = np.array([f["beta"] for f in fits])
    cuts = np.array([f["cuts"] for f in fits])
    lower = np.linalg.cholesky(correlation)
    latent = (np.einsum('ni,ji->nj', x, beta) +
              np.einsum('ni,ji->nj', rng.standard_normal((len(x), len(fits))), lower))
    if not np.isfinite(latent).all():
        raise ValueError('Nonfinite latent response')
    return 1 + np.sum(latent[:, :, None] > cuts[None, :, :], axis=2)
