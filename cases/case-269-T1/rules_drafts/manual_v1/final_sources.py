"""Where every condition of eval_rules.json comes from in the condensed input.json (step 3 check, used by step 4).
FS[evidence id] = (paragraphs, literal quote, basis). Paragraphs: F1-F10 functional_requirements.
Quote parts joined by '；；' each occur literally in one of the paragraphs (several paragraphs are joined by '+').
basis is None when the fact is written out, otherwise the inference.
Check: python cases/case-269-T1/rules_drafts/manual_v1/final_sources.py"""
import json
from pathlib import Path

FS = {}


def add(rid, rows):
    for n, para, quote, *basis in rows:
        assert f'{rid}.C{n}' not in FS
        FS[f'{rid}.C{n}'] = (para, quote, basis[0] if basis else None)


add('SR-01', [
    (1, 'F1', '白色的页面'), (2, 'F1', '页面上只有一幅小小的正方形插画', '页面上只有这幅插画，画里的东西也都列全了；从宽判，只判明显多余的内容'),
    (3, 'F1', '正方形插画'), (4, 'F2', '四个角是圆角，圆角半径大约是边长的十分之一'), (5, 'F2', '天空和海水都铺满到边，超出圆角的部分裁掉'),
    (6, 'F2', '外面没有边框和投影'), (7, 'F1', '插画左右居中'), (8, 'F1', '紧靠页面顶部，上面只留一条很窄的缝'),
    (9, 'F1', '页面变宽或变窄，插画的大小都不变'), (10, 'F1', '边长大约是页面高度的三分之一'), (11, 'F1', '不出现滚动条'),
    (12, 'F2', '其他每个色块都是干净的纯色'), (13, 'F2', '没有描边')])
add('SR-02', [
    (1, 'F3', '蓝天；；天空上深下浅'), (2, 'F3', '均匀的中蓝色'), (3, 'F3', '上面大约一半是均匀的中蓝色，往下才慢慢变浅'),
    (4, 'F3', '到海面附近是浅天蓝色'), (5, 'F3', '空荡荡的蓝天，没有云和太阳')])
add('SR-03', [
    (1, 'F4', '海浪由远到近分三层'), (2, 'F4', '近的压在远的前面'), (3, 'F4', '每一层都从插画的最左边铺到最右边'),
    (4, 'F5', '浪峰在插画从上往下大约五分之三的地方'), (5, 'F5', '浪峰只比远层低一点'), (6, 'F5', '浪峰在插画从上往下大约十分之七的地方'),
    (7, 'F5', '远层：偏紫的亮蓝色'), (8, 'F5', '中层：深蓝色'), (9, 'F5', '近层：接近黑色的藏青色'),
    (10, 'F4', '下凹圆弧；；浪谷是圆的，两个浪谷之间是朝上的尖浪峰'), (11, 'F4', '一排同样大小的下凹圆弧'), (12, 'F4', '同一层的浪峰一样高')])
add('SR-04', [
    (1, 'F5', '每段圆弧大约有插画的十分之一宽'), (2, 'F5', '每段圆弧大约有插画的五分之一宽'), (3, 'F5', '每段圆弧大约有插画的五分之二宽'),
    (4, 'F5', '插画的正中是一个完整的浪谷，左右两边的浪谷被插画边缘切断'), (5, 'F5', '弧形比前两层扁'),
    (6, 'F5', '浪谷以下全是这个藏青色，一直铺到底边')])
add('SR-05', [
    (1, 'F6', '一艘轮船'), (2, 'F6', '船在插画里左右大致居中'), (3, 'F6', '船长大约是插画宽度的十分之七'),
    (4, 'F6', '露出水面的部分连烟囱一起，高度大约是插画的十分之三'), (5, 'F6', '画的是正侧面'), (6, 'F6', '船头朝页面左边'),
    (7, 'F6', '远层的浪在船后面，只在船头和船尾两侧露出来'), (8, 'F6', '中层的浪在船前面，盖住船底'), (9, 'F6', '近层的浪更低，碰不到船')])
add('SR-06', [
    (1, 'F6+F7', '两根烟囱'), (2, 'F7', '并排立在船舱顶上'), (3, 'F7', '大致在舱顶的中间、稍微偏向船尾'),
    (4, 'F7', '中间只隔一条窄缝，大约是一根烟囱宽度的四分之一'), (5, 'F7', '两根一模一样'), (6, 'F7', '高大约是宽的 1.5 倍'), (7, 'F7', '比船舱还高'),
    (8, 'F7', '顶边仍然水平，两侧互相平行'), (9, 'F7', '整根往船尾方向倾斜'), (10, 'F7', '倾斜大约 12 度'), (11, 'F7', '烟囱顶上大约五分之二是鲜红色'),
    (12, 'F7', '下面是黑色'), (13, 'F7', '大约五分之二是鲜红色'), (14, 'F7', '分界线是水平的')])
