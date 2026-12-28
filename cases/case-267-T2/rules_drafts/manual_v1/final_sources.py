"""Where every condition of eval_rules.json comes from in the condensed input.json (step 3 check; build_rules.py takes the sources from here).
FS[evidence id] = (paragraphs, literal quote, basis). Paragraphs: F1-F10 functional_requirements, M1-M6 motion_constraints.
Quote parts joined by '；；' each occur literally in one of the paragraphs (several paragraphs are joined by '+').
basis is None when the fact is written out, otherwise the inference.
Check: python cases/case-267-T2/rules_drafts/manual_v1/final_sources.py"""
import json
import re
from pathlib import Path

FS = {}


def add(rid, rows):
    for n, (para, quote, *basis) in enumerate(rows, 1):
        FS[f'{rid}.C{n}'] = (para, quote, basis[0] if basis else None)


add('SR-01', [
    ('F1', '页面是纯白的'),
    ('F1', '上面只有一个立体的三明治、它在地面上的投影，和旁边的一个提示气泡', '页面上只有这些，没有标题、按钮和别的物体；只判明显多余的内容'),
    ('F1', '不出现滚动条')])
add('SR-02', [
    ('F1', '旁边的一个提示气泡'), ('F3', '气泡在三明治的左上方，和三明治隔开一点'), ('F3', '底边比三明治的最高处略低'), ('F3', '宽度大约是三明治的三分之一'),
    ('F3', '横向椭圆'), ('F3', '宽大约是高的 1.4 倍'), ('F3', '伸出一个朝向三明治的小尖角'), ('F3', '右下边缘伸出一个朝向三明治的小尖角'),
    ('F3', '均匀浅灰色'), ('F3', '没有描边和阴影')])
add('SR-03', [('F3', '写着一行“hover!”'), ('F3', '气泡正中写着'), ('F3', '手写风格的字体'), ('F3', '灰褐色'), ('F3', '大约占气泡宽度的一半')])
add('SR-04', [
    ('F4', '投影在最下面那片面包的下方'), ('F4', '主要偏向页面右下方；；左侧只露出窄窄一条'), ('F4', '越往外越淡，边缘柔和模糊'),
    ('F4', '向右超出面包大约七分之一个面包宽'), ('F4', '浅灰色')])
add('SR-05', [
    ('F2', '三明治大致在页面正中'), ('F2', '宽度大约是页面宽度的四分之一'), ('F2', '高度大约是页面高度的五分之一'),
    ('F2', '页面更宽时，三明治和气泡的大小都不变'), ('F2', '两者作为一个整体随页面宽度等比缩小，相对位置不变')])
add('SR-06', [
    ('F1+F5', '一个立体的三明治；；平时各层叠在一起'), ('F5+F6', '从斜上方看过去；；除了朝上的一面'), ('F6', '有一个角朝着页面下方；；还能看到朝左前和朝右前的两个侧面'),
    ('F5', '上层面包、奶酪、番茄、生菜、下层面包'), ('F5', '从上到下依次是上层面包、奶酪、番茄、生菜、下层面包'), ('F5', '中间三层被盖住，只露出边缘'),
    ('F5', '两片面包没有对齐，上层面包比下层面包往右下歪了'), ('F5', '往右下歪了大约 5 度')])
add('SR-07', [
    ('F6', '两片面包的大小和形状相同'), ('F6', '方形厚片'), ('F6', '圆角的方形厚片'), ('F6', '左前侧面露出的宽度大约是右前侧面的两倍'),
    ('F6', '厚度大约是面包宽度的十分之一'), ('F6', '外缘有一圈很细、颜色更深的面包边'), ('F6', '一圈很细'), ('F7', '上层面包朝上的一面是浅米黄色'),
    ('F7', '靠后的边缘附近略微亮一点'), ('F7', '面包边是浅褐色'), ('F7', '左前侧面是浅桃色'),
    ('F7', '右前侧面略深；；下层面包用同样的配色', '下层面包配色相同，也是右前侧面比左前侧面略深'), ('F7', '两个侧面的颜色在圆角处柔和过渡'),
    ('F7', '用同样的配色，但每个面都再深一点'), ('F7', '它的两个侧面大部分看得见'), ('F7', '朝上的一面只在前面的角和右后方的角各露出一小块')])
add('SR-08', [
    ('F8', '从番茄的左右两侧露出来'), ('F8', '浅绿色'), ('F8', '外缘像波浪一样起伏'), ('F8', '下缘有一条略深的绿色窄边')])
