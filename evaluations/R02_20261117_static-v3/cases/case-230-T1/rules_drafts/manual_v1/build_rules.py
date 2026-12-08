"""Build eval_rules.json and review.md listing for case-230 manual_v1 from one table.
Run (repo root): python cases/case-230-T1/rules_drafts/manual_v1/build_rules.py cases/case-230-T1
"""
import hashlib, json, sys
from pathlib import Path

CASE = Path(sys.argv[1])
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR, LC = 'functional_requirements', 'layout_constraints'

AW = {'wide': '桌面宽屏 1280×900 稳定状态（字体就绪后）；页面静止，只采初始画面；附标题区域放大截图。'}
LETTERS = '五个字母 G、L、E、N、N'

R = []


def req(rid, desc, target):
    R.append({'id': rid, 'dimension': 'static', 'type': 'element', 'description': desc, 'target': target,
              'source_fields': [], 'mandatory_evidence': []})


def ev(quote, check, kind, objs, field=LC, target=None, source='input', extra=None, quotes=None):
    """quotes: optional extra [(field, quote)] when the same fact is stated in two input fields (merged, scored once)."""
    r = R[-1]
    fields = [field] if source == 'input' else []
    e = {'id': f"C{len(r['mandatory_evidence']) + 1}", 'mandatory': True, 'source': source,
         'source_fields': fields, 'source_quote': quote,
         'target': target or (objs[0] if len(objs) == 1 else r['target']),
         'applies_when': AW['wide'], 'check': check, 'kind': kind, 'viewport': 'wide',
         'required_objects': objs, 'sample_viewports': ['wide']}
    if quotes:
        e['merged_quotes'] = [{'field': f, 'quote': q} for f, q in quotes]
        e['merge_reason'] = '同一事实在 functional_requirements 与 layout_constraints 各说一次，合为一条，只扣一次。'
        for f, _ in quotes:
            if f not in e['source_fields']:
                e['source_fields'].append(f)
    if extra:
        e.update(extra)
    for f in e['source_fields']:
        if f not in r['source_fields']:
            r['source_fields'].append(f)
    r['mandatory_evidence'].append(e)


# SR-01 ------------------------------------------------------------
req('SR-01', '页面与标题内容', 'page')
ev('背景为纯白色', '页面背景在截图中为纯白色（标题效果以外的区域全部是白色，没有其他底色、渐变、纹理或边框）；判渲染结果，不看 CSS 是否显式声明。', 'screenshot_visual', ['page'])
ev('标题文字为“GLENN”（五个大写字母）', '主标题的文字依次为 G、L、E、N、N 五个字母，页面上显示为大写（字母之间的空白、拆分成多个元素都不计；不能缺字母、多字母或换顺序）。叠层用的重复字母（伪元素、阴影副本等）不算多出的文字。', 'dom_text', ['logo'], FR)
ev('页面只有一个主标题', '页面上只有这一个标题，没有第二个标题或其他可见文字内容（叠层用的重复字母不算）。', 'dom_text', ['page', 'logo'], FR)

# SR-02 ------------------------------------------------------------
req('SR-02', '标题排版与字体', 'logo')
ev('标题的五个字母在一行内', f'{LETTERS}在同一行，不换行。', 'geometry', ['logo'])
ev('水平居中排列', '五个字母作为一个整体在视口内水平居中：左右两侧留白基本相等，看不出明显偏向一侧。', 'geometry', ['logo'])
ev('字母之间有普通的词间距', '相邻字母之间都留有清楚可见的间隔，字母主体彼此不相连、不重叠（叠层偏移露出的蓝边和阴影不算相连），也没有拉开到松散得不像一个词。', 'geometry_and_visual', ['logo'])
ev('标题上方留有明显的空白', '标题上方与视口顶端之间有明显的空白，标题不贴近页面顶部。', 'geometry', ['logo'])
ev('字母为超大号', '字母为超大号：明显大于常规页面标题，是页面的视觉主体。', 'geometry_and_visual', ['logo'])
ev('粗体', '字母为粗体，笔画明显粗于常规字重。', 'font_rendering', ['logo'])
ev('无衬线字体', '字母实际渲染为无衬线字体（以截图字形判断：笔画末端没有衬线）。', 'font_rendering', ['logo'])

