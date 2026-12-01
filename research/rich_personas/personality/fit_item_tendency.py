"""One frozen offline BFAS fit; no test-driven tuning or inference calls."""
import datetime
import hashlib
import importlib.metadata
import json
from pathlib import Path
import warnings

import numpy as np
import rdata

import audit_item_level_source as source
import item_tendency as model

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / 'artifacts/rich/bfas_item_tendency_v1'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def load_data():
    audit = json.loads((source.ROOT / 'source_audit.json').read_text())
    assert audit['status'] == 'passed'
    for name, h in audit['source_sha256'].items():
        assert sha(source.ROOT / name) == h
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        raw = rdata.read_rda(source.ROOT / 'percival_raw.RData')['percival_raw']
    w1 = raw[(raw.survey_wave.astype(str) == '1') & (raw.survey_progress == 100)]
    flags = np.column_stack([
        np.array([source.longest(row) for row in w1.filter(regex='^' + prefix).to_numpy()]) > threshold
        for prefix, threshold in [('bfas', 32), ('swls', 4), ('rses', 8)]
    ])
    retained = w1[flags.sum(axis=1) <= 1]
    dictionary = json.loads((source.ROOT / 'item_dictionary.json').read_text())
    columns = [d['column'] for d in dictionary]
    complete = retained[retained[columns].notna().all(axis=1)].copy()
    assert len(retained) == 4492 and len(complete) == 4368
    keyed = model.key_responses(complete[columns].to_numpy(dtype=float), [d['reverse'] for d in dictionary])
    return complete, keyed, dictionary, sorted(set(str(w.message) for w in caught))


def evaluate_loss(loss, baseline):
    current, previous = float(loss.mean()), float(baseline.mean())
    return {'conditional_nll': current, 'baseline_nll': previous,
            'relative_improvement': (previous - current) / previous}


