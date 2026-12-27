"""Where every condition of eval_rules.json comes from in the condensed input.json (step 3 check, used by step 4).
FS[evidence id] = (paragraph, literal quote, basis). Paragraphs: F1-F14 functional_requirements, M1-M3 motion_constraints.
Quote parts joined by '；；' each occur literally in that paragraph (several paragraphs are joined by '+').
basis is None when the fact is written out, otherwise the inference. DROP: too fine, left out of input.json, condition to be
removed in step 4 if the user agrees.
Check: python cases/case-255-T2/rules_drafts/manual_v1/final_sources.py"""
import json
from pathlib import Path

DROP = ['SR-01.C7', 'SR-04.C7', 'SR-04.C10', 'SR-05.C20', 'SR-06.C6', 'SR-06.C10', 'SR-10.C11']
FS = {}


def add(rid, rows):
    for n, para, quote, *basis in rows:
        for i in (n if isinstance(n, (list, tuple, range)) else [n]):
            assert f'{rid}.C{i}' not in FS
            FS[f'{rid}.C{i}'] = (para, quote, basis[0] if basis else None)


add('SR-01', [(1, 'F1', '均匀的浅灰色背景'),
              (2, 'F1', '左右分成两栏：左边是设置栏，右边是一段社交信息流', '页面分成哪几栏、每栏有什么已逐一列出，没有别的标题、导航或第三栏；只判明显多余的内容'),
              (3, 'F1', '左边是设置栏，右边是一段社交信息流'), (4, 'F1', '中间隔着一条从页面顶端到底端的灰色细线'),
              (5, 'F1', '从页面顶端到底端'), (6, 'F1', '灰色细线'), (8, 'F1', '设置栏贴着页面左边缘'), (9, 'F1', '大约占四分之一宽'),
              (10, 'F1', '信息流的宽度大约是设置栏的 1.5 倍'), (11, 'F1', '在右边这块区域里左右居中'), (12, 'F1', '页面再宽，两栏也不变大'),
              (13, 'F1', '两栏仍然左右并排'), (14, 'F1', '整体等比缩小'), (15, 'F1', '不能滚动'),
              (16, 'F1', '信息流大小照旧，底下多出来的部分直接切掉'), (17, 'F1', '所有文字都用无衬线字体')])
add('SR-02', [(1, 'F2', '大标题“Paperfold CSS”、“Open”按钮、小标题“Settings”、三组滑杆、一个复选框、一行提示文字'), (2, 'F2', '从上到下左对齐排着'),
              (3, 'F2', '“Paperfold CSS”'), (4, 'F2', '“Settings”'), ([5, 6], 'F2', '两个都是黑色粗体'), (7, 'F2', '大标题是全页最大的字'),
              (8, 'F2', '小标题大约是它的一半大'), (9, 'F2', '“Hint: drag to see the effect in 3D space”'), (10, 'F2', '比滑杆标签更浅的灰色'), ([11, 12], 'F2', '一行小字')])
add('SR-03', [(1, 'F2', '“Show Helpers”'), (2, 'F2', '复选框是个小方框，前面写着灰色的“Show Helpers”'), (3, 'F2', '默认不勾选')])
add('SR-04', [(1, 'F2', '大标题“Paperfold CSS”、“Open”按钮'), (2, 'F3', '宽度略小于设置栏的三分之一'), (3, 'F3', '高大约是宽的五分之二'), (4, 'F3', '圆角很小'),
              (5, 'F3', '均匀的紫红色'), (6, 'F3', '边框是更深的紫红色细线'), (8, 'F3', '白色的字'), (9, 'F3', '字居中'), (11, 'F3', '四周有一圈柔和的浅灰色阴影')])
add('SR-05', [(1, 'F4', '每组上面一行是灰色的标签，后面紧跟着当前数值；；下面一行是滑杆'), (2, 'F4', '三组滑杆上下间距相同'), (3, 'F4', '“Time”，'), (4, 'F4', '“Height Limit”，'),
              (5, 'F4', '“3D Perspective”，'), (6, 'F4', '“60”'), (7, 'F4', '“200”'), (8, 'F4', '“1000”'), (9, 'F4', '后面紧跟着当前数值'),
              (10, 'F4+F2', '灰色的标签；；灰色的“Show Helpers”'), (11, 'F4', '数值比标签小一点'), (12, 'F4', '颜色也浅一点'), (13, 'F4', '滑槽几乎占满设置栏的宽度'),
              (14, 'F4', '高大约是宽的八分之一'), (15, 'F4', '小圆角'), (16, 'F4', '灰色细边框，里面'), (17, 'F4', '从上到下由略深的灰色过渡到浅灰色'),
              (18, 'F4', '上沿有一点内阴影，像一道凹进去的槽'), (19, 'F4', '浅灰色的方块，比滑槽矮一点'), (21, 'F4', '滑块是浅灰色'), (22, 'F4', '灰色细边框，下沿'),
              (23, 'F4', '下沿有一点阴影，像凸起来的按钮'), (24, 'F4', '“Time”停在大约五分之三处'), (25, 'F4', '“Height Limit”停在正中偏左一点'), (26, 'F4', '“3D Perspective”停在大约五分之一处')])