# SR-03 ------------------------------------------------------------
req('SR-03', '三层叠字结构', 'layers')
ev('最上层是白色纸片字母', f'{LETTERS}每个都有一层白色（或近白）的同形字母，位于最上层，盖住下面的蓝色字母（只有错开的部分露出蓝色）。', 'screenshot_visual', ['logo', 'layer.paper'], FR, target='layer.paper')
ev('其下是一个蓝色的同形字母', f'{LETTERS}每个都在白色纸片下面有一个蓝色的同形字母（字形与白色纸片相同，不是色块、描边或别的图形），在白色纸片周围部分露出。', 'screenshot_visual', ['logo', 'layer.blue'], FR, target='layer.blue')
ev('最下层是一层柔和的灰色阴影', f'{LETTERS}每个在最下层都有一层柔和的灰色阴影：边缘模糊、颜色浅，位于蓝色字母下方，在蓝边下方投出一圈模糊暗影；不是实心的灰色字形或生硬的描边。', 'screenshot_visual', ['logo', 'layer.shadow'], FR, target='layer.shadow',
   quotes=[(LC, '灰色阴影在蓝边下方投出一圈柔和的模糊暗影')])

# SR-04 ------------------------------------------------------------
req('SR-04', '白色纸片字母', 'layer.paper')
ev('白色纸片字母与背景几乎同色', '白色纸片字母的颜色与白色背景几乎相同（白到极浅灰），字母轮廓主要靠露出的蓝边和柔影来辨认；不是明显的灰色或其他颜色。', 'screenshot_visual', ['layer.paper'])
ev('带极浅的从白到浅灰的横向渐变', '白色纸片字母内部有可以看出的横向（左右方向）明暗渐变；渐变很淡，不出现明显的灰色块或其他颜色。纸片整体的深浅由 SR-04.C1 判，本条只判有没有横向渐变。', 'screenshot_visual', ['layer.paper'])
ev('（右侧略灰）', '渐变方向为左侧较白、右侧略灰。看不出横向渐变时本条同样 FAIL（DEC-029 上下游均判）。', 'screenshot_visual', ['layer.paper'])
ev('边缘有一圈很淡的灰色柔影', '白色纸片字母的边缘有一圈很淡的灰色柔影，使纸片轮廓在白底上可以辨认；柔影很淡、边缘虚化，不是实线描边。', 'screenshot_visual', ['layer.paper'])
ev('它相对蓝色字母以左侧为轴适当抬起离开纸面，使字母呈现出立体感', '白色纸片字母以左侧为轴抬起离开纸面：左侧与蓝色字母基本贴合，越往右纸片离开蓝色字母越多（错开或露出的蓝色越往右越宽），字母呈现出立体感；抬起程度适当，纸片仍大致盖在蓝色字母上，字母可辨认。只是整体平移错开（左右错开量相同）、以其他边为轴、或看不出抬起和立体感为 FAIL。“立体感”是抬起的效果，不单独判。', 'screenshot_visual', ['layer.paper', 'layer.blue'])

