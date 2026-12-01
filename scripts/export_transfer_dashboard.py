"""Publish a whitelist-only historical dashboard snapshot. Never calls a model.

The frontend consumes the checked-in JSON without backend or private cache access.
Re-exporting requires the original report, registration, frozen references and
trial workspaces; missing evidence is an error, never replaced by sample data.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
CONDITIONS = ('none', 'manual', 'system')


def digest(value):
    """The exact canonicalization used by the historical injection recorder."""
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inside(root, relative):
    name = PurePosixPath(relative)
    require(not name.is_absolute() and '..' not in name.parts and '\\' not in relative and ':' not in relative,
            'Evidence file names must be relative paths.')
    path = (root / str(name)).resolve()
    require(path.is_relative_to(root.resolve()), 'Evidence path escapes its root.')
    return path


def verify_tests(verification, case, metadata=None):
    require(verification.get('complete') is True and not verification.get('unexpected'), 'Incomplete test receipt.')
    counts, cases = {}, []
    for category in ('target', 'regression'):
        receipt = verification[category]
        expected = case[f'{category}_tests']
        outcomes = receipt['outcomes']
        require(set(outcomes) == set(expected) and len(outcomes) == len(expected), 'Test identities changed.')
        require(receipt['expected'] == len(expected), 'Test denominator changed.')
        require(all(outcome in ('passed', 'failed', 'error', 'skipped') for outcome in outcomes.values()),
                'Unknown test outcome.')
        passed = sum(outcome == 'passed' for outcome in outcomes.values())
        require(receipt['passed'] == passed, 'Test pass count disagrees with individual outcomes.')
        counts.update({f'{category}Passed': passed, f'{category}Total': len(expected)})
        cases.extend(dict(name=name, outcome=outcomes[name], category=category) for name in expected)
    if metadata is not None:
        require(metadata.get('tests') == len(cases), 'Independent final test count changed.')
        for key, outcome in (('failures', 'failed'), ('errors', 'error'), ('skipped', 'skipped')):
            require(metadata.get(key) == sum(row['outcome'] == outcome for row in cases),
                    'Independent final outcomes disagree.')
    return counts, cases


def phase_total(row, phase):
    events = []
    for event in row.get('audit', {}).get('model_requests', []):
        events.extend(event['requests'] if isinstance(event.get('requests'), list) else [event])
    events = [event for event in events if ('extraction' if event.get('phase') == 'extraction'
              else 'repair' if event.get('phase') else 'unknown') == phase]
    values = [event.get('usage', {}).get('total_tokens') for event in events]
    known = [value for value in values if type(value) is int and value >= 0]
    total = sum(known) if values and len(known) == len(values) else None
    recorded = row.get('metrics', {}).get(phase, {})
    require(recorded.get('total_tokens') == total and recorded.get('requests') == len(events)
            and recorded.get('usage_complete_requests') == len(known), 'Token audit and metrics disagree.')
    return total


def trial_patch(row, case, originals, root, run_directory):
    source = inside(root, case['project']['source'])
    # Historical absolute paths may point at another machine; locate by the
    # recorded relative suffix inside this evidence bundle instead.
    recorded = row['workspace'].replace('\\', '/')
    suffix = recorded.split('/trials/', 1)
    require(len(suffix) == 2, 'Trial workspace is missing its evidence-relative path.')
    workspace = inside(run_directory, 'trials/' + suffix[1])
    require(workspace.is_dir(), 'Actual trial workspace is missing.')
    final_writes = {}
    for step in row.get('steps', []):
        call = step.get('call', {})
        if step.get('result', {}).get('success') is not True or call.get('name') not in ('write_file', 'replace_text'):
            continue
        args = call['arguments']
        relative = args['path']
        original = inside(source, relative)
        if call['name'] == 'write_file':
            final_writes[relative] = args['content'].replace('\r\n', '\n')
        else:
            before = final_writes.get(relative, original.read_text(encoding='utf-8') if original.is_file() else '')
            require(args['old'] in before, 'Recorded replacement does not apply to the original source.')
            final_writes[relative] = before.replace(args['old'], args['new'], 1)
    paths = set(originals)
    paths.update(path.relative_to(workspace).as_posix() for path in workspace.rglob('*.py')
                 if '__pycache__' not in path.parts)
    changed, patches = [], []
    for relative in sorted(paths):
        before, after = inside(source, relative), inside(workspace, relative)
        old = before.read_text(encoding='utf-8') if before.is_file() else ''
        new = after.read_text(encoding='utf-8') if after.is_file() else ''
        if old != new:
            require(not relative.startswith('tests/') and relative.endswith('.py'), 'Protected source changed.')
            require(relative in final_writes and final_writes[relative] == new,
                    'Current workspace differs from the recorded final successful write.')
            changed.append(relative)
            patches.append(''.join(difflib.unified_diff(old.splitlines(keepends=True), new.splitlines(keepends=True),
                                                       fromfile=f'a/{relative}', tofile=f'b/{relative}')))
    recorded_changes = row['independent_verification']['metadata'].get('changed_files')
    require(sorted(changed) == sorted(recorded_changes or []), 'Workspace patch disagrees with final test receipt.')
    return changed, ''.join(patches)


def build_snapshot(report, registration, *, root, run_directory, report_sha256,
                   preregistration_sha256, candidates):
    require(report.get('status') == 'completed', 'Only completed experiments may be published.')
    require(report.get('preregistration_sha256') == preregistration_sha256, 'Registration hash changed.')
    for key in ('frozen_unchanged', 'source_reference_unchanged', 'originals_unchanged',
                'preregistration_unchanged', 'code_unchanged'):
        require(report.get(key) is True, 'Historical integrity check did not pass.')
    for key in ('selections', 'baselines', 'original_hashes', 'source_reference_sha256'):
        require(report.get(key) == registration.get(key), f'Registered {key} changed.')
    require(report['requested_model'] == registration['model'] and report['max_steps'] == registration['max_steps'],
            'Registered model or budget changed.')
    require(report['manual_selection_actor'] == registration['manual_selection_actor'] == 'assistant_proxy',
            'Manual selector attribution changed.')
    specs = registration['manifest']['cases']
    repetitions = registration['manifest']['repetitions']
    expected = {(case['project']['id'], condition, rep) for case in specs
                for condition in CONDITIONS for rep in range(1, repetitions + 1)}
    identity = lambda row: (row['project'], row['condition'], row['repetition'])
    rows = report['tasks']
    require(len(expected) == 18 and report['planned_tasks'] == len(rows) == 18,
            'This published pilot requires all 18 scheduled trials.')
    for schedule in (report['plan'], registration['plan'], rows):
        require(len(schedule) == len(expected) and {identity(row) for row in schedule} == expected,
                'Completed trials must match the complete registered plan.')
        require(len({row['trial_id'] for row in schedule}) == len(expected), 'Duplicate trial identity.')
        require({row['trial_id']: identity(row) for row in schedule} ==
                {row['trial_id']: identity(row) for row in registration['plan']}, 'Trial IDs changed.')
    output_cases = []
    for case in specs:
        case_id = case['project']['id']
        for relative, sha in registration['original_hashes'][case_id].items():
            require(file_hash(inside(inside(root, case['project']['source']), relative)) == sha,
                    'Original benchmark source changed.')
        baseline = report['baselines'][case_id]
        baseline_counts, _ = verify_tests(baseline['verification'], case)
        require(baseline.get('valid') is True and baseline_counts['targetPassed'] == 0 and
                baseline_counts['regressionPassed'] == baseline_counts['regressionTotal'], 'Invalid failure baseline.')
        selection = registration['selections'][case_id]
        references = {reference['id']: reference for reference in (selection['manual'], selection['system'])}
        require({row['id'] for row in candidates[case_id]} == set(selection['candidate_ids']), 'Candidate set changed.')
        output_cases.append(dict(id=case_id, label=case['project']['label'],
            description={'python-config-overlay': 'CLI、环境和文件逐字段覆盖；保留显式 0，拒绝布尔值与空字符串。',
                         'python-page-window': '负页码换算、完整末页与边界钳制；保留输入及返回列表隔离。'}.get(case_id, case['project']['label']),
            baseline=dict(targetFailed=baseline_counts['targetTotal'], regressionPassed=baseline_counts['regressionPassed']),
            manualReferenceId=selection['manual']['id'], systemReferenceId=selection['system']['id'],
            candidates=[dict(id=row['id'], title=row['title'], score=row['score']) for row in candidates[case_id]],
            references=[dict(id=ref['id'], title=ref['task_summary'], rootCause=ref['root_cause'], solution=ref['solution'],
                             applicability=ref['applicability'], constraints=ref['constraints'], sha256=digest(ref))
                        for ref in references.values()]))
    by_case = {case['project']['id']: case for case in specs}
    trials = []
    for row in rows:
        require(row.get('comparison_valid') is True and row['outcome'] not in ('pending', 'running'),
                'Invalid or unfinished treatment.')
        require(row.get('original_unchanged') is True and row.get('protected_unchanged') is True,
                'Protected files or original source changed.')
        condition, case_id = row['condition'], row['project']
        reference = None if condition == 'none' else registration['selections'][case_id][condition]
        require(row['selected_reference'] == reference, 'Selected reference text changed.')
        ids, hashes = ([reference['id']], [digest(reference)]) if reference else ([], [])
        requests = [event for event in row['actual_requests'] if event['role'] != 'extractor']
        decisions = [event for event in row['audit']['model_requests'] if event.get('phase') == 'decision']
        require(len(requests) == len(decisions), 'Request receipt count disagrees with model audit.')
        require(requests and not row.get('injection_violations') and row.get('reference_received') is bool(reference),
                'Missing or invalid reference injection evidence.')
        for event in requests:
            require(event.get('experience_ids') == ids and event.get('content_sha256') == hashes
                    and event.get('payload_valid') is True, 'Injected reference hash changed.')
        for event in row['audit']['model_requests']:
            if event.get('phase') == 'decision':
                require(event.get('request_experience_ids') == ids and event.get('request_experience_hashes') == hashes,
                        'Model request reference audit disagrees.')
        independent = row['independent_verification']
        counts, test_cases = verify_tests(row['verification'], by_case[case_id], independent['metadata'])
        all_passed = all(test['outcome'] == 'passed' for test in test_cases)
        require((row['outcome'] == 'passed') == (all_passed and independent['success'] is True),
                'Outcome disagrees with independent final tests.')
        changed, patch = trial_patch(row, by_case[case_id], registration['original_hashes'][case_id], root, run_directory)
        trials.append(dict(id=row['trial_id'], caseId=case_id, condition=condition, repetition=row['repetition'],
            outcome=row['outcome'], repairTokens=phase_total(row, 'repair'), extractionTokens=phase_total(row, 'extraction'),
            decisions=row['audit'].get('decision_rounds'), elapsedMs=row.get('elapsed_ms'),
            referenceId=reference['id'] if reference else None, injectedRequests=len(requests) if reference else 0,
            referenceVerified=True, tests=counts, testCases=test_cases, changedFiles=changed, patch=patch,
            checks=dict(originalUnchanged=True, protectedUnchanged=True)))
    snapshot = dict(schemaVersion=1, study=dict(id='experience-transfer-2026-12-01',
        title='旧经验能否帮助修复新 Bug', finishedAt=report['finished_at'], model=report['requested_model'],
        maxDecisions=report['max_steps'], repetitions=repetitions, manualSelector='assistant_proxy',
        independentTasks=len(specs), reportSha256=report_sha256,
        referenceSha256=report['source_reference_sha256'], preregistrationSha256=preregistration_sha256),
        cases=output_cases, trials=trials,
        followup=dict(status='prepared', label='分页缓存反例 · 尚未运行模型', targetFailed=13, regressionPassed=15, plannedTrials=9),
        limitations=[
            '这是已完成的历史实验快照，不是实时运行状态；两个新构造的受控小项目，不代表生产缺陷或 SWE-bench。',
            '18 次重复仅对应 2 个独立 bug。三组均全部成功，存在成功率上限；本轮未测到成功率提升或稳定的修复 token 节省。',
            'manual 由助手按公开合同提前预选，不是独立人类专家盲选；测试是可见的公开合同，不是隐藏测试。',
            '每次最多 10 个决策轮次，不等于相同 token 或费用；服务默认采样，没有可复用的随机种子。',
            '修复与修复后经验提取 token 分列，由提供商请求用量核对；未知值保留为 null。离线训练、通用化和单独连通性检查未计入。',
            '耗时包括经验提取与独立终验，并受模型服务与本机运行影响，不能直接解释为经验的因果收益。',
            '系统使用旧冻结库的 policy.rank_references 排序；候选 score 是词项相关分，不是效果概率或当前完整 checked-rule 检索评估。',
            '参考原文未改写；引用 SHA256 对应实验时完整注入对象的排序 JSON，页面显示其中的标题、根因、方案与适用约束。',
            '原始日志未保留完整模型决策文本或工具到决策轮次映射；引用校验仅证明正确注入，不能证明模型采纳了经验。',
            '历史通用经验经过助手审阅与泛化；后续缓存反例仅有原始失败基线与 9 次待执行计划，不能混入本轮效果。',
        ], sources=[
            dict(title='SWE-Exp · 跨任务修复经验', url='https://arxiv.org/html/2507.23361v2'),
            dict(title='ExpeRepair · 经验驱动程序修复', url='https://arxiv.org/html/2506.10484v1'),
            dict(title='ReasoningBank · 推理经验记忆', url='https://arxiv.org/html/2509.25140v2'),
        ])
    text = json.dumps(snapshot, ensure_ascii=False)
    require(not re.search(r'(?<![A-Za-z])[A-Za-z]:[\\/]|/Users/|/home/|key_fingerprint|api_configuration|sk-[A-Za-z0-9]{12,}', text),
            'Private configuration or machine path detected in public fields.')
    return snapshot


def verify_summary(snapshot, summary):
    """Cross-check the separately published summary against exported row evidence."""
    require(summary.get('independent_tasks') == len(snapshot['cases'])
            and summary.get('trials') == len(snapshot['trials']), 'Summary denominator changed.')
    groups = summary['groups']
    expected = {(case['id'], condition) for case in snapshot['cases'] for condition in CONDITIONS}
    require(len(groups) == len(expected) and {(row['project'], row['condition']) for row in groups} == expected,
            'Summary groups changed.')
    for group in groups:
        rows = [row for row in snapshot['trials'] if row['caseId'] == group['project'] and row['condition'] == group['condition']]
        require(group['runs'] == len(rows) and group['passed'] == sum(row['outcome'] == 'passed' for row in rows),
                'Summary outcome counts disagree.')
        require(group['repair_usage_complete'] == sum(row['repairTokens'] is not None for row in rows),
                'Summary usage coverage disagrees.')
        for source, target, divisor in (('repairTokens', 'mean_repair_tokens', 1),
                ('extractionTokens', 'mean_extraction_tokens', 1), ('decisions', 'mean_decisions', 1),
                ('elapsedMs', 'mean_seconds', 1000)):
            values = [row[source] for row in rows]
            mean = sum(values) / len(values) / divisor if all(value is not None for value in values) else None
            recorded = group[target]
            require(recorded is None if mean is None else type(recorded) in (int, float)
                    and math.isclose(recorded, mean, rel_tol=1e-12), 'Summary means disagree with trial evidence.')


def export_snapshot(report_path, output_path):
    """Read local evidence, verify it, and write a deterministic portable snapshot."""
    sys.path.insert(0, str(ROOT))
    from backend.experience.retrieval_evidence import relevance, terms
    from backend.experience.policy import to_model_reference
    from scripts.v3_references import read_references

    directory = report_path.resolve().parent
    report = json.loads(report_path.read_text(encoding='utf-8'))
    registration_path = directory / 'preregistration.json'
    registration = json.loads(registration_path.read_text(encoding='utf-8'))
    frozen = directory / 'references.db'
    require(file_hash(frozen) == registration['frozen_sha256'] == report['frozen_sha256'], 'Frozen reference library changed.')
    entries, _ = read_references(frozen)
    for selection in registration['selections'].values():
        for condition in ('manual', 'system'):
            reference = selection[condition]
            require(to_model_reference(entries[reference['id']]) == reference, 'Frozen reference text changed.')
    candidates = {case_id: [dict(id=identifier, title=entries[identifier].task_summary,
        score=relevance(entries[identifier], terms(selection['query']))) for identifier in selection['candidate_ids']]
        for case_id, selection in registration['selections'].items()}
    snapshot = build_snapshot(report, registration, root=ROOT, run_directory=directory,
        report_sha256=file_hash(report_path), preregistration_sha256=file_hash(registration_path), candidates=candidates)
    verify_summary(snapshot, json.loads((directory / 'summary.json').read_text(encoding='utf-8')))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return snapshot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report', type=Path)
    parser.add_argument('--output', type=Path, default=ROOT / 'frontend/src/data/transferExperiment.json')
    args = parser.parse_args()
    snapshot = export_snapshot(args.report, args.output)
    print(f"Exported {len(snapshot['trials'])} verified historical trials to {args.output}")


if __name__ == '__main__':
    main()
