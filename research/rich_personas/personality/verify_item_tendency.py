"""Reconstruct held-out predictions from frozen source and parameters, without refitting."""
import hashlib
import json
from pathlib import Path
import numpy as np
import fit_item_tendency as run
import item_tendency as model


def main():
    manifest = json.loads((run.OUT / 'manifest.json').read_text())
    results = json.loads((run.OUT / 'results.json').read_text())
    for path, digest in manifest['source_hashes'].items():
        assert run.sha(run.ROOT / path) == run.sha(run.OUT / 'snapshot' / path) == digest
    frame, keyed, dictionary, _ = run.load_data()
    assert manifest['participant_hashes'] == [hashlib.sha256(str(x).encode()).hexdigest() for x in frame.survey_id]
    train, test = np.array(manifest['train_indices']), np.array(manifest['test_indices'])
    assert len(set(train) & set(test)) == 0
    saved = np.load(run.OUT / 'heldout_losses.npz')
    all_targets = []
    source_checks = 0
    for block in range(5):
        fitted = json.loads((run.OUT / ('block%d.json' % block)).read_text())
        target, anchors = model.block_columns(dictionary, block)
        all_targets.extend(target)
        assert fitted['target_columns'] == [dictionary[i]['column'] for i in target]
        assert fitted['anchor_columns'] == [[dictionary[i]['column'] for i in a] for a in anchors]
        assert not set(target).intersection(i for group in anchors for i in group)
        x = model.predictors(keyed, dictionary, block)
        np.testing.assert_array_equal(x[train].mean(axis=0), fitted['predictor_center'])
        np.testing.assert_array_equal(x[train].std(axis=0), fitted['predictor_scale'])
        standardized = (x - fitted['predictor_center']) / fitted['predictor_scale']
        for j, index in enumerate(target):
            fit = fitted['fits'][j]
            probabilities = model.probabilities(standardized[test], np.array(fit['beta']), np.array(fit['cuts']))
            actual = keyed[test, index].astype(int) - 1
            losses = -np.log(np.maximum(probabilities[np.arange(len(test)), actual], 1e-14))
            np.testing.assert_array_equal(losses, saved['conditional'][:, index])
            counts = np.bincount(keyed[train, index].astype(int) - 1, minlength=5) + .5
            np.testing.assert_array_equal(counts / counts.sum(), fit['baseline'])
            np.testing.assert_array_equal(-np.log(np.array(fit['baseline'])[actual]), saved['baseline'][:, index])
            source_checks += 1
    assert sorted(all_targets) == list(range(100))
    assert run.evaluate_loss(saved['conditional'], saved['baseline']) == results['overall']
    observed20 = run.ROOT / 'artifacts/rich/gemma_current30_fresh20_verified'
    assert run.sha(observed20 / 'profiles.jsonl') == '6e86eec361721911ee5d52c07850b6dc279047293a89fa937fd6ea803d7aba4f'
    assert run.sha(observed20 / 'report.html') == 'e01a11cea0edb506910bbe86c9f85dbd29ec178c9210c7be87ce3ad758a77314'
    report = json.loads((run.OUT / 'report_verification.json').read_text())
    assert run.sha(run.OUT / 'results.json') == report['results_sha256']
    assert run.sha(run.OUT / 'report.html') == report['report_sha256']
    bundle_files = ['block%d.json' % i for i in range(5)] + ['manifest.json', 'results.json']
    run.write(run.OUT / 'model_bundle.json', {
        'version': model.VERSION,
        'files_sha256': {name: run.sha(run.OUT / name) for name in bundle_files},
        'dictionary_sha256': run.sha(run.HERE / 'item_level_sources/item_dictionary.json'),
        'activation': 'research only; persona bridge not yet validated',
        'default_residual_identity_shrinkage': .5,
        'scope': 'one 20-item block per draw; no validated 100-item concatenation',
    })
    out = {'status': 'passed', 'item_prediction_reconstructions': source_checks,
           'train_test_disjoint': True, 'target_exclusion_verified': True,
           'training_only_standardization_and_baselines': True,
           'saved_losses_and_aggregate_exact': True, 'source_code_snapshots_unchanged': True,
           'original_twenty_unchanged': True, 'inference_calls': 0,
           'scope': 'Reproduction of a numerical diagnostic, not independent psychometric or literary validation'}
    run.write(run.OUT / 'reconstruction_verification.json', out)
    print(json.dumps(out))


if __name__ == '__main__':
    main()