add('SR-06', [(1, 'F5', '标题“Buddycloud”'), (2, 'F5', '在卡片上方居中'), (3, 'F5', '灰色粗体'), (4, 'F5', '粗体'), (5, 'F5', '大约是大标题的五分之三大'),
              (7, 'F5', '一张竖长的白色卡片'), (8, 'F5', '浅灰色细边框'), (9, 'F5', '小圆角'), (11, 'F1', '卡片上沿大约在页面高度的十分之一处'), (12, 'F5', '高大约是宽的 1.25 倍'),
              (13, 'F5', '卡片里上下排着两条帖子'), (14, 'F5', '中间用一条横贯卡片的浅灰色细线隔开'), (15, 'F5', '主帖、一块折起来的评论区、一条折叠条、两条平铺的评论、一个评论输入框'),
              (16, 'F5', '第二条帖子只有主帖和评论输入框'), (17, 'F7', '折叠条下面第一条评论：Gero；；折叠条下面第二条评论：Betty')])
add('SR-07', [(1, 'F6', '左边是头像，右边第一行'), (2, 'F6', '右边第一行是黑色粗体的名字'), (3, 'F6', '黑色粗体的名字'), (4, 'F6', '粗体的名字'), (5, 'F6', '后面紧跟着浅灰色、小一点的地点'),
              (6, 'F6', '浅灰色、小一点的地点'), (7, 'F6', '小一点的地点'), (8, 'F6', '这一行的最右端是浅灰色的时间'), (9, 'F6', '浅灰色的时间'), (10, 'F6', '下面是黑色的正文'), (11, 'F6', '黑色的正文'),
              (12, 'F6', '所有名字和正文的左边对齐'), (13, 'F6', '所有时间的右边对齐'), ([14, 15], 'F6', '头像是带很小圆角的正方形'), (16, 'F6', '主帖的头像大约有卡片宽度的十分之一'),
              (17, 'F6', '大约是主帖头像的五分之四'), (18, 'F6', '往右缩进一点'), (19, 'F6', '评论之间没有分隔线'), (20, 'F6', '头像每人用一张人物照片，内容不限'), (21, 'F6', '“Vera”出现了三次，用同一张')])
add('SR-08', [(1, 'F7', '第一条主帖：Vera；；第二条主帖：Vera'), (2, 'F7', 'Gero'), (3, 'F7', 'Betty'), (4, 'F7', 'from Campus Library'), (5, 'F7', 'from Regensburg'), (6, 'F7', 'from Deggendorf'),
              (7, 'F7', 'from Home'), (8, 'F7', '3 days'), (9, 'F7', '5 days'), (10, 'F7', '“Pretend. '), (11, 'F7', '“I feel like a jigsaw puzzle'), (12, 'F7', "“I'm going to tell you"), (13, 'F7', '“Night time - sympathize')])
add('SR-09', [(1, 'F5', '两条平铺的评论、一个评论输入框；；第二条帖子只有主帖和评论输入框'), (2, 'F8', '左边和正文对齐'), (3, 'F8', '右边和时间对齐'), (4, 'F8', '前面不放头像'), (5, 'F8', '单行高'),
              (6, 'F8', '直角'), (7, 'F8', '白底'), (8, 'F8', '浅灰色细边框'), (9, 'F8', '“post a comment...”'), (10, 'F8', '框里靠左'), (11, 'F8', '灰色的占位文字')])
add('SR-10', [(1, 'F5', '一条折叠条、两条平铺的评论'), (2, 'F9', '折叠条和卡片一样宽'), (3, 'F9', '高度大约是卡片宽度的二十分之一'), (4, 'F9', '四条一样高的窄条叠在一起'), (5, 'F9', '条与条之间是灰色细线'),
              (6, 'F9', '每条从上到下由白色过渡到很浅的灰色'), (7, 'F9', '折叠条正中有一块白色小标签'), (8, 'F9', '宽度大约是卡片的五分之一'), (9, 'F9', '上面两个角是很小的圆角'),
              (10, 'F9', '下边和折叠条的下沿齐平'), (12, 'F9', '“See 5 More Posts”'), (13, 'F9', '灰色小字'), (14, 'F9', '比正文小')])
add('SR-11', [(1, 'F10', '一张和卡片一样宽的纸，上面印着五条评论；；像手风琴一样折成上下四段'), (2, 'F10', '高度大约只有摊平时的五分之三'), (3, 'F10', '折成上下四段'), (4, 'F10', '四段纸摊平时一样高'),
              (5, 'F10', '第一、三段从上往下朝页面里面退'), (6, 'F10', '第二、四段再从里面折回来'), (7, 'F10', '一段接一段，上面接着主帖，下面接着折叠条，中间没有缝隙')])
