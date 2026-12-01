"""Publication must reject inconsistent evidence, without needing private caches."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

import pytest


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


@pytest.fixture
def evidence(tmp_path):
    reference = dict(id='old-reference', task_summary='旧经验', root_cause='根因原文',
                     solution='修复原文', applicability=['适用边界'], constraints=['约束'])
    cases, tasks, plan, baselines, originals, selections, candidates = [], [], [], {}, {}, {}, {}
    for case_id in ('case-a', 'case-b'):
        source = tmp_path / case_id
        source.mkdir()
        (source / 'code.py').write_text('value = 0\n', encoding='utf-8')
        original = hashlib.sha256((source / 'code.py').read_bytes()).hexdigest()
        cases.append(dict(project=dict(id=case_id, label=case_id, source=case_id, expected_tests=2),
                          target_tests=['tests/test_contract.py::test_target'],
                          regression_tests=['tests/test_contract.py::test_regression']))
        originals[case_id] = {'code.py': original}
        selections[case_id] = dict(manual=reference, system=reference, candidate_ids=['old-reference'])
        candidates[case_id] = [dict(id='old-reference', title='旧经验', score=3)]
        baselines[case_id] = dict(valid=True, verification=dict(complete=True, unexpected=[],
            target=dict(expected=1, passed=0, outcomes={'tests/test_contract.py::test_target': 'failed'}),
            regression=dict(expected=1, passed=1, outcomes={'tests/test_contract.py::test_regression': 'passed'})))
        for repetition in range(1, 4):
            for condition in ('none', 'manual', 'system'):
                trial_id = f'{case_id}-{condition}-r{repetition}'
                spec = dict(trial_id=trial_id, project=case_id, condition=condition, repetition=repetition)
                plan.append(spec)
                workspace = tmp_path / 'run' / 'trials' / f'{len(plan):03d}' / 'workspaces' / trial_id
                workspace.mkdir(parents=True)
                (workspace / 'code.py').write_text('value = 1\n', encoding='utf-8')
                selected = None if condition == 'none' else reference
                ids, hashes = ([reference['id']], [digest(reference)]) if selected else ([], [])
                events = [dict(phase='decision', success=True, usage=dict(total_tokens=100),
                               request_experience_ids=ids, request_experience_hashes=hashes),
                          dict(phase='extraction', success=True, usage=dict(total_tokens=20))]
                tasks.append(dict(**spec, workspace=str(workspace), outcome='passed', comparison_valid=True,
                    selected_reference=selected, elapsed_ms=1000, original_unchanged=True, protected_unchanged=True,
                    reference_received=bool(selected), injection_violations=[],
                    audit=dict(decision_rounds=1, model_requests=events),
                    steps=[dict(call=dict(name='write_file', arguments=dict(path='code.py', content='value = 1\n')),
                                result=dict(success=True))],
                    actual_requests=[dict(role='single', experience_ids=ids, content_sha256=hashes, payload_valid=True)],
                    metrics={phase: dict(requests=1, usage_complete_requests=1, total_tokens=value)
                             for phase, value in [('repair', 100), ('extraction', 20)]},
                    verification=dict(complete=True, unexpected=[], passed=True,
                        target=dict(expected=1, passed=1, outcomes={'tests/test_contract.py::test_target':'passed'}),
                        regression=dict(expected=1, passed=1, outcomes={'tests/test_contract.py::test_regression':'passed'})),
                    independent_verification=dict(success=True, metadata=dict(tests=2, failures=0, errors=0,
                        skipped=0, changed_files=['code.py']))))
    preregistration = dict(manifest=dict(cases=cases, repetitions=3), plan=plan, selections=selections,
                          original_hashes=originals, baselines=baselines, model='deepseek-flash', max_steps=10,
                          manual_selection_actor='assistant_proxy', source_reference_sha256='a' * 64)
    report = dict(status='completed', planned_tasks=18, plan=plan, tasks=tasks, selections=selections,
                  baselines=baselines, original_hashes=originals, requested_model='deepseek-flash', max_steps=10,
                  manual_selection_actor='assistant_proxy', source_reference_sha256='a' * 64,
                  preregistration_sha256='b' * 64, finished_at='2026-12-01T16:00:56+00:00',
                  frozen_unchanged=True, source_reference_unchanged=True, originals_unchanged=True,
                  preregistration_unchanged=True, code_unchanged=True)
    return report, preregistration, dict(root=tmp_path, run_directory=tmp_path / 'run',
        report_sha256='c' * 64, preregistration_sha256='b' * 64, candidates=candidates)


def build(evidence):
    from scripts.export_transfer_dashboard import build_snapshot
    report, preregistration, options = evidence
    return build_snapshot(report, preregistration, **options)


def test_exports_actual_patch_and_test_receipts_without_private_fields(evidence):
    evidence[0]['tasks'][0]['audit']['api_configuration'] = {'key_fingerprint':'PRIVATE-FINGERPRINT'}
    snapshot = build(evidence)
    trial = snapshot['trials'][0]
    assert len(snapshot['trials']) == 18
    assert trial['patch'] == '--- a/code.py\n+++ b/code.py\n@@ -1 +1 @@\n-value = 0\n+value = 1\n'
    assert trial['tests'] == dict(targetPassed=1, targetTotal=1, regressionPassed=1, regressionTotal=1)
    assert trial['testCases'] == [dict(name='tests/test_contract.py::test_target', outcome='passed', category='target'),
                                  dict(name='tests/test_contract.py::test_regression', outcome='passed', category='regression')]
    assert snapshot['cases'][0]['references'][0]['solution'] == '修复原文'
    assert snapshot['trials'][1]['injectedRequests'] == 1
    serialized = json.dumps(snapshot)
    assert 'PRIVATE-FINGERPRINT' not in serialized
    assert str(evidence[2]['root']).replace('\\', '\\\\') not in serialized
    assert 'api_configuration' not in serialized
    assert 'model_requests' not in serialized


@pytest.mark.parametrize('mutation', ['unfinished', 'duplicate', 'plan', 'plan_id', 'tests', 'reference', 'request_hash',
                                      'missing_request', 'usage', 'original', 'patch_drift', 'protected', 'registration', 'private_text'])
def test_rejects_false_completed_or_inconsistent_evidence(evidence, mutation):
    report, registration, options = evidence
    row = report['tasks'][1]
    if mutation == 'unfinished': report['status'] = 'running'
    elif mutation == 'duplicate': report['tasks'][-1] = deepcopy(report['tasks'][0])
    elif mutation == 'plan': registration['plan'] = registration['plan'][:-1]
    elif mutation == 'plan_id':
        report['plan'] = deepcopy(report['plan'])
        report['plan'][0]['trial_id'] = 'unregistered-id'
    elif mutation == 'tests': row['independent_verification']['metadata']['tests'] = 1
    elif mutation == 'reference': row['selected_reference'] = dict(row['selected_reference'], solution='改写经验')
    elif mutation == 'request_hash': row['actual_requests'][0]['content_sha256'] = ['wrong-hash']
    elif mutation == 'missing_request':
        row['actual_requests'].append(deepcopy(row['actual_requests'][0]))
    elif mutation == 'usage': row['metrics']['repair']['total_tokens'] = 999
    elif mutation == 'original': (options['root'] / 'case-a/code.py').write_text('changed', encoding='utf-8')
    elif mutation == 'patch_drift': (Path(row['workspace']) / 'code.py').write_text('value = 999\n', encoding='utf-8')
    elif mutation == 'protected': row['protected_unchanged'] = False
    elif mutation == 'registration': report['preregistration_sha256'] = 'wrong-hash'
    elif mutation == 'private_text': registration['manifest']['cases'][0]['project']['label'] = 'C:/Users/private/task'
    with pytest.raises(ValueError):
        build(evidence)


def test_incomplete_usage_stays_unknown(evidence):
    row = evidence[0]['tasks'][0]
    row['audit']['model_requests'][0]['usage'] = {}
    row['metrics']['repair'].update(total_tokens=None, usage_complete_requests=0)
    assert build(evidence)['trials'][0]['repairTokens'] is None


def test_patch_replays_successful_text_replacements(evidence):
    row = evidence[0]['tasks'][0]
    row['steps'] = [dict(call=dict(name='replace_text', arguments=dict(path='code.py', old='0', new='1')),
                         result=dict(success=True))]
    assert '+value = 1' in build(evidence)['trials'][0]['patch']


def test_summary_must_agree_with_the_exported_trials(evidence):
    from scripts.export_transfer_dashboard import verify_summary
    snapshot = build(evidence)
    summary = dict(independent_tasks=2, trials=18, groups=[
        dict(project=case_id, condition=condition, runs=3, passed=3, mean_repair_tokens=100,
             mean_extraction_tokens=20, mean_decisions=1, mean_seconds=1, repair_usage_complete=3)
        for case_id in ('case-a', 'case-b') for condition in ('none', 'manual', 'system')])
    verify_summary(snapshot, summary)
    summary['groups'][0]['mean_repair_tokens'] = 0
    with pytest.raises(ValueError):
        verify_summary(snapshot, summary)


def test_bundled_snapshot_remains_self_contained_and_matches_published_totals():
    path = Path(__file__).resolve().parents[2] / 'frontend/src/data/transferExperiment.json'
    snapshot = json.loads(path.read_text(encoding='utf-8'))
    assert len(snapshot['trials']) == 18
    totals = {condition: sum(row['repairTokens'] for row in snapshot['trials'] if row['condition'] == condition)
              for condition in ('none', 'manual', 'system')}
    assert totals == dict(none=207259, manual=221723, system=218221)
    assert all(row['patch'] and row['testCases'] and row['referenceVerified'] for row in snapshot['trials'])
    serialized = json.dumps(snapshot)
    for forbidden in ('api_configuration', 'key_fingerprint', 'task_id', 'workspace', 'source_file', 'D:', 'C:'):
        assert forbidden not in serialized
