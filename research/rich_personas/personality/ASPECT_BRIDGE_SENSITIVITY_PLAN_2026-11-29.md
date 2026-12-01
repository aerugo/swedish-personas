# J3: weaker cross-instrument links, numerical sensitivity

Predeclared before the run, 2026-11-29. Research only; no production change,
new personality evidence, inference calls or biography revisions.

Use every record in the archived history-route cohort, with all four recorded
history-effect scenarios and their fixed-history (reverse) draws. Preserve their
five domains, history, subset history and occupation/conditioning cells exactly.
Use the archived Python 3.13 runtime. The current aspect adapter conditions on
rounded/clipped T scores; preserve this boundary and record it explicitly.

Let R be the frozen Swiss aspect correlation, B its standardized domain mapping,
C = B R B', K = R B' C^-1, and S = R - K C K'. Current code samples A = K D + e,
where e has covariance S and D is the Swedish domain input in B's order. This
makes B A = D exactly before aspect rounding. It is an instrument-equality
assumption, not an observed Swedish BFAS relationship.

For sensitivity only, introduce a BFAS-domain value Z:

    Z = lambda D + sqrt(1-lambda²) E,   E ~ N(0,C)
    A = K Z + e,                       e ~ N(0,S)

E is independent of D, e and the assigned outcomes. Set lambda to 1, .8, .5 and
0. The latter is a no-link diagnostic, not a recommended population model; .8
and .5 are illustrative weakening scenarios, not fitted reliability estimates.
The same scalar for five domains and the Gaussian noise are additional explicit
assumptions. They do not reproduce an empirically estimated BFI-2-XS/BFAS bridge.
The source study's different-instrument average correlation is not a substitute.

Keep the original aspect-residual stream and add a separate seeded bridge-error
stream. Reuse common draws across scenarios. At lambda 1, public scores must
match the existing adapter exactly on 256 saved records in each history scenario.
At lambda 0, aspect draws are identical across history-effect scenarios for the
same person, while chance sample associations with history can remain.

Independent matrix checks must recover B K = I, B S = 0 and the source-joint
identity Var(A) = R when Var(D) = C. Under the actual fixed inputs, expected
conditional variance is V = R - lambda² K C K', and mean is lambda K D. Check
innovation means, second moments and domain/innovation cross-moments within six
Monte Carlo standard errors, with zero-error cases handled explicitly. These
are computational screens, not empirical goodness-of-fit thresholds. Check
positive semidefiniteness before dispatching the numerical run.

Report all ten aspect means, covariance, quantiles, tails, clipping, within-pair
differences and history-conditional means/spread. Separate latent results from
rounded display values. Report how the induced aspect/history relationship
changes with lambda. Do not require it to vanish in a finite sample or force
every rare combination to occur. Archive inputs/code/hashes, failures and the
full results. A passing simulation does not choose a bridge strength, validate
Swedish aspect norms, or establish richer prose.