add('SR-12', [(1, 'F10', '一张和卡片一样宽的纸；；第二、三段之间的折线凸在外面，和卡片在同一个平面上'), (2, 'F11', '两条凹进去的折线看上去比卡片窄，两侧的轮廓在那里往里收，露出页面背景'), (3, 'F11', '右端收得更多，大约是左端的 2 倍'),
              (4, 'F11', '收进去的距离大约是卡片宽度的十四分之一'), (5, 'F11', '第一段看上去大约是第二段的 1.7 倍高'), (6, 'F11', '第三段大约是第四段的 1.4 倍高'), (7, 'F11', '卡片两侧的浅灰色细边框沿着折面的斜边接着画下去')])
add('SR-13', [(1, 'F12', '第一、三段大部分是均匀的浅灰色，明显比白色卡片暗'), (2, 'F12', '到最下面三分之一左右开始变暗，在凹进去的折线处变成中灰色'), (3, 'F12', '第二、四段从折线处的中灰色开始'), (4, 'F12', '往下很快变亮，到下沿接近白色')])
same = '和平铺的评论样式一样'
add('SR-14', [(1, 'F13', '从上到下依次是；；- Mona；；- Verena；；- Sebastian；；- Tom；；- Vera'), (range(2, 10), 'F13', same, '样式一样，就是第 6 段写的排列、颜色、粗细、字号和头像'), (10, 'F13', '没有白底，直接印在灰色的折面上'),
              (11, 'F13', '- Mona'), (12, 'F13', '- Verena'), (13, 'F13', '- Sebastian'), (14, 'F13', '- Tom'), (15, 'F13', '- Vera'), (16, 'F13', 'from Cafe Extra'), (17, 'F13', 'from Home'), (18, 'F13', 'from Passau'),
              (19, 'F13', 'from Island'), (20, 'F13', 'from Munich'), (21, 'F13', '3 days'), (22, 'F13', '“Who knows?'), (23, 'F13', '“Finding a needle'), (24, 'F13', '“I feel like a jigsaw puzzle')])
add('SR-15', [(1, 'F14', '文字和头像是印在纸上的，跟着折面一起被压扁、一起倾斜'), (2, 'F14', '在第一、三段上越往下越向中间收'), (3, 'F14', '在第二、四段上越往下越向两边散开'),
              (4, 'F14', '五条评论从上到下连续地铺过四段纸，并不是一段正好放一条'), (5, 'F14', '有的头像和文字会落在折线上，这时就在折线处跟着拐弯'), (6, 'F14', '上下仍然接得上，不能被切掉，也不能重复')])
add('DR-01', [(1, 'M3', '画面一直是静止的'), (2, 'M3', '在页面上拖动也不会让画面转动')])
add('DR-02', [(1, 'M1', '按钮变成上亮下暗的紫红色渐变，上端比平时更亮'), ([2, 6], 'M1', '鼠标移开或松开后恢复原样'), (3, 'M1', '按钮往下沉一点'), (4, 'M1', '变成上深下浅的渐变，上端是深紫色'), (5, 'M1', '四周的阴影消失'),
              ([7, 8], 'M1', '按钮上的字和折起来的评论区都不会变'), (9, 'M2', '三个滑块可以左右拖动，松手后停在新的位置'), (10, 'M2', '复选框可以勾选和取消'), ([11, 12], 'M2', '滑杆旁边的数值和信息流都不变')])
add('DR-03', [(1, 'M2', '两个输入框可以打字，打字后占位文字消失'), (2, 'M3', '点击“See 5 More Posts”没有反应')])


def paragraphs(case):
    d = json.loads((case / 'input.json').read_text(encoding='utf-8'))
    return {tag + b.split('. ', 1)[0]: b.split('. ', 1)[1] for f, tag in (('functional_requirements', 'F'), ('motion_constraints', 'M')) for b in d[f].split('\n\n')}


if __name__ == '__main__':
    import re
    case = Path(__file__).resolve().parents[2]
    PARA = paragraphs(case)
    rules = json.loads((case / 'rules_drafts/manual_v1/eval_rules.json').read_text(encoding='utf-8'))
    EV = {f"{r['id']}.{e['id']}": e for r in rules['static_requirements'] + rules['dynamic_requirements'] for e in r['mandatory_evidence']}
    bad = [k for k, (p, q, b) in FS.items() if not all(any(x in PARA[y] for y in p.split('+')) for x in q.split('；；'))]
    left = [k for k in EV if k not in FS and k not in DROP]
    text = ''.join(PARA.values())
    words = [(k, w) for k, e in EV.items() if '逐字为“' in e['check'] for w in [re.search(r'逐字为“(.+?)”(；|。)', e['check'])[1]] if w not in text]
    print('conditions', len(EV), 'with source', len(FS), 'inferred', sum(b is not None for _, _, b in FS.values()), 'to drop', len(DROP))
    print('quote not found:', bad, '| no source:', left, '| extra:', [k for k in FS if k not in EV], '| verbatim text missing:', words)