def main():
    if OUT.exists():
        raise ValueError('Refuse to replace an existing fit; inspect its retained results')
    frame, keyed, dictionary, reader_warnings = load_data()
    language = frame.demo_language_survey.astype(str).to_numpy()
    rng = np.random.default_rng(2026113010)
    train, test = [], []
    for lang in ('German', 'French', 'Italian'):
        indices = np.flatnonzero(language == lang)
        rng.shuffle(indices)
        cut = int(.75 * len(indices))
        train.extend(indices[:cut]); test.extend(indices[cut:])
    train, test = np.sort(train), np.sort(test)
    assert not set(train).intersection(test) and len(train) + len(test) == len(frame)
    files = [Path(__file__), HERE / 'item_tendency.py', HERE / 'test_item_tendency.py',
             HERE / 'ITEM_TENDENCY_PLAN_2026-11-30.md', HERE / 'audit_item_level_source.py',
             source.ROOT / 'source_audit.json', source.ROOT / 'item_dictionary.json',
             source.ROOT / 'percival_raw.RData']
    manifest = {'version': model.VERSION, 'created_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                'source_hashes': {str(p.relative_to(ROOT)): sha(p) for p in files},
                'train_n': len(train), 'test_n': len(test), 'complete_case_excluded': 124,
                'participant_hashes': [hashlib.sha256(str(x).encode()).hexdigest() for x in frame.survey_id],
                'train_indices': train.tolist(), 'test_indices': test.tolist(),
                'packages': {p: importlib.metadata.version(p) for p in ['rdata', 'numpy', 'pandas', 'scipy']},
                'reader_warnings': reader_warnings, 'population_scope': 'Swiss complete-case adults, not Swedish norms'}
    write(OUT / 'manifest.json', manifest)
    for path in files:
        dest = OUT / 'snapshot' / path.relative_to(ROOT)
        dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes(path.read_bytes())

    losses, baselines = np.zeros((len(test), 100)), np.zeros((len(test), 100))
    item_stats, block_stats, all_fits = [], [], []
    for block in range(5):
        target, anchors = model.block_columns(dictionary, block)
        predictors = model.predictors(keyed, dictionary, block)
        center = predictors[train].mean(axis=0)
        scale = predictors[train].std(axis=0, ddof=0)
        standardized = (predictors - center) / scale
        xtrain, xtest = standardized[train], standardized[test]
        ytrain, ytest = keyed[train][:, target], keyed[test][:, target]
        fits = [model.fit_item(xtrain, ytrain[:, j]) for j in range(20)]
        all_fits.extend(fits)
        residuals = model.residual_means(xtrain, ytrain, fits)
        empirical_corr = model.residual_correlation(residuals, 0.)
        observed_corr = model.correlation(ytest)
        upper = np.triu_indices(20, 1)
        simulations = {}
        for shrink in (1., .5, 0.):
            corr = model.residual_correlation(residuals, shrink)
            predictions = []
            for replicate in range(40):
                draw = model.draw(xtest, fits, corr,
                                  np.random.default_rng(2026113011 + block * 1000 + replicate))
                predictions.append(model.correlation(draw)[upper])
            estimates = np.array(predictions)
            simulations[str(shrink)] = {
                'pairwise_correlation_mae': float(np.abs(estimates.mean(axis=0) - observed_corr[upper]).mean()),
                'mean_pair_mc_se': float((estimates.std(axis=0, ddof=1) / np.sqrt(40)).mean()),
                'residual_min_eigenvalue': float(np.linalg.eigvalsh(corr).min()),
                'pair_n': len(upper[0]), 'replicates': 40}
        for j, index in enumerate(target):
            fit = fits[j]; actual = ytest[:, j].astype(int) - 1
            probs = model.probabilities(xtest, np.array(fit['beta']), np.array(fit['cuts']))
            assert np.isfinite(probs).all() and (probs >= 0).all()
            np.testing.assert_allclose(probs.sum(axis=1), 1., atol=1e-12)
            losses[:, index] = -np.log(np.maximum(probs[np.arange(len(test)), actual], 1e-14))
            baselines[:, index] = -np.log(np.array(fit['baseline'])[actual])
            frequencies = np.bincount(actual, minlength=5) / len(actual)
            predicted_frequencies = probs.mean(axis=0)
            contrasts = np.zeros((3, 10)); contrasts[:, model.ASPECTS.index(dictionary[index]['aspect'])] = [-2, 0, 2]
            tails = model.probabilities(contrasts, np.array(fit['beta']), np.array(fit['cuts']))
            item_stats.append({'column': dictionary[index]['column'], 'aspect': dictionary[index]['aspect'],
                               'block': block, **evaluate_loss(losses[:, index], baselines[:, index]),
                               'observed_frequencies': frequencies.tolist(), 'predicted_frequencies': predicted_frequencies.tolist(),
                               'category_mae': float(np.abs(frequencies - predicted_frequencies).mean()),
                               'category_max_error': float(np.abs(frequencies - predicted_frequencies).max()),
                               'tail_probabilities_keyed': tails.tolist(),
                               'central_entropy_bits': float(-np.sum(tails[1] * np.log2(np.maximum(tails[1], 1e-300))))})
        fitted = {'block': block, 'aspects': model.ASPECTS, 'target_columns': [dictionary[i]['column'] for i in target],
                  'anchor_columns': [[dictionary[i]['column'] for i in group] for group in anchors],
                  'predictor_center': center.tolist(), 'predictor_scale': scale.tolist(), 'fits': fits,
                  'empirical_residual_correlation': empirical_corr.tolist(), 'default_identity_shrinkage': .5,
                  'bridge': 'Eight-item standardized source proxies; NOT yet calibrated to persona full-scale latent z values'}
        write(OUT / ('block%d.json' % block), fitted)
        block_stats.append({'block': block, 'simulation': simulations})
        print(json.dumps({'block': block, 'fitted': len(fits), 'converged': sum(f['converged'] for f in fits),
                          'bound_hits': sum(bool(f['bound_hits']) for f in fits), 'simulation': simulations}), flush=True)

    rng = np.random.default_rng(2026113012)
    sampled = rng.integers(0, len(test), size=(1000, len(test)))
    lc, lb = losses.mean(axis=1), baselines.mean(axis=1)
    bootstrap = (lb[sampled].mean(axis=1) - lc[sampled].mean(axis=1)) / lb[sampled].mean(axis=1)
    overall = evaluate_loss(losses, baselines)
    languages = {lang: evaluate_loss(losses[language[test] == lang], baselines[language[test] == lang])
                 for lang in ('German', 'French', 'Italian')}
    aspects = {}
    for aspect in model.ASPECTS:
        cols = [i for i, d in enumerate(dictionary) if d['aspect'] == aspect]
        aspects[aspect] = evaluate_loss(losses[:, cols], baselines[:, cols])
    correlation_errors = {str(shrink): float(np.mean([b['simulation'][str(shrink)]['pairwise_correlation_mae']
                                                     for b in block_stats])) for shrink in (1., .5, 0.)}
    interval = np.quantile(bootstrap, [.025, .975]).tolist()
    category_mae = float(np.mean([s['category_mae'] for s in item_stats]))
    better = sum(s['relative_improvement'] > 0 for s in item_stats)
    checks = {
        '100_converged_fits': len(all_fits) == 100 and all(f['converged'] for f in all_fits),
        'no_parameter_bound_hits': not any(f['bound_hits'] for f in all_fits),
        'unique_target_coverage': len({s['column'] for s in item_stats}) == 100,
        'overall_improvement_at_least_3_percent': overall['relative_improvement'] >= .03,
        'participant_bootstrap_lower_bound_positive': interval[0] > 0,
        'each_language_improves': all(v['relative_improvement'] > 0 for v in languages.values()),
        'at_least_75_items_improve': better >= 75,
        'category_mae_below_025': category_mae < .025,
        'joint_correlation_error_not_worse_by_005': correlation_errors['0.5'] <= correlation_errors['1.0'] + .005,
        'tail_categories_remain_positive': all(np.array(s['tail_probabilities_keyed']).min() > 0 for s in item_stats),
    }
    result = {'status': 'passes_offline_screen' if all(checks.values()) else 'not_advanced',
              'checks': checks, 'overall': overall, 'participant_bootstrap_95_interval': interval,
              'bootstrap_replicates': 1000, 'per_language': languages, 'per_aspect': aspects,
              'improved_items': better, 'mean_category_mae': category_mae,
              'max_item_category_error': max(s['category_max_error'] for s in item_stats),
              'pairwise_correlation_mae': correlation_errors, 'blocks': block_stats, 'items': item_stats,
              'train_n': len(train), 'test_n': len(test),
              'test_by_language': {lang: int(sum(language[test] == lang)) for lang in languages},
              'max_gradient': max(f['gradient_max'] for f in all_fits),
              'literary_acceptance': 'not tested; no biography generated',
              'swedish_validity': 'not established; Swiss complete-case adult data',
              'bridge_validity': 'not established; eight-item predictors differ from generated full-scale aspect states'}
    write(OUT / 'results.json', result)
    np.savez_compressed(OUT / 'heldout_losses.npz', conditional=losses, baseline=baselines)
    for rel, h in manifest['source_hashes'].items():
        assert sha(ROOT / rel) == sha(OUT / 'snapshot' / rel) == h
    print(json.dumps({k: result[k] for k in ['status', 'checks', 'overall', 'improved_items',
                                          'mean_category_mae', 'pairwise_correlation_mae', 'train_n', 'test_n']}))


if __name__ == '__main__':
    main()