# SR-05 ------------------------------------------------------------
req('SR-05', '露出的蓝边', 'layer.blue')
IMPLICIT = {'implicit_note': '白色纸片的右边和下边包括字母内侧的边缘：input 没有明说，属隐含要求，需要模型推理实现（用户 2026-12-01 确认保留）。'}
ev('蓝色从白色纸片右边……露出', '字母外轮廓的右边露出蓝色，且明显宽于左边露出的蓝色（左边基本不露）；四周等宽的细描边不算从右边露出。', 'screenshot_visual', ['layer.blue', 'layer.paper'])
ev('蓝色从白色纸片……下边露出', '字母外轮廓的下边露出蓝色，且明显宽于上边露出的蓝色（上边基本不露）；四周等宽的细描边不算从下边露出。', 'screenshot_visual', ['layer.blue', 'layer.paper'])
ev('蓝色从白色纸片右边……露出', '字母内侧边缘（字母内部空白处的笔画边缘，如 L 竖笔右侧、E 竖笔右侧、G 开口处、N 斜笔旁）的右边同样露出蓝色。', 'screenshot_visual', ['layer.blue', 'layer.paper'], extra=IMPLICIT)
ev('蓝色从白色纸片……下边露出', '字母内侧边缘（如 E 各横笔下沿、G 横笔下沿、N 斜笔下侧）的下边同样露出蓝色。', 'screenshot_visual', ['layer.blue', 'layer.paper'], extra=IMPLICIT)
ev('被阴影压暗，整体呈偏深的钢蓝色', '露出的蓝色整体为偏深的钢蓝色（蓝色系、偏暗、略带灰），不是整片明亮的天蓝色，也不是其他色系；不指定色号。', 'screenshot_visual', ['layer.blue'])
ev('只在靠上的少数位置较亮、接近天蓝色', '露出的蓝边有明暗变化：靠上的少数位置明显比其余部分亮、接近天蓝色。整片蓝边都是明亮天蓝时，本条记 0，归 SR-05.C5。', 'screenshot_visual', ['layer.blue'])

# SR-06 ------------------------------------------------------------
req('SR-06', '五个字母效果一致', 'logo')
ev('五个字母的效果完全一致', '五个字母的叠层效果一致：纸片抬起的方向和程度、蓝边露出的方位和宽窄比例、蓝色明暗、阴影的模糊程度都相同（只因字形不同造成的差别不计）。只判字母之间的差别；某个字母缺层或某项属性不符，由 SR-03—SR-05 对应条件判，本条不再扣。', 'screenshot_visual', ['logo', 'layer.paper', 'layer.blue', 'layer.shadow'])

# SR-07 common sense -----------------------------------------------
req('SR-07', '标志完整显示（常识）', 'logo')
ev('（常识，DEC-037）标志完整显示在视口内', '五个字母连同叠层效果都完整显示在视口宽度内，没有被视口边缘裁掉，也不需要横向滚动才能看全。', 'geometry', ['logo'], source='common_sense',
   extra={'common_sense_reason': 'input 要求的标题应有的基本可用性：超大号字母容易超出视口；只要求所给五个字母完整可见，不引入新内容或样式数值。',
          'review_status': 'Agent 起草（DEC-037），待用户审核'})

# ---------------------------------------------------------------- checks
problems = []
for r in R:
    for e in r['mandatory_evidence']:
        if e['source'] == 'input':
            pairs = [(e['source_fields'][0], e['source_quote'])] + [(m['field'], m['quote']) for m in e.get('merged_quotes', [])]
            for f, q in pairs:
                if any(part not in inp[f] for part in q.split('……') if part):
                    problems.append(f"{r['id']}.{e['id']} quote not in {f}: {q}")
assert not problems, problems

OWNER = {'logo': 'SR-01.C2', 'layer.paper': 'SR-03.C1', 'layer.blue': 'SR-03.C2', 'layer.shadow': 'SR-03.C3'}
prereq = {}
for r in R:
    for e in r['mandatory_evidence']:
        eid = f"{r['id']}.{e['id']}"
        for o in e['required_objects']:
            up = OWNER.get(o)
            if up and up != eid:
                prereq.setdefault((up, o), []).append(eid)
prerequisites = [{'upstream': up, 'object': o, 'viewport': 'wide', 'downstream': sorted(set(ds)),
                  'when': '仅当该对象本体被确认缺失并实际阻断下游事实（如没有白色纸片层，纸片的颜色、渐变、翘起都无从谈起）；颜色错、偏移方向错本身不阻断其他条件。'}
                 for (up, o), ds in sorted(prereq.items())]

