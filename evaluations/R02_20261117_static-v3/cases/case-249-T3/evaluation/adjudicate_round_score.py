"""Case-249 R02 round score (2026-12-22, rules manual_v1): Claude's review + module scoring (0 API).

Structure copied from case-244. Reads every run of a subject under paid_runs/ and merges them in order: a later
run fills a condition only where no earlier Judge request answered it (budget halt, a request that ended
BILLING_UNKNOWN in the 09:36 outage, a batch never sent, or no capture because the release_candidate_01 locator
missed SVG keys). Program rows come from the latest run. GT verdicts come from agent_judge_gt/gt_supplement.json.
Run directories are not modified. Evidence for the adjudications below: the output source (outputs/<model>.html),
renders of it at 1280x800 and 500x800 with the same SwiftShader flags, the default/playing/back screenshots of the
program probe, the 2x detail renders, and a press-and-drag render.

Review principles (as in the case-243 second pass the user confirmed): one fact is charged once (DUPLICATE);
a condition blocked by a confirmed missing prerequisite (rules dependency_policy, DEC-029) is FAIL at the light
lower edge 0.25; things the page cannot show are not charged; Judge FAIL/PASS verdicts that the source or the
screenshots contradict are changed. kimi-k3 and qwen3.8-max draw the walkman mirrored (side face with the controls
on the page's left, front facing page right). That is charged once, on SR-03.C4 (and the edge slope on SR-03.C12);
parts placed consistently within the mirrored drawing are not charged again for page direction.

Scoring (rules eval_rules.json score_modules): FAIL keeps the Judge's in-band value (DEC-052) unless overridden;
Claude's values use the same bands. D = sum over modules of max(0, cap - module deductions): M1 page 0.5,
M2 shadow 1, M3 walkman 8.5; Final = max(0, D - 2 x ordinary gate violations) (DEC-050/053).
Status USER_CONFIRMED_ADJUDICATIONS: the user confirmed the second-pass scores ("确认", 2026-12-22 10:11Z).
"""
import glob
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE / 'paid_runs'
RULES = json.loads((HERE.parent / 'rules_drafts/manual_v1/eval_rules.json').read_text(encoding='utf-8'))
MODULES = RULES['score_modules']['modules']
BANDS = {'light': (0.25, 0.75), 'medium': (0.75, 1.25), 'severe': (1.25, 1.75)}
GATE_PENALTY = 2
SUBJECTS = ('GT', 'kimi-k3', 'qwen3.8-max', 'deepseek-v4-pro-0813')
UNANSWERED = ('Light transport/model/budget unavailable',
              'Light JSON/answer structure/reason unresolved after one retry', 'BLOCKED_INCOMPLETE_EVIDENCE')


def F(band, value, reason):
    return ('FAIL', band, value, reason)


def P(reason):
    return ('PASS', None, 0, reason)


def DUP(of, reason):
    return ('DUPLICATE', None, 0, '与 ' + of + ' 同一事实，只在那里扣：' + reason)


def DEP(upstream, reason):
    return ('FAIL', 'light', 0.25, '依赖失败（规则 dependency_policy，DEC-029）：' + upstream + ' 已确认缺失，' + reason + '；取轻档下沿 0.25')


MIRROR = ('画面上带按键的侧面在正面左边、正面朝页面右前方，整台随身听左右镜像；镜像只在 SR-03.C4 扣一次，'
          '本条按镜像后的结构判，部件相对位置一致')

