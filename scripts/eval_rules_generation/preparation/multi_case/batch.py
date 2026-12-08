"""Explicit 14-case preparation inventory and aligned handoff generation."""
import argparse
from pathlib import Path
from .run import ROOT, build_evidence, build_binding, build_acquisition, wrappers
from .checks import check
from ..policy import read_json, save_json
from ..compiler import digest

CASE_ORDER = ['116','153','141','120','142','159','115','190','105','109','070','135','137','149']
HERE = Path(__file__).resolve().parent


def write_if_absent(path, content, *, encoding='utf-8'):
    """Keep case-authored handoff notes when refreshing the batch index."""
    if not path.exists():
        path.write_text(content, encoding=encoding)


def write_case_notes(case, directory):
    design = read_json(directory/'case_declarations.json')
    plan = read_json(directory/'acquisition_plan.json')
    for stage in ('preparation','gt_binding','acquisition_plan'):
        write_if_absent(directory/('test_'+stage+'.py'),
            '"""Check saved source-bound preparation artifacts; does not judge a page."""\n'
            'from pathlib import Path\nimport sys\n'
            'sys.path.insert(0,str(Path(__file__).resolve().parents[4]))\n'
            'from scripts.eval_rules_generation.preparation.multi_case.checks import case_entry\n'
            'if __name__ == "__main__":case_entry(__file__,"'+stage+'")\n',encoding='utf-8')
    write_if_absent(directory/'README.md',
        '# '+case.name+' 评测准备\n\n'
        '本目录复用004截止A–D的准备流程：固定公共环境 → 逐Evidence显式声明 → GT锚点/参考特征/目标描述 → 采样计划和GT采证演练。\n\n'
        '原始input、GT及已核对初稿不改。规则来源为 `'+design['manual_rules_path']+'`。'
        '每项Mandatory Evidence完整保留，人工编写的可执行原子与完整原文Judge路线并存；没有按句号切分条件。'
        'GT观察值与选择器只作为身份参考，不新增期望、容差或模型实现要求。\n\n'
        '共享代码在 `scripts/eval_rules_generation/preparation/multi_case/`，本例专属声明为 `case_declarations.json`。'
        '文件名与004对齐；三个build入口生成编译、绑定及采样产物，三个test入口只检查相应保存产物。\n\n'
        '执行入口：项目虚拟环境运行 `python -B -m scripts.eval_rules_generation.preparation.multi_case.run '
        '--case cases/'+case.name+' --stage ab|c|d|rehearse`。rehearse只接受GT，拒绝覆盖已有诊断；新演练可用 `--out` 指定案例内新目录。\n\n'
        '评测准备与运行判分分开：本轮没有模型定位运行器、完整谓词/Gate执行器、API调用、人机一致性证明或正式分。'
        '旧公式和DEC-029保留；缺证据或评测器问题仍为UNRESOLVED。实际诊断见 `gt_acquisition_diagnostic/acquisition_check.json`，'
        'CAPTURE_COMPLETED仅代表声明状态关联齐全，视觉/时序充分性为NOT_JUDGED。\n',encoding='utf-8')
    gaps = plan['sampling'].get('sampling_gaps',[])
    write_if_absent(directory/'ACQUISITION.md',
        '# 独立采证交接\n\n'
        '逻辑目标和组成员先由运行侧定位并提供经过程序验证的 `resolved-probes/1.0` 证书。正式模型定位须综合候选枚举、'
        'GT软特征匹配、语义/属性/关系回退及可选API协助；不得直接复用本目录GT选择器，也不得按正确值筛选目标。'
        '本轮GT演练用GT_DIRECT_REFERENCE，接口明确禁止将它当正式模型定位。\n\n'
        '采证器按 `acquisition_plan.json` 独立观察真实浏览器动作：记录目标/成员/阶段、原始几何/文本/样式/控制状态、'
        '视口和目标上下文图、实际动作/时间、采集错误及来源。静态参考仅暂停document-time动画；动态演练不改checked/seek或CSS。'
        'scrollTo位置探测与实际wheel/拖拽分开，输入无可观察响应保留未决；通用动作只支持声明的有限模式。\n\n'
        '交付 `independent-evidence-packet/1.0`：`evidence_packet.json`、`assets/`、`acquisition_check.json`，'
        '`judge_input_example.json`展示单Evidence API交接而不调用API。执行器必须核对来源、定位证书、组/分支/阶段覆盖和充分性，'
        '再执行谓词或调用Judge；随后按Requirement聚合及Gate归因去重。证据包没有判定结果，正式分为空。\n\n'
        f"当前计划：{plan['coverage']['requirements']}条Requirement、{plan['coverage']['conditions']}项Evidence、"
        f"{plan['coverage']['scenarios']}个场景。完整原check见 `compiled_eval_rules.json`；有限路径与风险见声明、sampling和以下明确缺口。\n\n"
        + '\n'.join('- '+str(g.get('id'))+': '+str(g.get('reason',g.get('required_resolution',''))) for g in gaps)
        + '\n\n自然时序、全代/全格解码、连续轨迹和动作适配的缺口不得用状态标签、样本数量、GT源码或最终截图代替。'
          '大组与长时序证据的分批Judge调度、当前可见数字解码和完整语义覆盖核对仍需运行侧实现；'
          '单Evidence交接示例不代表完整API运行能力。当前不宣称可正式自动评分。\n',encoding='utf-8')
    diagnostic = directory/'gt_acquisition_diagnostic/acquisition_check.json'
    if diagnostic.exists():
        blocked = read_json(diagnostic).get('blocked_environment_evidence', [])
        if blocked:
            note = ('\n当前环境限制：'+', '.join(blocked)+'由明确评测器侧因素阻断，保留UNRESOLVED，'
                    '不得根据本包的缺失外观或无拖动响应判模型FAIL。详见 '
                    '`gt_acquisition_diagnostic/collection_environment_review.json` 与 '
                    '`gt_acquisition_diagnostic/environment_handoff_check.json`；原包未改，受影响Judge交接状态为 '
                    '`BLOCKED_EVALUATOR_ENVIRONMENT`。\n')
            for name in ['README.md','ACQUISITION.md']:
                note_path=directory/name
                if note not in note_path.read_text(encoding='utf-8'):
                    with note_path.open('a',encoding='utf-8') as stream:stream.write(note)


