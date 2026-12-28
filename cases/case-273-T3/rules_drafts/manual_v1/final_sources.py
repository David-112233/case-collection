"""Where every condition of eval_rules.json comes from in the condensed input.json (used by build_rules.py from step 4 on).
FS[evidence id] = (paragraph, literal quote, basis). Paragraphs: F1-F9 functional_requirements, M1-M5 motion_constraints.
Quote parts joined by '；；' each occur literally in one of the paragraphs (several paragraphs are joined by '+').
basis is None when the fact is written out, otherwise the inference.
Check: python cases/case-273-T3/rules_drafts/manual_v1/final_sources.py"""
import json
from pathlib import Path

FS = {}


def add(rid, rows):
    for n, para, quote, *basis in rows:
        assert f'{rid}.C{n}' not in FS
        FS[f'{rid}.C{n}'] = (para, quote, basis[0] if basis else None)


add('SR-01', [(1, 'F1', '整个页面是均匀的纯黑色'), (2, 'F1', '上面只有一块画着方格的地面和九个宝箱', '页面上只有这些，没有标题、文字和按钮；只判明显多余的内容'), (3, 'F1', '不出现滚动条')])
add('SR-02', [(1, 'F2', '从斜上方大约 30 度往下看'), (2, 'F2', '近大远小很明显，最近的宝箱看上去大约是最远那个的两倍大'), (3, 'F2', '一个角朝着我们；；另外两个角分别在画面的左右两侧'), (4, 'F2', '落在画面下方偏右的位置')])
add('SR-03', [(1, 'F3', '左右也大致居中'), (2, 'F3', '上下居中'), (3, 'F3', '大约占三分之二的页面宽度'), (4, 'F3', '页面再大，场景也不变大'), (5, 'F3', '页面宽不足 980 或高不足 720 时，整个场景等比缩小')])
add('SR-04', [(1, 'F1+F4', '一块画着方格的地面；；一块平放的正方形'), (2, 'F4', '分成三行三列'), (3, 'F4', '一块平放的正方形，分成三行三列，九个格子一样大'), (4, 'F4', '亮绿色，略微偏黄'),
              (5, 'F4', '中间的分隔线大约是最外圈边线的两倍粗'), (6, 'F4', '格子里面也是黑色')])
add('SR-05', [(1, 'F1', '九个宝箱'), (2, 'F5', '每个格子的正中间放一个宝箱；；从左到右就排成了三列，每列三个'), (3, 'F5', '每个格子的正中间'), (4, 'F5', '九个宝箱一模一样'),
              (5, 'F5', '朝向也一致：长边沿着画面的左下到右上方向'), (6, 'F5', '前后两个之间只隔着大约四分之一个宝箱的长度'), (7, 'F5', '近的会挡住后一个的一部分')])
add('SR-06', [(1, 'F7', '宝箱下面是一个长方体的箱体'), (2, 'F7', '上面是一个拱起来的箱盖'), (3, 'F7', '箱盖和箱体一样长、一样厚，正好盖在上面'), (4, 'F7', '箱体的长大约是前后厚度的 2 倍'),
              (5, 'F7', '高和厚度一样'), (6, 'F7', '拱起的高度大约是箱体高度的一半'), (7, 'F7', '没有锁扣、把手、箱脚和花纹'), (8, 'F6', '宝箱的每个面都是实心的黑色'),
              (9, 'F6', '会挡住身后的东西，不是能看穿的线框'), (10, 'F6', '线条是边缘清晰的纯色，不发光，没有渐变'), (11, 'F6', '也没有影子')])
