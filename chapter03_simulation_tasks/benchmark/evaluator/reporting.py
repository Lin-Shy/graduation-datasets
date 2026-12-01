from __future__ import annotations
import csv
from collections import Counter
from .task_loader import ROOT,tasks,dump,load,safe_path
from .split_audit import audit_splits
from .source_audit import audit_sources
from .scoring import reference_gate


def report(root=ROOT):
    items=tasks(root);split=audit_splits(root);sources=audit_sources(root)
    gates={t['id']:reference_gate(t,root) for t in items}
    counts=Counter(t['status'] for t in items)
    milestones={k:sum(bool(t.get('construction_progress',{}).get(k)) for t in items)
                for k in ('source_verified','contract_frozen','gold_generated','scientific_review_ready','gold_validated')}
    validated=sum(t['reference']['gold_status']=='reference_validated' for t in items)
    experimental=sum(not gates[t['id']] and bool(load(safe_path(root,t['reference']['gold_manifest'])).get('experiments')) for t in items)
    status={'planned':len(items),'registered':len(items),'ready':sum(not e for e in gates.values()),
            **milestones,'blocked':counts.get('blocked',0),'status_counts':dict(counts),
            'gold_reference_validated':validated,'coverage_ready':sum(not e for e in gates.values())/len(items),
            'gold_coverage':validated/len(items),'experimental_comparison_coverage':experimental/len(items),
            'official_release':False,'split_audit':split,'source_audit':sources,
            'readiness_diagnostics':gates,'results':'construction only; no agent evaluations or success rates',
            'count_policy':'Milestones are cumulative evidence; blocked is an exclusive task state. Generated is not validated.'}
    dump(root/'splits/split_audit.json',split);dump(root/'docs/benchmark_status.json',status)
    docs=root/'docs';docs.mkdir(exist_ok=True)
    columns=['id','level','split','parent_case_id','source_family_id','scenario_tags','change_dimensions',
             'scorable_quantities','reference_types','gold_status','experimental_available_form','status']
    with (docs/'coverage_matrix.csv').open('w',encoding='utf-8-sig',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=columns);writer.writeheader()
        for t in items:
            row={k:t.get(k) for k in columns}
            form=t['reference']['experimental_available_form']
            row.update(gold_status=t['reference']['gold_status'],experimental_available_form=form)
            row['reference_types']=[t['reference']['gold_status'],form]
            writer.writerow({k:';'.join(v) if isinstance(v,list) else v for k,v in row.items()})
    lines=['# 30 题总表','','自动生成：`python -m evaluator.cli report`。',
           '构建里程碑与正式 ready 分开记录；未发布任务不用于模型成绩。','',
           '| ID | 类别 | Split | 来源 | Gold | 实验资料 | 状态 |','|---|---|---|---|---|---|---|']
    for t in items:
        lines.append(f"| [{t['id']}](../tasks/{t['id']}/task.yaml) | {t['level']} | {t['split']} | {', '.join(t['source_refs'])} | {t['reference']['gold_status']} | {t['reference']['experimental_available_form']} | {t['status']} |")
    (docs/'task_catalog.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    (docs/'benchmark_status.md').write_text(f'''# Benchmark 构建状态

登记 {len(items)}/30；Basic 20、Advanced 10；Dev 6、Test 24。
ready **{status['ready']}**；blocked **{status['blocked']}**；已生成候选 Gold **{milestones['gold_generated']}**；validated Gold **{validated}**。
完整验收契约冻结 **{milestones['contract_frozen']}**；物理输入冻结与完整阈值冻结分开记录。

划分与来源族审计：{split['passed']}；映射 SHA256：`{split['mapping_sha256']}`。
没有 Agent 运行或模型成绩。逐题已解决事项、真实运行证据和剩余缺口由
[续建进度](construction_progress.md)及[机器记录](construction_progress.json)给出。

生成候选 Gold 仅表示任务匹配的真实完整求解和基础工程检查通过。
敏感性、重复性、人工科学复核、阈值与任务运行隔离未满足时不得 ready。
''',encoding='utf8')
    lines=['# 未完成事项','','本文件根据当前任务资产生成；不把缺少 Benchmark 资产计为 Agent 失败。','',
           '| Task ID | 具体缺口 | 已有证据与解除条件 |','|---|---|---|']
    for t in items:
        p=t.get('construction_progress',{})
        evidence=', '.join('`'+r['path']+'`' for r in p.get('evidence',[])) or '`'+t['private_contract']+'`'
        lines.append('| '+t['id']+' | '+'；'.join(t['unresolved']).replace('|','/')+' | '+evidence+'；补齐缺口对应的运行、来源或人工审核记录 |')
    lines+=['','真实运行可能仍在远端推进；本地状态只认已导出并通过哈希检查的完整记录。',
            '查看 `references/runs/*/export-progress.json` 获取最近同步时刻的运行进度。',
            '未解决问题分别涉及资料、数值计算/分辨率、评测适配、隔离策略及人工科学复核。']
    (docs/'outstanding_issues.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    return status