ADJ = {
    'kimi-k3': {
        # review of Judge verdicts
        'SR-03.C4': F('medium', 1.0, 'Judge 判 PASS。截图上带 MIC、EJECT 的侧面在正面左边，正面朝页面右前方，看到的是镜像后的另一侧，条文写明“看到另一个侧面不满足”'),
        'SR-03.C12': F('light', 0.5, 'Judge 判 PASS。正面是 SVG 里的直角矩形（rect 612,140,156×500），上下边是水平的，条文写明“水平不满足”'),
        'SR-02.C1': F('medium', 0.8, '向右的投影（polygon 560,640→900,668）是一条很淡的细带，画面上最显眼的深色影子在机身左下（那块是它画的仓门影子）；投影有向右的部分，Judge 判重档过重，改中档 0.8'),
        'SR-02.C2': DUP('SR-02.C1', '向右投影几乎看不见，接在哪里与 C1 是同一事实'),
        'SR-02.C6': DUP('SR-02.C1', 'Judge 说投影只露出一小截，也是向右投影太淡这一事实'),
        'SR-04.C2': P('Judge 把灰色侧面也算进端块。源码端块是白色竖条宽 52，蓝色主体宽 156，端块约占四分之一'),
        'SR-04.C6': P('仓门用 doorGrad 从 #3a78bd 渐变到 #2c62a4，越往下越深，截图上也看得出'),
        'SR-07.C5': P('露出的是完整的 HOT LINE，字母与末尾 INE 一致，不属于条文的“不一致”；整块露出由 SR-07.C6 扣'),
        'SR-08.C2': P('竖槽在 x=445.4，后列 352–445（93），前列 445–560（115），靠前一列更宽；Judge 看反'),
        'SR-11.C12': P('源码两列各 7 个 rect，截图上每列 7 条；Judge 数错'),
        'SR-14.C10': F('light', 0.35, 'Judge 判 PASS。MIX TAPE 是逐个正立的字母竖着排，字头朝上，不是旋转后字头朝页面右侧'),
        'SR-14.C12': P('源码字体是 "Comic Sans MS, cursive"（手写体）；云端没有装这个字体才回退成衬线体，属环境问题，不扣'),
        'SR-14.C13': P('窗口里标签以外是近黑深蓝色'),
        'SR-13.C23': F('light', 0.35, 'Judge 判 PASS。它的“门边影子”（polygon 300–392,640–664）画在侧面左下角，离仓门底边（621–768）很远，仓门底边旁没有小块深色影子'),
        # conditions the Judge never answered (judged by Claude)
        'SR-03.C2': P('1280×800 下机身高约 650px（约 0.81），500×800 下约 300px（约 0.6），都在“约三分之二”范围内，没到条文的不满足界限'),
        'SR-03.C3': P('500×800 下整体同比例缩小，部件位置关系不变'),
        'DR-01.C2': P('在机身中间按住横拖 200px，视角不变；画面差异只是浏览器选中了侧面文字的蓝色高亮'),
        'DR-02.C2': P('播放键 polygon 左边从 380 移到 384，按键变窄、往机身里缩进一点'),
        'DR-02.C3': P('其他两个小方块、弹出键、滑块位置外观都不变'),
        'DR-02.C4': P('播放时开着的门隐藏，换成与正面齐平的竖直矩形门，盖住内腔'),
        'DR-02.C5': P('合上的门与横带同宽同面，齐平'),
        'DR-02.C6': P('窗口里是近黑深蓝的磁带正面'),
        'DR-02.C7': P('窗口里上下各一个卷轴'),
        'DR-02.C8': P('卷轴靠窗口远离标签的一侧，与镜像后的结构一致。' + MIRROR),
        'DR-02.C9': P('两个卷轴一样大'),
        'DR-02.C10': P('两个卷轴在同一竖线上'),
        'DR-02.C11': P('窗口 340–568，上卷轴中心 397，约四分之一'),
        'DR-02.C12': P('下卷轴中心 511，约四分之三'),
        'DR-02.C13': P('卷轴是灰色粗圆环'),
        'DR-02.C14': P('圆环为灰色'),
        'DR-02.C15': P('中间是深色轴心'),
        'DR-02.C16': P('轴心上有一道浅色斜纹'),
        'DR-02.C17': P('窗口另一侧露出灰色竖条。' + MIRROR),
        'DR-02.C18': P('再点一次后与初始状态的截图差异约 0.003%，即相同'),
        'DR-03.C5': F('light', 0.6, '7 条声波条从带按键的侧面底边（x 352–560）伸出，不在正面前方'),
        'DR-03.C1': DUP('DR-03.C5', '声波条出现了，位置不在正面前方'),
        'DR-03.C8': DUP('DR-03.C5', '声波条与侧面等宽，是放错面的结果'),
        'DR-03.C2': P('默认状态没有声波条，播放时才显示'),
        'DR-03.C3': P('源码与截图都是 7 条'),
        'DR-03.C4': P('平铺在地面的平行四边形'),
        'DR-03.C6': P('每条宽 29.7，等宽'),
        'DR-03.C7': P('首尾相接排成一排'),
        'DR-03.C9': P('颜色 #5f7f9e，与投影同色'),
        'DR-03.C10': P('第 4 条最长（56）'),
        'DR-03.C11': P('最长 56，正面宽 156，约 0.36 倍宽；按条文“厚度不到宽三分之一”，九成厚度约 0.27–0.3 倍宽，接近'),
        'DR-03.C12': P('第 1、7 条 42，为最长的 0.75'),
        'DR-03.C13': P('第 2、3、6 条 39，约 0.7'),
        'DR-03.C14': P('第 5 条 45，约 0.8'),
    },
    'qwen3.8-max': {
        'SR-03.C4': F('medium', 1.0, 'Judge 判 PASS。带按键的侧面在正面左边，看到的是镜像后的另一侧，条文写明“看到另一个侧面不满足”'),
        'SR-03.C12': F('light', 0.5, 'Judge 判 PASS。正面上下边从左到右往上斜（与侧面同向），条文写明“向上斜不满足”'),
        'SR-03.C10': F('light', 0.5, 'Judge 判 PASS。顶面几乎看不到，只剩一条线，插孔和按键直接画在棱上'),
        'SR-04.C11': DUP('SR-03.C10', '顶面看不到，端块顶面的接缝无从显示'),
        'SR-02.C1': F('medium', 0.8, '投影基本压在机身下面，只往右下错出一点，没有向右伸出的长投影；Judge 说“伸向左下”是把左边那块仓门影子当成投影，重档改中档 0.8'),
        'SR-02.C2': P('投影压在机身底下，与机身相接，没有脱开'),
        'SR-04.C2': P('Judge 把灰色侧面也算进端块。端块是淡青色竖条，约占正面宽度五分之一，接近四分之一'),
        'SR-08.C2': P('2 倍细节图上后列约 75px、前列约 117px，靠前一列更宽；Judge 看反'),
        'SR-10.C9': P('弹出键右边有一条浅色窄边，看得出凸出的厚度'),
        'SR-11.C6': P('源码与细节图上，播放键上方是两个小方块（各高 25），没有缺'),
        'SR-11.C10': P('三个按键在侧面 331–731 中的 352–495，约占上部三分之一多一点'),
        'SR-13.C10': P('窗口高约门高的 0.47，约一半；Judge 目测偏大'),
        'SR-13.C11': P('窗口中心比门中心略高约 9%，大致上下居中'),
        'SR-13.C20': F('light', 0.5, 'WALKMAN 印在仓门底部（不是 Judge 说的机身底边），宽约门宽 0.4，不到三分之二；重档改轻档 0.5'),
        'SR-13.C22': DEP('SR-13.C21（默认状态仓门没打开）', '转开角度无从谈起'),
        'SR-13.C23': DEP('SR-13.C21', '门没打开，门底边旁的小块影子无从谈起'),
        'SR-14.C1': DEP('SR-13.C21', '门没打开，看不到内腔'),
        'SR-14.C2': DEP('SR-13.C21', '内腔看不到'),
        'SR-14.C3': DEP('SR-13.C21', '内腔看不到'),
        'SR-14.C4': DEP('SR-13.C7（窗口不透空）', '窗口里看不到标签'),
        **{f'SR-14.C{i}': DEP('SR-13.C7', '窗口不透空，标签看不到') for i in range(5, 14)},
        'SR-05.C9': P('细节图上插孔白环外有一圈细细的灰绿边'),
        'SR-07.C3': P('标签太小，看不出圆角是否缺；看不清的不扣'),
        'SR-11.C8': P('播放键高 60、小方块高 25，约 2.4 倍'),
        'SR-13.C6': F('light', 0.3, '仓门颜色均匀，只有左边一条细浅线，上边和右边不比中间浅'),
        'DR-01.C2': P('按住横拖 200px，视角不变；画面差异只是选中了 HOT LINE 文字的高亮'),
        'DR-01.C4': P('点击后约 117 ms 的截图已与终态相同（程序未判是因为整体变化小于 1%）'),
        'DR-02.C4': P('Judge 判 FAIL。播放时门换成与正面齐平的竖直门，盖住机身（默认状态门本就没打开，已在 SR-13.C21 扣）'),
        'DR-02.C5': P('合上的门与正面齐平'),
        'DR-02.C6': DEP('SR-13.C7（窗口不透空）', '窗口里看不到磁带正面'),
        **{f'DR-02.C{i}': DEP('SR-13.C7', '窗口不透空，卷轴与标签边看不到') for i in range(7, 18)},
        'DR-02.C18': F('medium', 1.0, '第二次点击后仓门整块滑到机身右边、SONY 移位，与初始状态明显不同'),
        'DR-03.C5': F('light', 0.6, 'Judge 判 PASS。声波条从带按键的侧面底边（x 256–410）伸出，不在正面前方'),
        'DR-03.C1': DUP('DR-03.C5', '声波条出现了，位置不在正面前方'),
        'DR-03.C8': DUP('DR-03.C5', '声波条沿侧面排开，是放错面的结果'),
        'DR-03.C6': F('light', 0.3, 'Judge 判 PASS。第 5 条宽 16，其余 26，不等宽'),
        'DR-03.C9': P('#4A6070 半透明，与投影同为灰蓝'),
        'DR-03.C10': F('light', 0.4, '最长的一条（47）在第 6 个位置，正中一条（43）不是最长'),
        'DR-03.C11': F('light', 0.35, '最长 47，约为正面宽度的 0.12，远短于九成厚度'),
        'DR-03.C12': F('light', 0.3, '第 1、7 条为最长的 0.91 和 0.72，不是都约四分之三'),
        'DR-03.C13': F('light', 0.3, '第 2、3、6 条约 0.81、0.72、1.0，与七成不符'),
        'DR-03.C14': F('light', 0.3, '第 5 条约 0.91，不是八成'),
    },
    'deepseek-v4-pro-0813': {
        # side face and top face are not drawn: the Judge's own UNRESOLVED answers are dependency failures
        'SR-04.C10': DEP('SR-03.C4（看不到左侧面）', '侧面颜色无从判断'),
        'SR-04.C11': DEP('SR-03.C4（看不到顶面细节）', '端块顶面接缝没有画'),
        **{f'SR-06.C{i}': DEP('SR-06.C1（顶面没有按键）', '按键细节不存在') for i in (7, 8, 9)},
        **{f'SR-07.C{i}': ('FAIL', 'light', 0.25, '依赖失败：顶面没有按键，也没有标签（SR-07.C1 本身确认缺失），取 0.25') for i in range(1, 7)},
        'SR-09.C3': DEP('SR-03.C4（看不到左侧面）', '侧面文字不存在'),
        **{f'SR-11.C{i}': DEP('SR-11.C1（侧面后列没有按键）', '按键不存在') for i in range(5, 11)},
        'SR-13.C22': P('Judge 自己答不确定。仓门板相对机身略向外错开，看得出转开一点角度，不判不满足'),
        'SR-14.C3': F('light', 0.25, '内腔底部看不到浅蓝细边'),
        **{f'SR-10.C{i}': DEP('SR-03.C4（看不到左侧面）', '侧面部件不存在') for i in range(1, 16)},
        'DR-01.C1': P('默认状态 2 秒前后截图相同；播放状态进不去，已在播放键条件扣'),
        'DR-01.C3': P('载入时没有任何声音；没有可点的播放键'),
        'DR-03.C2': P('默认状态没有声波条（播放状态进不去，在 DR-03.C1 扣）'),
        'DR-01.C4': DEP('SR-11.C7（看不到播放键）', '无法切换'),
        **{f'DR-02.C{i}': DEP('SR-11.C7（看不到播放键，宽度为 0）', '进不了播放状态') for i in range(1, 19)},
        **{f'DR-03.C{i}': DEP('SR-11.C7', '进不了播放状态') for i in (1, *range(3, 15))},
    },
}