add('SR-07', [(1, 'F8', '箱体的每个面都有一圈'), (2, 'F8', '蓝紫色的边框'), (3, 'F8', '粗细大约是箱体高度的二十分之一'), (4, 'F8', '两个面相接的棱上，两条边框并在一起，看上去更粗')])
add('SR-08', [(1, 'F9', '不是光滑的圆弧，而是由六块一样宽的长条平面折成的半圆拱'), (2, 'F9', '从这个角度能看到其中五块'),
              (3, 'F9', '六块一样宽的长条平面；；每块都和宝箱一样长'), (4, 'F9', '相邻两块的边框并成一道粗条，所以箱盖上是顺着长边方向的亮蓝色粗条和黑色长条相间'), (5, 'F9', '亮蓝色（天蓝色）的边框'),
              (6, 'F9+F7', '两端各有一个端面把它封住；；正好盖在上面', '端面把半圆拱的两端封住，底边就是平的、上缘沿着拱面，箱盖又正好盖在箱体上，底边就与箱体端面的顶边相接'),
              (7, 'F9', '端面的边是深蓝色，比长条的亮蓝色更深'), (8, 'F9', '也比箱体的边框更细')])
add('DR-01', [(1, 'M1', '点击任意一个宝箱；；它的箱盖立即向后翻开'), (2, 'M1', '不管点在箱体还是箱盖上，点到黑色的面也算；；点箱体或者翻开的箱盖都行'), (3, 'M1', '立即向后翻开，没有翻动的过程；；箱盖立即合上'),
              (4, 'M1', '鼠标移开后保持打开'), (5, 'M1', '箱盖立即合上，回到最初的样子'), (6, 'M1', '九个宝箱各开各的，互不影响，可以全部打开')])
add('DR-02', [(1, 'M1+M2+F5', '向后翻开；；立在箱体后面，盖口朝着宝箱的正面；；正面朝着画面右下方'), (2, 'M2', '绕着箱体后侧的上边缘翻，底边一直连在箱体上'), (3, 'M2', '转过大约 80 度，差不多竖直地立在箱体后面'), (4, 'M2', '箱体不动，样子也不变')])
add('DR-03', [(1, 'M3', '箱盖里面是空的，翻开后能看到凹进去的内壁'), (2, 'M3', '和外面一样是亮蓝色粗条和黑色长条相间'), (3, 'M3', '两端的端面也跟着一起立起来'),
              (4, 'F6', '宝箱的每个面都是实心的黑色，会挡住身后的东西', '箱盖立起后仍是宝箱的一部分，也会挡住身后的东西')])
add('DR-04', [(1, 'M4', '一个敞着的长方形开口'), (2, 'M4', '四条边都是蓝紫色边框'), (3, 'M4', '往里能看到内壁和箱底，也都是黑色、带蓝紫色边框'), (4, 'M4', '往里能看到内壁和箱底'), (5, 'M4', '箱子里是空的，没有宝物')])
add('DR-05', [(1, 'M5', '画面一直是静止的'), (2, 'M5', '鼠标移到宝箱上没有变化'), (3, 'M5', '点击空地或者黑色背景也没有反应')])


def paragraphs(case):
    d = json.loads((case / 'input.json').read_text(encoding='utf-8'))
    return {tag + b.split('. ', 1)[0]: b.split('. ', 1)[1] for f, tag in (('functional_requirements', 'F'), ('motion_constraints', 'M')) for b in d[f].split('\n\n')}


if __name__ == '__main__':
    case = Path(__file__).resolve().parents[2]
    PARA = paragraphs(case)
    rules = json.loads((case / 'rules_drafts/manual_v1/eval_rules.json').read_text(encoding='utf-8'))
    EV = {f"{r['id']}.{e['id']}": e for r in rules['static_requirements'] + rules['dynamic_requirements'] for e in r['mandatory_evidence']}
    bad = [k for k, (p, q, b) in FS.items() if not all(any(x in PARA[y] for y in p.split('+')) for x in q.split('；；'))]
    print('conditions', len(EV), 'with source', len(FS), 'inferred', [k for k, v in FS.items() if v[2]])
    print('quote not found:', bad, '| no source:', [k for k in EV if k not in FS], '| extra:', [k for k in FS if k not in EV])
