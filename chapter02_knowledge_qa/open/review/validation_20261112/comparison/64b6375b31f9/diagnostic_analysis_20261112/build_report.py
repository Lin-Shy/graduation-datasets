"""Publish source-grounded diagnostic report for latest human labels only."""
from pathlib import Path
import hashlib,json,statistics,html
import markdown
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];WORK=ROOT.parents[4]
def read(p):return json.loads(p.read_text('utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def esc(s):return str(s).replace('|','\\|').replace('\n',' ')
def main():
    st=read(HERE/'statistics.json');d=read(HERE.parent/'comparison.json');pack=read(ROOT/'reviewer/packets.json')['samples'];notes=read(HERE/'case_notes.json');audit=read(ROOT/'human_review/transcription_audit.json');rows=d['samples'];names={'gpt_sol':'GPT','deepseek_flash':'DeepSeek','dual_mean':'双裁判均值'}
    assert sorted(n['order'] for n in notes if not n.get('supplementary'))==st['selected_orders']
    text=['# 新版60份人工参考与LLM裁判：差异归因、相关性与原文复核','', '本报告只使用用户最新上传的完整评分表；60份回答、50道题、20个知识组、164个必要点，条件题30份。120条现有裁判评分全部有效。旧版人工评分及其分析不参与任何计算。','',
    '**主要发现：排序相关较高，绝对评分仍整体偏低；剩余K/A分歧不能统一归为“裁判太严”。**人工对实际遗漏内容的覆盖判断、裁判对隐含正确语义的漏计、以及题干/参考答案/A尺度设计均有可核对的实例。以下归因是助手对已有证据的诊断，不是新增专家裁决或替代参考答案。','',
    '本次未修改任何回答、裁判结果、参考答案、评分规则，也未进一步调整新表的K/F/A。只纠正派生列的算术值并规范两个样本ID笔误。第一阶段60份人工参考由领域专家独立逐项评分形成，两批材料分别统计。','',
    '## 1. 数据绑定与过程说明','',
    '最新原表保存在[submitted_scores.txt](../../../human_review/submitted_scores.txt)，可导入原页面的[人工标签JSON](../../../human_review/validation_completed_human_labels.json)采用既有标签格式。第14份Sample按题号/展示位置改为V-4b01978c16b1；第57份改为V-2d12b725face；其余身份、必要点数与条件标记全部对应。164个K、60个F、30个A和30个N/A完整，无Unknown。', '',
    '新表是在助手已提供部分评分差异分析后重新提交的。因此本报告称其为**修订人工参考**，不将其描述为未接触AI分析的独立盲评，也不把两轮参考合并为120份独立人评。该说明记录过程顺序，不推断具体哪一项修订受何种信息影响。', '',
    '原始资料核对使用实验归档corpus中的24个原文件。全部文件SHA256与匿名包登记一致，逐段摘录与原文件行区间一致；60份回答及其已有裁判记录与current索引哈希一致。见[evidence_verification.json](evidence_verification.json)和[manifest.json](manifest.json)。', '',
    'K̄采用逐必要点的精确算术平均。条件题EAS=100(K̄+F+A)/3，非条件题=100(K̄+F)/2。下表是新表的派生列算术修正，**不是重评**：','',
    '| 序号 | 题号 | 用户表EAS | 按K/F/A精确重算 |','|---|---|---:|---:|']
    for row in audit['rows']:
        if row['EAS_display_disagrees']:text.append(f"| {row['order']} | {row['question_id']} | {row['submitted']['EAS_arith']} | {row['recomputed_EAS_arith']:.4f} |")
    text+=['','## 2. 总体误差与相关性','', '| 裁判 | EAS MAE | MAE 95%区间 | 平均偏差AI−人工 | 偏差95%区间 | RMSE |','|---|---:|---|---:|---|---:|']
    for j,name in names.items():
        m=d['comparisons'][j]['EAS_arith'];u=m['uncertainty'];text.append(f"| {name} | {m['mae']:.3f} | [{u['mae_interval'][0]:.3f}, {u['mae_interval'][1]:.3f}] | {m['bias_AI_minus_human']:+.3f} | [{u['bias_interval'][0]:.3f}, {u['bias_interval'][1]:.3f}] | {m['rmse']:.3f} |")
    means={j:statistics.mean(r[j]['EAS_arith'] for r in rows) for j in ['human',*names]}
    text+=['',f"人工平均EAS={means['human']:.3f}，GPT={means['gpt_sol']:.3f}，DeepSeek={means['deepseek_flash']:.3f}，双均值={means['dual_mean']:.3f}。负偏差只表示相对人工更低，不自动表示裁判错误。DeepSeek本组MAE略低于双均值；此处没有检验两者MAE差异，也不据此事后更换正式裁判。",'', '| 配对 | 指标 | n | Pearson r | Spearman ρ | ρ的题目簇95%区间 | CCC |','|---|---|---:|---:|---:|---|---:|']
    for pair,v in st['correlations'].items():
        l,r=pair.split('__');label=('人工' if l=='human' else 'GPT')+'—'+names[r]
        for metric,z in v.items():
            ci=z['question_cluster']['intervals']['spearman'];text.append(f"| {label} | {metric} | {z['n']} | {z['pearson']:.3f} | {z['spearman']:.3f} | [{ci[0]:.3f}, {ci[1]:.3f}] | {z['ccc']:.3f} |")
    text+=['', 'Pearson衡量线性关联，Spearman衡量相对排序（并列值取平均秩），CCC同时惩罚位置与尺度不一致。本轮双均值EAS的ρ=0.942、CCC=0.915，表明排序较一致；仍有9.86分MAE和−7.19分平均偏差，不能只凭相关系数认定绝对评分已等价。K的ρ=0.931、CCC=0.889；A的ρ=0.881、CCC=0.853，A仍比K更难达成绝对一致。', '',
    '两裁判之间的EAS ρ=0.948、CCC=0.955，A CCC=0.900，说明二者相互接近，但可能共有提示与参考答案解释偏差。双裁判互相同意不等于已由外部真值验证正确。','',
    '![相关性与一致性](figures/fig02_correlation_vs_agreement.png)','',
    '### 聚类与区间解释','',
    'EAS误差区间沿用既有comparison.py：按题目ID聚类、2000次bootstrap、种子20261021。新增相关性区间按同一单位聚类、2000次、种子20261112；同时按知识组重采样作敏感性检查。全部统计使用未舍入分数。相同题目两份回答同簇抽取；没有把164个必要点当成164个独立题。不同知识组仍可能共享来源，因此区间只能作小样本诊断。', '',
    '| 人工—双均值 | ρ题目簇95%区间 | ρ知识组簇95%区间 | 知识组数 |','|---|---|---|---:|']
    for m,v in st['correlations']['human__dual_mean'].items():
        q=v['question_cluster']['intervals']['spearman'];g=v['knowledge_group_cluster']['intervals']['spearman'];text.append(f"| {m} | [{q[0]:.3f}, {q[1]:.3f}] | [{g[0]:.3f}, {g[1]:.3f}] | {v['knowledge_group_cluster']['clusters']} |")
    text+=['', '本报告不依赖逐指标p值或某个相关系数阈值宣称验收通过。新表提交前已经看过部分分析，本组也不是外部未见题集，所得数值不能用作新的未污染验收认证。','',
    '## 3. K和A怎样形成总体偏差','',
    '对每个回答，ΔEAS=100×(ΔK+ΔF+条件题ΔA)/d，其中条件题d=3、非条件题d=2。先逐答分解再平均，可得到下表；这只是评分公式的数学分解，不是对谁犯错的因果归因。','',
    '| 裁判 | K贡献（EAS分） | F贡献 | A贡献 | 合计 |','|---|---:|---:|---:|---:|']
    for j,name in names.items():
        c=st['contributions_to_mean_EAS_bias'][j];text.append(f"| {name} | {c['K']:+.3f} | {c['F']:+.3f} | {c['A']:+.3f} | {sum(c.values()):+.3f} |")
    text+=['', '双均值的−7.193分偏差中，K贡献−3.999分，A贡献−2.083分，合计约84.6%；F贡献−1.111分。优先核查K/A有数值依据，但并不意味着所有K/A低分都是裁判问题。', '',
    '![偏差分解与差异分布](figures/fig04_bias_decomposition.png)','',
    'Bland–Altman图横轴为人工与双均值平均分，纵轴为差值。两条外侧虚线为偏差±1.96×样本差值标准差，约[−30.09,15.71]，是描述性一致性界限，不是均值的95%置信区间，也不承诺未来样本的95%覆盖。分数有界、重复题关联与误差分布均限制其解释。','',
    '| 裁判 | K MAE / 偏差 | A MAE / 偏差 | K误差≤0.25 | A误差≤0.25 |','|---|---|---|---:|---:|']
    for j,name in names.items():
        k=d['comparisons'][j]['K'];a=d['comparisons'][j]['A'];text.append(f"| {name} | {k['mae']:.3f} / {k['bias_AI_minus_human']:+.3f} | {a['mae']:.3f} / {a['bias_AI_minus_human']:+.3f} | {k['within_025_rate']:.1%} | {a['within_025_rate']:.1%} |")
    text+=['', 'K分母60，A分母30。新版人工A满分17/30；已不存在人工K=F=0但A=1的记录。不能继续沿用旧版的这一诊断。必要点混淆图按criterion_id逐一对齐，完整数据见statistics.json及comparison.json。','',
    '## 4. 重点案例的证据归因','',
    '主筛选规则：|双均值K−人工K|≥0.25，或条件题|双均值A−人工A|≥0.50，共11份。它是看到分数后的诊断筛选，不是预注册抽样，也不能由此估计全题库人评/裁判错误率。另补充第21、32、37份，用于说明维度不一致、裁判间分歧与正确结论/错误理由。完整原文行号、回答、逐点评分和双方理由见[CASES.md](CASES.md)。','',
    '| 序号 | 题号 | 主问题 | 当前证据支持的判断 |','|---|---|---|---|']
    for n in notes:text.append(f"| {n['order']}{'（补充）' if n.get('supplementary') else ''} | {pack[n['order']-1]['question_id']} | {esc(n['type'])} | {esc(n['assessment'])} |")
    text+=['', '### 人工评分需要复核的实质问题','',
    '第22份K3满分，但答文没有U/U.phaseName；第24份K2满分，但没有Cv(T)幂律；第33份无关坐标片段仍获得K1/K3部分分；第49份实际是“无法确定”，而人工理由把它解释成“正确否定真值误差”；第55份未清楚区分同一颗粒相热能e与涨落能。上述判断可以在答文和原文直接定位，不依赖裁判多数意见。', '',
    '### 裁判存在过度显式化或尺度不稳的案例','',
    '第32份选择后一个最大峰，已经排除题干中的首次小峰，DeepSeek却因缺少额外的否定句给K2=0；第30份没有泛化到所有求解器，却因未主动声明“不应泛化”被扣K2；第48份“开发中、可能不稳定、谨慎使用”应承认是可靠性警告的等义表达。第43份GPT A=0与DeepSeek A=0.5的差距说明对“错误绝对化”与“完全反向”的边界不统一。','',
    '### 评分规则与题干设计的问题','',
    '第18份主要问题是新cmpt参数，参考答案却额外要求旧volume参数名；第55份问为何需要闭合，参考答案却要求七类闭合清单；第6份“调用链相同”未区分结构与实际脚本路径。很多K点捆绑多个细节，却未规定子命题的满足程度如何落到0.25/0.5/0.75。A只有整答级五档和“核心反向=0”，而多子问题中何者是核心尚未事先定义。','',
    '## 5. 改进建议：仅提出，不实施重评','',
    '1. 为每题列出真正被问的命题与可选背景信息；复合K点拆成原子事实，去除逻辑重复项。题干没有问的附加安全建议不应未经说明获得独立同等权重。',
    '2. 增加语义锚例：明确选择正确选项可蕴含排除另一选项；引用式号不等于解释机制；列出变量不等于给出函数依赖；“不知道”不等于给出正确定义。',
    '3. 对条件题用前提—结论表定义A，分别列出正确、部分正确、漏条件、错误绝对化和完全反向。明确同一缺项何时只影响K，何时也影响A，避免无说明重复扣分。',
    '4. K、F、A分别写一句定位依据；每个给分命题链接回答中的表述。高分不能从参考资料替答案补全内容；低分不能仅因没有固定用语。',
    '5. 对第6、18、30、32、43、55份优先做一次独立专家复核。若决定改规则，应形成新版本，并另取未用于此次规则诊断的验证材料；本报告不修改现有标签或正式成绩。',
    '6. 不对全量裁判分数统一加7.19，也不据本组MAE选出“最优裁判”后回写实验。系统性偏差既可能来自尺度，也可能来自参考答案，须先明确研究目标是严格点覆盖还是面向提问的充分性。','',
    '## 6. 图件与复现','',
    '沿用论文实际使用的PrincipiaBlastFoam-DSH/experiments/chapter2/figure_style.py：中文字体、白底、固定类别色、以零为中心的差值色域；输出PDF/SVG/300dpi PNG。本轮5组补充图件已同步论文assets/chapter2/human_validation，原校准图不变。相关矩阵固定[−1,1]，K/A差固定[−1,1]，N/A为灰；混淆图是计数，不是成绩。', '',
    '- [图1：人机EAS/K/A散点](figures/fig01_agreement_scatter.png)（圆大小随重合数量增加）',
    '- [图2：相关性与一致性](figures/fig02_correlation_vs_agreement.png)',
    '- [图3：11份大分歧热力图](figures/fig03_large_disagreements.png)',
    '- [图4：偏差分解与Bland–Altman](figures/fig04_bias_decomposition.png)',
    '- [图5：逐必要点与A混淆矩阵](figures/fig05_ordinal_confusions.png)',
    '', '同名.pdf和.svg在figures目录中；[全部60份逐答统计](ALL_SAMPLES.md)、[相关性完整JSON](statistics.json)、[算术校验](../../../human_review/transcription_audit.json)。运行analyze.py重建统计和图件，build_report.py重建文字与HTML；case_notes.json为本次人工可审阅的助手诊断说明，不是新评分。']
    text.insert(text.index('## 2. 总体误差与相关性')+1, '\n![EAS人工与裁判对比](figures/fig06_eas_human_vs_judge.png)\n\n横轴人工EAS、纵轴裁判EAS；虚线为一致线，阴影为±5分描述性参考带，并非本轮验收门槛。独立图由eas_figure.py生成，提供同名PDF/SVG/PNG。\n')
    (HERE/'REPORT.md').write_text('\n'.join(text)+'\n','utf-8')
    cases=['# 11份重点案例与3份补充案例：原文对照','', '仅诊断，不修改评分。以下评分均来自最新人工表和既有裁判。原文链接指向经哈希核验的归档文件，行号为其真实文本行号。','']
    for n in notes:
        i=n['order'];p=pack[i-1];r=rows[i-1];cases += [f"## 第{i}份 · {p['sample_id']} · {p['question_id']}",'',f"**问题：** {p['question']}",'','**实际回答（未改写）：**','',p['answer'],'','| 必要点 | 原参考答案命题 | 人工 | GPT | DeepSeek |','|---|---|---:|---:|---:|']
        rec={j:{q['criterion_id']:q['score'] for q in r['records'][j]['points']} for j in ('human','gpt_sol','deepseek_flash')}
        for c in p['criteria']:cases.append(f"| {c['criterion_id']} | {esc(c['claim'])} | {rec['human'][c['criterion_id']]} | {rec['gpt_sol'][c['criterion_id']]} | {rec['deepseek_flash'][c['criterion_id']]} |")
        cases += ['',f"A：人工={r['human']['A']}，GPT={r['gpt_sol']['A']}，DeepSeek={r['deepseek_flash']['A']}。",'',f"**归因：** {n['type']}；证据把握：{n['confidence']}。",'',n['assessment'],'', '**人工侧：** '+n['human_issue'],'','**裁判侧：** '+n['judge_issue'],'','**规则侧：** '+n['rule_issue'],'','**原文核查：** '+n['evidence'],'']
        for s in p['sources']:
            path=WORK/'graduation-experiment-results/chapter2_retrieval/data/resources/corpus'/s['path'];cases.append(f"- [{s['path']}:{s['line_start']}–{s['line_end']}]({path.as_posix()}:{s['line_start']})（{s['evidence_id']}）")
        for j in ('human','gpt_sol','deepseek_flash'):
            rr=r['records'][j];cases+=['',f'**{j}原始理由：**',rr.get('reason','') or '整答备注为空（不是零分依据）。']
            for q in rr['points']:
                if q.get('reason'):cases.append('- '+q['criterion_id']+'：'+q['reason'])
        cases.append('')
    (HERE/'CASES.md').write_text('\n'.join(cases)+'\n','utf-8')
    table=['# 全部60份：当前人工与裁判原始指标','', '| # | 题号 | 人工EAS | GPT | DS | 双均值 | ΔK双均值 | ΔA双均值 |','|---|---|---:|---:|---:|---:|---:|---:|']
    for i,r in enumerate(rows,1):
        a=f"{r['dual_mean']['A']-r['human']['A']:+.4f}" if r['conditional'] else 'N/A';table.append(f"| {i} | {r['question_id']} | {r['human']['EAS_arith']:.4f} | {r['gpt_sol']['EAS_arith']:.4f} | {r['deepseek_flash']['EAS_arith']:.4f} | {r['dual_mean']['EAS_arith']:.4f} | {r['dual_mean']['K']-r['human']['K']:+.4f} | {a} |")
    (HERE/'ALL_SAMPLES.md').write_text('\n'.join(table)+'\n','utf-8')
    for name in ('REPORT','CASES','ALL_SAMPLES'):
        body=markdown.markdown((HERE/(name+'.md')).read_text('utf-8'),extensions=['tables','fenced_code']);body=body.replace('href="CASES.md"','href="CASES.html"').replace('href="ALL_SAMPLES.md"','href="ALL_SAMPLES.html"')
        (HERE/(name+'.html')).write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>修订人工评分分析</title><style>body{font:16px/1.75 "Microsoft YaHei",sans-serif;max-width:1180px;margin:40px auto;padding:0 24px;color:#192b3b}table{border-collapse:collapse;width:100%;font-size:14px}td,th{border:1px solid #ccd5df;padding:7px}th{background:#edf3f7}img{max-width:100%;height:auto}h2{margin-top:2.5em;border-bottom:1px solid #ccd5df}a{color:#12679b}pre{white-space:pre-wrap}</style><nav><a href="REPORT.html">分析报告</a> · <a href="CASES.html">逐例原文对照</a> · <a href="ALL_SAMPLES.html">全部60份</a></nav>'+body+'</html>','utf-8')
    manifest=read(HERE/'manifest.json');assert all(sha(WORK/p)==h for p,h in manifest['inputs'].items());manifest['script_sha256']=sha(HERE/'analyze.py');manifest['report_script_sha256']=sha(Path(__file__));manifest['case_notes_sha256']=sha(HERE/'case_notes.json');manifest['outputs']={p.relative_to(HERE).as_posix():sha(p) for p in HERE.rglob('*') if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts};manifest['visual_review']='Six PNG figures checked; PDF/SVG output via existing thesis style; no missing-glyph warnings';write=HERE/'manifest.json';write.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n','utf-8')
    print('Report, 14 case reviews, 60-row appendix and HTML published; protected input hashes unchanged')
if __name__=='__main__':main()