# Second pass (user 2026-12-22 10:04Z "再复核一遍"): every condition re-read, PASS included, against fresh 1280x800 /
# 500x800 renders, the playing/back renders and the output source. These entries replace the first-pass ones.
ADJ2 = {
    'kimi-k3': {
        'SR-02.C1': P('第二遍改判：有从机身底部向页面右侧伸出的投影（polygon 560,640→900,668），方向对；问题是颜色太淡，在 SR-02.C7 扣'),
        'SR-02.C2': P('第二遍改判：投影从正面与侧面交界处的底边伸出，与机身相接，没有脱开'),
        'SR-02.C6': P('第二遍改判：投影向右伸出约 260，约为机身高度 500 的一半'),
        'SR-02.C7': F('medium', 0.8, '第二遍改判（Judge 判 PASS，它看的是机身左下那块仓门影子）。向右的投影是一条细带，模糊后与背景几乎同色（截图上投影处 RGB 183,219,235，背景 191,227,242），几乎看不见'),
        'SR-03.C6': F('light', 0.6, '第二遍改判（Judge 判 PASS）。正面宽 208、高 500（rect 560–768 × 140–640），高约为宽的 2.4 倍，条文写明“高是宽的两倍以上不满足”'),
        'SR-03.C7': DUP('SR-03.C9', '侧面画得与正面一样宽（都是 208），机身看上去厚度接近宽度'),
        'SR-03.C8': F('light', 0.4, '第二遍改判（Judge 判 PASS）。侧面画成梯形：靠正面的竖边高 500，靠后的竖边高 444，上边斜、下边水平，同方向的棱边不平行，有明显的近大远小'),
        'SR-03.C13': DUP('SR-03.C8', '侧面下边水平是侧面画成梯形的结果'),
        'SR-04.C1': F('light', 0.5, '第二遍改判（Judge 判 PASS）。默认状态下浅色端块的正面在横带以下被内腔盖住（cavity 画在 560–612，正是端块的位置），正面只看得到端块顶上一小截；门合上后端块才完整露出。内腔应在仓门左边缘与端块之间，不应占掉端块'),
        'SR-14.C1': DUP('SR-04.C1', '内腔露出了，但占在端块的位置上'),
        'SR-11.C3': F('light', 0.35, '第二遍改判（Judge 判 PASS）。三个格纹按键都是平贴在侧面上的方块，只有描边，没有侧边或阴影，看不出厚度'),
        'SR-11.C16': F('light', 0.35, '第二遍改判（Judge 判 PASS）。两根音量滑块是平贴的圆角长条，没有侧边或阴影，看不出凸出'),
        'SR-13.C6': F('light', 0.25, '第二遍改判（Judge 判 PASS）。仓门只有左边和上边画了浅色线，右边缘与中间同色'),
        'SR-13.C14': F('light', 0.3, '第二遍改判（Judge 判 PASS）。WALKMAN 的倾斜角度与打开的仓门不一致，后半截 MAN 跑出仓门底边，落在地面上'),
    },
    'qwen3.8-max': {
        'SR-02.C1': F('severe', 1.3, '第二遍改判（原 0.8）。源码里的“投影”（polygon 290,750 410,790 710,670 590,630）就是机身底面的轮廓，只是模糊后从机身下面露出一点，没有向右伸出的投影'),
        **{f'SR-02.C{i}': DEP('SR-02.C1（没有向右伸出的投影）', '投影的形状、长度和渐变无从谈起') for i in (3, 4, 6, 8)},
    },
    'deepseek-v4-pro-0813': {
        **{f'SR-02.C{i}': DEP('SR-02.C1（没有向右伸出的投影）', 'Judge 对每条都按没有投影给了 1.3，同一事实只扣一次') for i in range(2, 9)},
    },
}
for _m, _d in ADJ2.items():
    ADJ[_m].update(_d)

