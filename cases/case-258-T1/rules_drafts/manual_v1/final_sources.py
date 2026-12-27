"""Where every condition of eval_rules.json comes from in the condensed input.json (step 3 check, used by step 4).
FS[evidence id] = (paragraph, literal quote, basis). Paragraphs: F1-F11 functional_requirements, M1 motion_constraints.
Quote parts joined by '；；' each occur literally in that paragraph (several paragraphs are joined by '+').
basis is None when the fact is written out, otherwise the inference. LOOSER: input.json now says it more loosely than the
condition; relax the condition in step 4 if the user agrees.
Check: python cases/case-258-T1/rules_drafts/manual_v1/final_sources.py"""
import json
from pathlib import Path

LOOSER = ['SR-06.C3', 'SR-06.C4', 'SR-06.C7']
FS = {}


def add(rid, rows):
    for n, para, quote, *basis in rows:
        for i in (n if isinstance(n, list) else [n]):
            assert f'{rid}.C{i}' not in FS
            FS[f'{rid}.C{i}'] = (para, quote, basis[0] if basis else None)


add('SR-01', [(1, 'F1', '整个页面是纯黑的'), (2, 'F1', '上面只有一片被灯照亮的地面和斜着排成一列的盒子', '页面上只有这些，没有标题、文字和按钮；只判明显多余的内容'),
              (3, 'F2', '整个场景在页面里居中'), (4, 'F2', '大约占四分之三的页面宽度'), (5, 'F2', '高度不到页面的一半'), (6, 'F2', '每个大盒子只有页面宽度的二十分之一左右'),
              (7, 'F2', '页面再宽，场景也不变大'), (8, 'F2', '页面变窄，整个场景等比缩小'), (9, 'F2', '不出现滚动条')])
add('SR-02', [(1, 'F1', '从斜上方'), (2, 'F1', '从斜上方大约 30 度往下看'), (3, 'F1', '近大远小很明显，页面左下是近处，右上是远处')])
add('SR-03', [(1, 'F3', '一块平整的浅灰白色长方形'), (2, 'F3', '长大约是宽的 2.5 倍'), (3, 'F3', '从页面左下伸向右上'), (4, 'F3', '没有厚度'), (5, 'F3', '两条长边都是笔直的'),
              (6, 'F3', '上面那条大约上斜 12 度'), (7, 'F3', '下面那条大约上斜 19 度'), (8, 'F3', '浅灰白色'), (9, 'F4', '最亮的地方接近白色'),
              (10, 'F4', '在橙黄色和珊瑚红色盒子之间，更靠近珊瑚红色的那个', '灯照的位置写明了；场景居中、橙黄色盒子在中央偏左，所以最亮处大致在页面正中略偏上'), (11, 'F4', '向四周慢慢变暗，从灰色一直暗到全黑'), (12, 'F4', '左右两端都隐没在黑暗里，看不到短边'),
              (13, 'F4', '两条长边的中段还是灰色，和黑色背景的分界很清楚'), (14, 'F4', '像被一盏圆形的灯从上方照着', '圆形的灯照出圆形的光，光照不到的地方，边界就是弧形')])
add('SR-04', [(1, 'F5', '布满一样大的浅色小圆点'), (2, 'F5', '一样大'), (3, 'F5', '直径大约是大盒子宽度的五分之一'), (4, 'F5', '边缘柔和'), (5, 'F5', '比周围亮一点'),
              (6, 'F5', '同一行里相邻两点大约隔一个大盒子的宽度'), (7, 'F5', '每四个点的中间还有一个点，交错着排开'),
              (8, 'F5', '平贴着地面', '圆点贴在地面上，从斜上方看就是压扁的椭圆'), (9, 'F5', '跟着地面一起变暗，到两端就看不见了')])
add('SR-05', [(1, 'F1', '四个一样大的大盒子'), (2, 'F7', '从左下到右上依次是鲜亮的橙黄色、鲜亮的珊瑚红色、偏暗的紫红色、接近黑色的深蓝紫色'), (3, 'F7', '沿着地面的长边方向排成一条直线'),
              (4, 'F7', '在地面宽度的正中'), (5, 'F7', '间隔都相等'), (6, 'F7', '相邻两个之间空出大约三个盒子的宽度'), (7, 'F1', '四个一样大的大盒子')])
add('SR-06', [(1, 'F8', '朝向一致，边和地面的边平行'), (2, 'F8', '都有一条竖棱朝着我们，能看到左下和右下两个侧面'),
              ([3, 4], 'F8', '越靠左的盒子，右下那面看上去比左下那面宽得越多'), (5, 'F8', '到最右边的盒子两面就差不多宽了'), (6, 'F8', '橙黄色盒子看上去是直立的'), (7, 'F8', '越往右的盒子看上去越向右歪'),
              (8, 'F8', '棱角分明'), (9, 'F8', '每个盒子只有一种颜色'), (10, 'F8', '三个面的亮度差不多'), (11, 'F8', '每个面都是中间最亮，靠近边缘柔和地暗下去')])
