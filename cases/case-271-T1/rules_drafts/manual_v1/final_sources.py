"""Where every condition of eval_rules.json comes from in the condensed input.json (step 3 check, used by step 4).
FS[evidence id] = (paragraphs, literal quote, basis). Paragraphs: F1-F8 functional_requirements, M1 motion_constraints.
Quote parts joined by '；；' each occur literally in one of the paragraphs (several paragraphs are joined by '+').
basis is None when the fact is written out, otherwise the inference.
Check: python cases/case-271-T1/rules_drafts/manual_v1/final_sources.py"""
import json
from pathlib import Path

FS = {}


def add(rid, rows):
    for n, para, quote, *basis in rows:
        assert f'{rid}.C{n}' not in FS
        FS[f'{rid}.C{n}'] = (para, quote, basis[0] if basis else None)


add('SR-01', [
    (1, 'F1', '鲜艳的玫红色'), (2, 'F1', '纯色背景，铺满整页'),
    (3, 'F1', '上面只有一个打开的空纸箱', '画面里只有纸箱，没有标题、按钮和别的物体；只判明显多余的内容'), (4, 'F1', '不出现滚动条')])
add('SR-02', [
    (1, 'F1+F3', '一个打开的空纸箱；；箱体是方的'), (2, 'F5', '箱口敞开着'), (3, 'F2', '纸箱左右居中'),
    (4, 'F2', '整个放在页面的上半部分，下面留出一大片空白'), (5, 'F2', '宽度比页面的三分之一略小'),
    (6, 'F2', '纸箱的大小和它到页面顶端的距离都不变'), (7, 'F2', '纸箱的大小和它到页面顶端的距离都不变'),
    (8, 'F2', '窄到手机宽度时，纸箱才等比缩小，两边仍留一点空隙'), (9, 'F3', '箱体的一条竖棱正对着我们，能看到左前、右前两个外侧面'),
    (10, 'F3', '有轻微的近大远小，箱体越往下越窄一点点'), (11, 'F3', '高度只比箱体宽度的一半多一点'),
    (12, 'F3', '箱子上没有胶带、文字和标签'), (13, 'F3', '箱子下面也没有投影')])
add('SR-03', [
    (1, 'F3', '我们从斜上方看这个纸箱，箱体的一条竖棱正对着我们', '从斜上方正对一条竖棱看，两个面的底边必然向中间斜下去，在竖棱下端交成尖角'),
    (2, 'F3', '右前面比左前面略窄一点'), (3, 'F4', '箱体的边没有描边'), (4, 'F4', '箱体外侧和四片箱盖都是柠檬黄和橙黄之间的平滑渐变'),
    (5, 'F4', '左前面和右前面都是左边橙黄、右边柠檬黄')])
add('SR-04', [
    (1, 'F5', '左右长、上下扁的菱形'), (2, 'F3+F5', '箱体的一条竖棱正对着我们；；箱口敞开着', '箱口就是箱体的上沿，前面的角必然落在这条竖棱的顶端'),
    (3, 'F5', '能看到左后、右后两面内壁；；两面内壁之间是一条很细的竖线'), (4, 'F5', '一条很细的竖线，接近黑色'),
    (5, 'F5', '左后内壁的左上端是金黄色，往右下越来越深，经过棕色，到右下角是很深的褐色'), (6, 'F5', '一条看得出来的明暗分界，从箱口后面的角斜向左下，右下方比左上方稍深'),
    (7, 'F5', '右后内壁挨着竖线的一侧是深棕色，往右慢慢变浅，到最右端是橙黄色'), (8, 'F5', '看不到箱底')])
add('SR-05', [
    (1, 'F6', '箱口的四条边各连着一片向外翻开的箱盖，左前、右前、左后、右后各一片'), (2, 'F6', '紧紧贴在一起'), (3, 'F6', '每片都是平整的四边形'),
    (4, 'F6', '根部和箱口的边一样长'), (5, 'F6', '四周有一圈很细的灰色线'),
    (6, 'F6', '相邻的箱盖互不相连，中间张开一个 V 形的空隙；；后面、左侧和右侧的空隙里露出玫红色背景'),
    (7, 'F4', '四片箱盖都是柠檬黄和橙黄之间的平滑渐变'), (8, 'F7+F8', '右后那片的左边是柠檬黄，往右渐变到橙黄；；左前那片的左边是柠檬黄，往右渐变到橙黄'),
    (9, 'F7', '左后那片的根部是柠檬黄，往上渐变到顶端的橙黄'), (10, 'F8', '右前那片的根部是橙黄，往外渐变到外沿的柠檬黄')])
add('SR-06', [
    (1, 'F7', '后面两片斜着向上、向外翻起，立在箱口后面'), (2, 'F7', '顶端差不多一样高'), (3, 'F7', '都是靠中间的角最高，往外侧斜下去'),
    (4, 'F6', '伸出的长度大约是箱体边长的一半')])
add('SR-07', [
    (1, 'F8', '前面两片向外翻过了水平，外沿微微下垂，挡住左前面和右前面的上部'), (2, 'F8', '每侧伸出大约箱体宽度的四分之一'),
    (3, 'F8+F6', '不挡中间的竖棱；；前面的空隙里露出那条竖棱')])
add('DR-01', [(1, 'M1', '页面一打开，纸箱就是箱盖翻开的样子，画面一直静止，没有任何动画'), (2, 'M1', '鼠标移上去或点击也没有变化')])


def paragraphs(case):
    d = json.loads((case / 'input.json').read_text(encoding='utf-8'))
    return {tag + b.split('. ', 1)[0]: b.split('. ', 1)[1] for f, tag in (('functional_requirements', 'F'), ('motion_constraints', 'M')) for b in d[f].split('\n\n')}


if __name__ == '__main__':
    case = Path(__file__).resolve().parents[2]
    PARA = paragraphs(case)
    rules = json.loads((case / 'rules_drafts/manual_v1/eval_rules.json').read_text(encoding='utf-8'))
    EV = {f"{r['id']}.{e['id']}": e for r in rules['static_requirements'] + rules['dynamic_requirements'] for e in r['mandatory_evidence']}
    bad = [k for k, (p, q, b) in FS.items() if not all(any(x in PARA[y] for y in p.split('+')) for x in q.split('；；'))]
    unused = [k for k, (p, q, b) in FS.items() if not all(any(x in PARA[y] for x in q.split('；；')) for y in p.split('+'))]
    print('conditions', len(EV), 'with source', len(FS), 'inferred', [k for k, v in FS.items() if v[2]])
    print('quote not found:', bad, '| paragraph without quote:', unused, '| no source:', [k for k in EV if k not in FS], '| extra:', [k for k in FS if k not in EV])