NOTES = {
    'kimi-k3': '第一轮（release_candidate_01）播放键是 SVG 图形，定位脚本漏掉，没点到；修好后（release_candidate_02/03）补判。'
               '补判在每份 3 元额度内只判了 15 条，剩下 36 条由 Claude 判。',
    'qwen3.8-max': '09:36 一次请求计费未知，按用户“按没计费，继续接口判”计 0 元；额度内判到只剩 16 条，由 Claude 判。',
    'deepseek-v4-pro-0813': '没有画出侧面和顶面细节，播放键宽度为 0、点不到；门禁全过。M2、M3 扣分远超上限，依赖失败的取值不影响得分。',
}


def merged(subject):
    runs = [subject] + sorted(p.name for p in RUNS.glob(subject + '_retry*') if p.is_dir())
    rows, scores = {}, {}
    for run in runs:
        for f in glob.glob(str(RUNS / run / 'judge/*/result.json')):
            d = json.loads(Path(f).read_text(encoding='utf-8'))
            if 'verdict' not in d:
                continue
            eid = d['evidence_id']
            if eid not in rows or (rows[eid]['verdict'] == 'UNRESOLVED' and rows[eid]['reason'] in UNANSWERED):
                sev = d.get('inline_severity') or {}
                rows[eid] = {'verdict': d['verdict'], 'reason': d['reason'], 'run': run,
                             'band': sev.get('level'), 'deduction': sev.get('deduction') if d['verdict'] == 'FAIL' else 0}
        score = RUNS / run / 'score_result.json'
        if score.exists():
            for e in json.loads(score.read_text(encoding='utf-8')).get('evidence_scores', []):
                scores[e['evidence_id']] = e
        ev = RUNS / run / 'evidence_verdicts.json'
        if ev.exists():
            for row in json.loads(ev.read_text(encoding='utf-8')):
                if row.get('program_proof'):
                    e = scores.get(row['evidence_id'], {})
                    rows[row['evidence_id']] = {'verdict': row['verdict'], 'reason': row['reason'], 'run': run, 'program': True,
                                                'band': e.get('level'), 'deduction': e.get('deduction') or 0 if row['verdict'] == 'FAIL' else 0}
    return rows, runs