add('SR-09', [
    ('F9', '靠前的一道弧形边缘，中间宽、两头窄'), ('F9', '左右宽度大约是面包的三分之二'), ('F9', '上面一条是鲜红色'), ('F9', '下面一条是暗红色，看得出是一片有厚度的圆片')])
add('SR-10', [
    ('F10', '没有厚度的薄片'), ('F10', '左端伸到面包外面大约十分之一个面包宽'), ('F10', '末端是圆角，略微往下垂'), ('F10', '前缘大致水平'), ('F10', '中间一段向下鼓出一道弧形'),
    ('F10', '右端在上层面包的右下方露出一个圆角'), ('F10', '均匀的亮黄色'), ('F10', '紧贴上层面包下沿的地方有一条柔和的阴影'), ('F10', '这时只看得到一个孔'),
    ('F10', '在靠左的位置'), ('F10', '很小的横向扁椭圆'), ('F10', '透出下面番茄的红色')])
add('DR-01', [
    ('M1', '鼠标移到三明治上，各层立即上下散开'), ('M1', '没有过渡过程；；移开后立即合拢'), ('M1', '鼠标停在散开的三明治上时一直保持'),
    ('M1', '移开后立即合拢，回到原来的样子'), ('M1', '可以反复切换')])
add('DR-02', [('M1', '气泡、投影和下层面包始终不动'), ('M1', '没有自动播放的动画')])
add('DR-03', [
    ('M2', '上面四层都往上移'), ('M2', '总高度大约变成原来的两倍'), ('M2', '从上到下的顺序不变'), ('M2', '这四层互相只遮住靠边的一部分，朝上的面都能看到大半'),
    ('M2', '露出靠前和靠右的一大块')])
add('DR-04', [('M3', '往回转，变成向左下略歪'), ('M3', '右端比原来翘起大约 8 度'), ('M3', '它投在奶酪上的阴影消失')])
add('DR-05', [
    ('M4', '边缘起伏的不规则四边形'), ('M4', '和面包差不多宽'), ('M4', '右端收成一个尖角'), ('M4', '上面有五个孔'), ('M4', '都是横向的扁椭圆'), ('M4', '透出后面的白色背景'),
    ('M4', '左侧从后到前排着三个'), ('M4', '最大的一个在中间偏右'), ('M4', '宽度大约是奶酪宽度的五分之一'), ('M4', '最大的孔后方还有一个细长的小孔')])
add('DR-06', [
    ('M5', '看上去是一个横向的椭圆'), ('M5', '向右下倾斜'), ('M5', '倾斜大约 8 度'), ('M5', '里面是一大块颜色略深的红色椭圆'), ('M5', '正中有一个和外圈同色的心形'),
    ('M5', '和外圈同色'), ('M5', '缺口朝后'), ('M5', '左右两侧各有三粒'), ('M5', '比四周浅一点的粉红色'), ('M5', '小椭圆形的籽'), ('M5', '各排成一列，向外侧弯成弧形')])
add('DR-07', [
    ('M6', '和面包差不多宽'), ('M6', '左低右高'), ('M6', '叶脉的颜色比叶片浅'), ('M6', '主脉从前缘偏左的地方斜向右后方'), ('M6', '主脉左右两侧各分出两条较细的侧脉'), ('M6', '较细的侧脉')])

if __name__ == '__main__':
    case = Path(__file__).resolve().parents[2]
    inp = json.loads((case / 'input.json').read_text(encoding='utf-8'))
    para = {}
    for tag, field in (('F', 'functional_requirements'), ('M', 'motion_constraints')):
        for line in inp[field].split('\n\n'):
            m = re.match(r'(\d+)\. (.+)', line)
            para[tag + m[1]] = m[2]
    rules = json.loads((Path(__file__).parent / 'eval_rules.json').read_text(encoding='utf-8'))
    ids = [f"{r['id']}.{e['id']}" for r in rules['static_requirements'] + rules['dynamic_requirements'] for e in r['mandatory_evidence']]
    assert sorted(ids) == sorted(FS), set(ids) ^ set(FS)
    for k, (ps, quote, _) in FS.items():
        for part in quote.split('；；'):
            assert any(part in para[p] for p in ps.split('+')), (k, part)
    used = {p for ps, _, _ in FS.values() for p in ps.split('+')}
    print(len(FS), 'conditions, inferred', [k for k, v in FS.items() if v[2]], 'paragraphs without a condition', sorted(set(para) - used))