def inventory():
    rows=[]
    for case_id in CASE_ORDER:
        case=next((ROOT/'cases').glob('case-'+case_id+'-*'))
        directory=case/'evaluation_preparation/v1'
        if not (directory/'case_declarations.json').exists():
            directory.mkdir(parents=True,exist_ok=True)
            row={'case_id':case.name,'status':'WAITING_SOURCE_AND_NOTICE','reason':'初版规则仍在生成；按用户2026-09-29指示收到通知后才启动',
                 'start_authorization':'WAIT_FOR_USER_NOTICE',
                 'available_sources':['input.json','ground_truth.html'],'formal_final_score':None}
            save_json(directory/'preparation_check.json',row)
            (directory/'README.md').write_text('# '+case.name+' 准备等待\n\n本批尚未接收已核对的manual_v1初版规则。'
                'input和GT存在，但不据GT生成要求、不拿历史根目录规则替代。用户已说明本例规则仍在生成，'
                '前11例完成后等待，收到用户通知后再按与004一致的A–D流程建立同名产物；文件出现不自动启动。\n',encoding='utf-8')
            rows.append(row);continue
        checks={stage:check(directory,stage)['status'] for stage in ('preparation','gt_binding','acquisition_plan')}
        plan=read_json(directory/'acquisition_plan.json')
        diagnostic=directory/'gt_acquisition_diagnostic/acquisition_check.json'
        acquisition=read_json(diagnostic) if diagnostic.exists() else {'status':'IN_PROGRESS'}
        review=directory/'gt_acquisition_diagnostic/gt_acquisition_review.json'
        if review.exists():
            acquisition={**acquisition,'review_path':str(review.relative_to(ROOT)).replace('\\','/'),
                         'review_sha256':digest(review)}
        row={'case_id':case.name,'status':'A_D_DECLARED','checks':checks,'coverage':plan['coverage'],
             'GT_acquisition':acquisition,
             'formal_final_score':None}
        write_case_notes(case,directory)
        rows.append(row)
    summary={'task':'SCORE-013','case_order':CASE_ORDER,'cases':rows,
             'scope':'004 A–D preparation only; independent from later Astra runtime implementation',
             'sources_modified':False,'API_called':False,'model_output_read':False,
             'formal_evaluation_ready':False,'formal_final_score':None}
    save_json(HERE/'batch_preparation_check.json',summary)
    return summary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build',action='store_true',help='Rebuild authored A-D only; no GT rehearsal')
    args=parser.parse_args()
    if args.build:
        for i in CASE_ORDER:
            case=next((ROOT/'cases').glob('case-'+i+'-*'));d=case/'evaluation_preparation/v1'
            if not (d/'case_declarations.json').exists():continue
            wrappers(d);build_evidence(d)
            if build_binding(d)['status']!='PASS':raise ValueError('GT binding incomplete: '+case.name)
            build_acquisition(d)
    summary=inventory()
    print(__import__('json').dumps([{'case':r['case_id'],'status':r['status'],'GT':r.get('GT_acquisition',{}).get('status')} for r in summary['cases']],ensure_ascii=False))


if __name__=='__main__':main()