def module_scores(table):
    mods, d = [], 0
    for mod in MODULES:
        ded = round(sum(v['deduction'] for k, v in table.items() if k.split('.')[0] in mod['requirements']), 2)
        got = max(0, mod['cap'] - ded)
        d += got
        mods.append({'id': mod['id'], 'name': mod['name'], 'cap': mod['cap'], 'deductions': ded, 'score': round(got, 2)})
    return mods, round(d, 2)


def main():
    out = {'case_id': 'case-249', 'round': 'R02_20261117_static-v3',
           'releases': ['evaluation/runtime/release_candidate_01.json (GT, kimi-k3 first run)',
                        'release_candidate_02.json (qwen3.8-max, deepseek first runs; supplements)',
                        'release_candidate_03.json (supplements after the outage; 09:36 unknown holds counted 0 CNY)'],
           'rules': 'rules_drafts/manual_v1/eval_rules.json（用户 2026-12-22 09:07Z 冻结，184 条；模块 M1 0.5 / M2 1 / M3 8.5）',
           'severity': 'Judge 同步给出档内值（DEC-052）；ADJ 中的改判由 Claude 按同一尺度定值',
           'modules': MODULES, 'adjudicator': 'Claude (Agent)；运行目录未改动', 'subjects': {}}
    gt = json.loads((HERE / 'agent_judge_gt/gt_supplement.json').read_text(encoding='utf-8'))
    for model in SUBJECTS:
        if model == 'GT':
            rows = {v['evidence_id']: {'verdict': v['verdict'], 'reason': v['reason'], 'deduction': 0,
                                       'band': None, 'run': 'GT' if v['decided_by'] != 'claude_agent' else 'claude'}
                    for v in gt['verdicts']}
            runs = ['GT']
        else:
            rows, runs = merged(model)
        assert len(rows) == 184, (model, len(rows))
        gates = json.loads((RUNS / runs[0] / 'gate_results.json').read_text(encoding='utf-8'))
        gates = gates if isinstance(gates, list) else gates.get('gates', [])
        failed_gates = [g['gate_id'] for g in gates if g.get('verdict') == 'FAIL']
        final = {k: {'verdict': v['verdict'], 'band': v.get('band'), 'deduction': v.get('deduction') or 0,
                     'source': 'program' if v.get('program') else ('claude' if v.get('run') == 'claude' else 'judge')}
                 for k, v in rows.items()}
        pipe_table = {k: {'deduction': v['deduction'] if v['verdict'] == 'FAIL' else 0} for k, v in final.items()}
        pipe_modules, pipe_d = module_scores(pipe_table)
        records = []
        for eid, (verdict, band, value, reason) in ADJ.get(model, {}).items():
            assert eid in final, (model, eid)
            if verdict == 'FAIL':
                lo, hi = BANDS[band]
                assert lo <= value <= hi, (model, eid)
            records.append({'evidence_id': eid, 'pipeline': {'verdict': rows[eid]['verdict'], 'deduction': final[eid]['deduction'],
                                                             'reason': rows[eid]['reason']},
                            'verdict': verdict, 'band': band, 'deduction': value, 'reason': reason})
            final[eid] = {'verdict': verdict, 'band': band, 'deduction': value, 'source': 'claude_review'}
        left = [k for k, v in final.items() if v['verdict'] not in ('PASS', 'FAIL', 'DUPLICATE')]
        assert not left, (model, sorted(left))
        modules, d = module_scores(final)
        counts = {k: sum(r['verdict'] == k for r in rows.values()) for k in ('PASS', 'FAIL', 'UNRESOLVED')}
        out['subjects'][model] = {
            'runs': runs,
            'pipeline': {'counts': counts, 'failed_gates': failed_gates, 'modules_unresolved_as_zero': pipe_modules,
                         'score_unresolved_as_zero': round(max(0, pipe_d - GATE_PENALTY * len(failed_gates)), 2)},
            'adjudications': records,
            'final_counts': {k: sum(v['verdict'] == k for v in final.values()) for k in ('PASS', 'FAIL', 'DUPLICATE')},
            'final_fails': {k: {'band': v['band'], 'deduction': v['deduction'], 'source': v['source']}
                            for k, v in sorted(final.items()) if v['verdict'] == 'FAIL'},
            'modules': modules, 'D': d, 'gate_penalty': GATE_PENALTY * len(failed_gates),
            'round_score': round(max(0, d - GATE_PENALTY * len(failed_gates)), 2),
            'status': 'REFERENCE_ONLY' if model == 'GT' else 'USER_CONFIRMED_ADJUDICATIONS',
            'user_words': None if model == 'GT' else '确认（2026-12-22 10:11Z，第二遍复核后）'}
        if model in NOTES:
            out['subjects'][model]['note'] = NOTES[model]
    (HERE / 'round_final_score.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    for m, s in out['subjects'].items():
        print(m, [(x['id'], x['deductions'], x['score']) for x in s['modules']], 'D', s['D'], 'gates', s['pipeline']['failed_gates'],
              '->', s['round_score'], '| pipeline', s['pipeline']['score_unresolved_as_zero'], s['pipeline']['counts'], s['final_counts'])


if __name__ == '__main__':
    main()