n = sum(len(r['mandatory_evidence']) for r in R)
rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-230',
    'tier': 'T1',
    'rule_status': 'USER_CONFIRMED_FROZEN',
    'freeze': {'confirmed_by': 'user', 'confirmed_on': '2026-11-24', 'draft_written_utc': '2026-11-24T16:31:59Z',
               'draft_sha256': 'b9632ea5fc2d4b700cc5b456756bbe5dd0b8de6b64174ca2c91de0b76b06fe7a',
               'change_at_freeze': 'Only rule_status and this freeze block; every Evidence text identical to the draft.',
               'chronology': 'Rules drafted and confirmed without any model output; rules never enter the generation prompt.',
               'revisions': [{'date': '2026-11-24', 'by': 'user instruction, applied by Claude',
                              'after_outputs': True,
                              'change': 'SR-04.C2（渐变，含右侧略灰）拆为 SR-04.C2 渐变、SR-04.C3 右侧略灰；原 C3、C4 顺延为 C4、C5。SR-05.C1（右下露蓝，含内侧）拆为外侧右、外侧下、内侧右、内侧下 4 条（C1—C4）；原 C2、C3 顺延为 C5、C6。共 26 条。',
                              'note': '用户看过三份输出后指示的拆分，按用户决定执行并留痕；条件含义与冻结版一致（原 C1 的“左、上基本不露”并入外侧右、下两条的对比要求）。拆分后的新条件没有流水线判定，由 Agent 按实测判定。'},
                             {'date': '2026-12-01', 'by': 'user（input 修订与规则方案确认），applied by Claude', 'after_outputs': False,
                              'change': 'input 修订后同步：SR-04.C5 改为“以左侧为轴适当抬起离开纸面，使字母呈现出立体感”；SR-05.C1—C4 保留（内侧两条注明为隐含要求），引文改为“蓝色从白色纸片右边和下边露出”；SR-05.C5 引文改为“被阴影压暗，整体呈偏深的钢蓝色”；SR-06 “翘起”改“抬起”；新增 score_modules（M1 2 分 / M2 8 分）、单一总分 D、连续扣分由 Judge 同步给出；SR-04.C1—C3 改为程序优先判定（测不准交给 Judge）。共 26 条，编号不变。',
                              'note': '在 2026-12-01 新一轮三份输出生成之前写定；新输出在规则与发布包冻结后才打开。'}]},
    'input_sha256': hashlib.sha256(INPUT.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'note': '用户 2026-12-01 修订的版本（纸片姿态改为“以左侧为轴适当抬起离开纸面，使字母呈现出立体感”；露蓝句改为“蓝色从白色纸片右边和下边露出，被阴影压暗……”，删去“（字母内侧的边缘也一样）”）。'},
    'output_contract_ref': 'scripts/eval_rules_generation/preparation/output_contract_v2.json',
    'scoring_policy_ref': 'scripts/eval_rules_generation/preparation/evaluation_policy_v2.json#/scoring_policy',
    'source_policy': {
        'requirements': 'input.json 加一条明确标注的 DEC-037 常识条件（SR-07）；business_background 只提供背景，不单独出题。',
        'gt': 'ground_truth.html 只用于核对各条件可被满足，不作为新增要求的来源；GT 的 128px 字号、#32A8E0、skew 角度、偏移像素、Helvetica 字体名、窄屏换行错位都不出题。',
        'model_outputs': '起草时没有任何模型输出。',
    },
    'render_baseline': {
        'status': 'NOT_FROZEN',
        'states': ['desktop_wide'],
        'viewports': {'wide': {'width': 1280, 'height': 900},
                      'note': 'input 只面向桌面宽屏，单视口采证。另截标题区域放大图供 Judge 判断蓝边、柔影和渐变（效果只有几个像素宽）。'},
        'resources': 'JS 启用，外部字体与图片按 v2 契约允许。记录字体就绪；评测环境或采证失败一律 UNRESOLVED。',
    },
    'measure_policy': {
        'qualitative': '颜色只按颜色名判色系，不指定色号；“超大号”“明显的空白”“适当抬起”“很淡”“极浅”按截图中清楚可辨的差别判断，不引入数值阈值。',
        'coverage': 'input 用一句话统一规定五个字母（“每个字母”“五个字母的效果完全一致”），每个属性写一条，覆盖全部五个字母，不按字母拆成五条；任一字母不满足即 FAIL，严重度按受影响的字母数和程度判（五个字母是并列成员，DEC-053：只判一次、定一档，出错字母数决定档内取值）。字母之间的差别只由 SR-06 判。',
        'implementation_neutral': '三层可以用伪元素、重复元素、text-shadow、SVG 等任何手段实现，只判画面结果。',
        'runtime_status': 'Semantic draft only; selectors, bindings and the executable collection plan are produced in the later preparation stage.',
    },
    'quality_gate': [
        {'id': 'G1', 'description': 'HTML forms a valid evaluable DOM; parser/environment failure alone is not model fatal failure.', 'source': 'project_output_contract'},
        {'id': 'G2', 'description': 'JS is allowed by the shared v2 policy; no blanket script/event-attribute violation. Only explicit case prohibitions may restrict it.', 'source': 'project_output_contract'},
        {'id': 'G3', 'description': 'External fonts, font stylesheets, images and ordinary navigation links are allowed; do not apply DEC-028 legacy font ban. Resource availability is checked separately.', 'source': 'project_output_contract'},
        {'id': 'G4', 'description': 'One complete HTML; page CSS embedded in head/style or HTML style attributes; font-loading stylesheets allowed; required JS embedded in the HTML (no external script files).', 'source': 'project_output_contract'},
        {'id': 'G5', 'description': 'input.forbidden is empty; no case-specific prohibition is invented.', 'source': 'input.forbidden'},
    ],
    'static_requirements': R,
    'dynamic_requirements': [],
    'dimension_policy': {'dimensions': ['D'], 'reason': 'input 没有动画、交互或状态切换要求；只算一个总分 D（DEC-053）。流水线自带的 D1 分只作诊断，本轮得分按 score_modules 计算。',
                         'superseded': {'D1': 1, 'D2': 0, 'until': '2026-12-01'}},
    'score_modules': {
        'status': '用户 2026-12-01 确认模块划分与上限；在新一轮输出生成前设定',
        'formula': 'D = Σ_模块 max(0, 上限 − 模块内失败 Evidence 扣分之和)；上限合计 10。Final = max(0, D − 2 × 独立普通门禁违规数)；致命门禁计 0（DEC-050）。',
        'assignment': '模块由整条 Requirement 组成，每条 Requirement 恰好属于一个模块；依赖失败（DEC-029）记在下游条件所在模块。',
        'modules': [
            {'id': 'M1', 'name': '页面与标题排版', 'cap': 2, 'requirements': ['SR-01', 'SR-02', 'SR-07']},
            {'id': 'M2', 'name': '剪纸叠层效果', 'cap': 8, 'requirements': ['SR-03', 'SR-04', 'SR-05', 'SR-06']},
        ],
        'cap_basis': '用户 2026-12-01 指定：页面与标题排版 2 分；三层叠字、纸片、蓝边与一致性是本案难点，合为一个模块 8 分。',
    },
    'severity_policy': {'scale': 'continuous-band/1.0（DEC-049/051）', 'grading': 'Judge 判 FAIL 时同步定档并在档内取值（DEC-052）；程序判 FAIL 另发只判档任务。轻 0.25–0.75、中 0.75–1.25、重 1.25–1.75。'},
    'dependency_policy': {
        'version': 'model-dependency-fail/1.0',
        'rule': 'Confirmed missing/failed model prerequisite that actually blocks another independent mandatory condition: both FAIL with individual severity. Locator, network, script-driving or collection failure/unknown cause: UNRESOLVED. Unblocked conditions still evaluated.',
        'prerequisites': prerequisites,
    },
    'attribution_policy': {
        'direct_duplicates': '同一事实只扣一次；门禁与 Evidence 之间同一事实只归一次。',
        'shared_quotes': {
            'SR-03.C3': 'functional_requirements“最下层是一层柔和的灰色阴影”与 layout_constraints“灰色阴影在蓝边下方投出一圈柔和的模糊暗影”是同一事实，合为一条。',
            'SR-03.C2 / SR-05.C1—C4': 'SR-03.C2 判蓝色同形字母是否存在且在纸片下；SR-05.C1—C4 判蓝色从外侧/内侧的右边/下边露出。蓝色层整体缺失时按依赖关系处理。',
            'SR-04.C1 / SR-04.C2 / SR-04.C3': 'C1 判纸片整体深浅，C2 判有无横向渐变，C3 判渐变方向（右侧略灰）。纸片整体发灰只扣 C1；没有渐变时 C2、C3 均 FAIL（DEC-029）。',
            'SR-04.C5 / SR-05.C1—C4': '抬起（左侧为轴、越往右离开越多）与露边方位（右、下）分开判：只平移不抬起时 SR-04.C5 FAIL，露边方位仍可能 PASS。',
            'SR-05.C5 / SR-05.C6': 'C5 判露出蓝色的整体色调，C6 判靠上少数位置较亮这一明暗变化；整片单一的深钢蓝时只 C6 FAIL；整片明亮天蓝时只 C5 FAIL，C6 记 0 归 C5（都是“没被压暗”这一个事实）。',
            'SR-06 / SR-03—SR-05': '某字母缺层或属性不符由 SR-03—SR-05 判；SR-06 只判各字母都具备效果时彼此程度、方向的差别。',
            'SR-07 / SR-02.C1、C2': '换行由 SR-02.C1 判、偏离居中由 SR-02.C2 判；SR-07 只判是否被视口裁掉或需横向滚动。',
        },
        'owner_index': [{'evidence_id': f"{r['id']}.{e['id']}", 'target': e['target'], 'viewport': e['viewport']} for r in R for e in r['mandatory_evidence']],
    },
    'scoring': {'note': 'Routing IDs only; formula and deductions come exclusively from the shared scoring policy.',
                'gates': {'fatal': {'gate_ids': ['G1']}, 'ordinary': {'gate_ids': ['G2', 'G3', 'G4', 'G5']}}},
    'draft_review': {'reviewer': 'Claude implementer self-review', 'independent_review': False, 'date': '2026-11-24',
                     'checked': ['every input source_quote is a literal substring of its field', 'every input sentence covered (see review.md)', 'GT 1280×900 screenshot and DOM measurement satisfy each condition', 'dependency prerequisites derived from required_objects'],
                     'not_performed': ['executable compilation', 'GT self-test through the pipeline', 'release freeze', 'API calls', 'model scoring', 'user acceptance']},
    'evidence_count': n,
}
OUTDIR.mkdir(parents=True, exist_ok=True)
(OUTDIR / 'eval_rules.json').write_text(json.dumps(rules, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')

lines = []
for r in R:
    lines.append(f"\n### {r['id']} {r['description']}（{len(r['mandatory_evidence'])} 条）\n")
    lines.append('| ID | 来源原文 | 判定 | 方式 |')
    lines.append('|---|---|---|---|')
    for e in r['mandatory_evidence']:
        src = e['source_quote'] if e['source'] == 'input' else '常识'
        if e.get('merged_quotes'):
            src += '；' + '；'.join(m['quote'] for m in e['merged_quotes'])
        lines.append(f"| {e['id']} | {src.replace('|', '/')} | {e['check'].replace('|', '/')} | {e['kind']} |")
MARK = '<!-- 以下由 build_rules.py 生成，勿手改 -->'
rv = OUTDIR / 'review.md'
head = rv.read_text(encoding='utf-8').split(MARK)[0] if rv.exists() else '# case-230 manual_v1 采分点\n\n'
rv.write_text(head + MARK + '\n' + '\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
print('requirements', len(R), 'evidence', n, 'prereq groups', len(prerequisites))