add('SR-07', [(1, 'F9', '三个盒子都是正方体'), (2, 'F9', '盖得严严实实'), (3, 'F9', '两个侧面的正中都有一道横着的柔和暗带'), (4, 'F9', '盒身和盒盖一样高，所以两个侧面的正中'), (5, 'F9', '柔和暗带'),
              (6, 'F7', '鲜亮的珊瑚红色'), (7, 'F7', '偏暗的紫红色'), (8, 'F7', '接近黑色的深蓝紫色'), (9, 'F7', '仍然能看清它的轮廓和三个面')])
add('SR-08', [(1, 'F10', '橙黄色的盒子打开着；；盒盖是'), (2, 'F7', '橙黄色的在页面中央偏左'), (3, 'F7+F10', '鲜亮的橙黄色；；里外都是橙黄色'), (4, 'F10', '盒身是没有顶的方盒'),
              (5, 'F10', '高度是宽度的一半'), (6, 'F10', '放在地面上'), (7, 'F10', '空心方盒', '空心的方盒必然有四面侧壁'), (8, 'F10', '和盒身一样大'), (9, 'F10', '一样深'),
              (10, 'F10', '连在盒身右上方的盒口边上'), (11, 'F10', '向外翻开大约 90 度，竖直立着'), (12, 'F10', '盖口朝着左下方的小盒子'),
              (13, 'F10+F1', '竖直立着，盖口朝着左下方；；从斜上方', '盒盖竖直立着、朝向和盒身一致，从斜上方看，朝上和朝右下的两面侧壁正好露在外面'),
              (14, 'F10', '从盖口能看到盒盖里面靠远处的一面和底部的一面内壁'), (15, 'F10', '转角的地方比较暗')])
add('SR-09', [(1, 'F11+F1', '放在橙黄色盒身的正中；；里面装着一个小盒子'), (2, 'F11', '正中，四周和盒壁留着一样宽的空隙'), (3, 'F11', '一个合着的正方体'), (4, 'F11', '边长大约是大盒子的四分之三'),
              (5, 'F11', '深蓝色，略微偏青'), (6, 'F11', '它比盒口高'), (7, 'F11', '下半截被靠近我们的两面盒壁挡住'), (8, 'F11', '大约露出上半截'),
              (9, 'F11', '盒身的内壁大部分被它挡住，只在左右两侧露出一点'),
              (10, 'F10+F11', '连在盒身右上方的盒口边上；；它比盒口高', '盒盖立在小盒子的右上方、更远的一侧，小盒子又高出盒口，从左下看过去必然挡住盒盖内壁靠左下的一角')])
add('SR-10', [(1, 'F6', '每个大盒子底下都有一圈柔和的黑影'), (2, 'F6', '从盒底四周露出来'), (3, 'F6', '柔和的黑影；；向外大约半个盒子宽就淡没了', '影子柔和、向外逐渐淡没，就没有清晰的轮廓'), (4, 'F6', '紧贴盒子的地方最深'),
              (5, 'F6', '向外大约半个盒子宽就淡没了'), (6, 'F6', '黑影'), (7, 'F6', '影子是半透明的，能透出地面上的圆点')])
add('DR-01', [(1, 'M1', '画面一直是静止的'), (2, 'M1', '鼠标悬停或点击都不会有变化')])


def paragraphs(case):
    d = json.loads((case / 'input.json').read_text(encoding='utf-8'))
    return {tag + b.split('. ', 1)[0]: b.split('. ', 1)[1] for f, tag in (('functional_requirements', 'F'), ('motion_constraints', 'M')) for b in d[f].split('\n\n')}


if __name__ == '__main__':
    case = Path(__file__).resolve().parents[2]
    PARA = paragraphs(case)
    rules = json.loads((case / 'rules_drafts/manual_v1/eval_rules.json').read_text(encoding='utf-8'))
    EV = {f"{r['id']}.{e['id']}": e for r in rules['static_requirements'] + rules['dynamic_requirements'] for e in r['mandatory_evidence']}
    bad = [k for k, (p, q, b) in FS.items() if not all(any(x in PARA[y] for y in p.split('+')) for x in q.split('；；'))]
    print('conditions', len(EV), 'with source', len(FS), 'inferred', [k for k, v in FS.items() if v[2]], 'looser', LOOSER)
    print('quote not found:', bad, '| no source:', [k for k in EV if k not in FS], '| extra:', [k for k in FS if k not in EV])