add('SR-07', [
    (1, 'F6', '从上到下是两根烟囱、一层白色船舱和一条黑色船身'), (2, 'F8', '白色船舱'), (3, 'F8', '大约有船长的五分之三'),
    (4, 'F8', '后面留出一段没有船舱的船身，大约是船长的五分之一'), (5, 'F8', '上窄下宽的梯形'), (6, 'F8', '前后两侧斜得一样多')])
add('SR-08', [
    (1, 'F8', '三个黑色的实心圆形舷窗'), (2, 'F8', '船舱的中段有三个'), (3, 'F8', '排成水平的一行'), (4, 'F8', '在舱高的正中间'), (5, 'F8', '三个一样大'),
    (6, 'F8', '直径大约是舱高的三分之一'), (7, 'F8', '彼此隔开差不多一个舷窗的距离', '两处都隔开同样的距离，间隔就相等'),
    (8, 'F8', '彼此隔开差不多一个舷窗的距离'), (9, 'F8', '圆形舷窗'), (10, 'F8', '黑色的实心')])
add('SR-09', [
    (1, 'F8', '船舱最前面的上半部分还有一个黑色的驾驶室窗'), (2, 'F8', '最前面的上半部分'), (3, 'F8', '前端贴着船舱前面的斜边'),
    (4, 'F8', '横着的细长条；；长大约是高的 3 倍'), (5, 'F8', '高大约是舱高的四分之一'), (6, 'F8', '两端也顺着这条斜边的方向倾斜'), (7, 'F8', '黑色的驾驶室窗')])
add('SR-10', [
    (1, 'F9', '从船头一直贯穿到船尾'), (2, 'F9', '黑色船身'), (3, 'F9', '最前端是一个尖角，前缘从这里向后下方斜着收进水里'), (4, 'F9', '大约 45 度'),
    (5, 'F9', '船尾的边缘是竖直的'), (6, 'F9', '靠船头的一段比后面高出一截'), (7, 'F9', '大约有船长的十分之三'), (8, 'F9', '前后两段的顶边都是水平的'),
    (9, 'F9', '后端用一小段斜线降到后面的高度'), (10, 'F9', '挡住船舱前下方的一角')])
add('SR-11', [
    (1, 'F10', '一条红色饰带；；从船头前缘一直到船尾'), (2, 'F10', '饰带的下边缘是一条水平线'), (3, 'F7+F10', '鲜红色；；和烟囱顶上的红色一样'),
    (4, 'F10', '船头的一段比较粗，大约是后面的 2 倍'), (5, 'F10', '变细的地方上边缘用一小段斜线降下来，和船头那段顶边的斜线方向一致'),
    (6, 'F10', '饰带上面的黑色船身比饰带宽'), (7, 'F10', '下面还有黑色的船底，只在中层的三个浪谷里露出弧形的一块'),
    (8, 'F10', '中层有三个浪峰向上伸到饰带上'), (9, 'F10', '把它隔成四段')])


def paragraphs(case):
    d = json.loads((case / 'input.json').read_text(encoding='utf-8'))
    return {'F' + b.split('. ', 1)[0]: b.split('. ', 1)[1] for b in d['functional_requirements'].split('\n\n')}


if __name__ == '__main__':
    case = Path(__file__).resolve().parents[2]
    PARA = paragraphs(case)
    rules = json.loads((case / 'rules_drafts/manual_v1/eval_rules.json').read_text(encoding='utf-8'))
    EV = {f"{r['id']}.{e['id']}": e for r in rules['static_requirements'] + rules['dynamic_requirements'] for e in r['mandatory_evidence']}
    bad = [k for k, (p, q, b) in FS.items() if not all(any(x in PARA[y] for y in p.split('+')) for x in q.split('；；'))]
    unused = [k for k, (p, q, b) in FS.items() if not all(any(x in PARA[y] for x in q.split('；；')) for y in p.split('+'))]
    print('conditions', len(EV), 'with source', len(FS), 'inferred', [k for k, v in FS.items() if v[2]])
    print('quote not found:', bad, '| paragraph without quote:', unused, '| no source:', [k for k in EV if k not in FS], '| extra:', [k for k in FS if k not in EV])
