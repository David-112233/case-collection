"""Where each condition comes from in the final input.json: (paragraph, literal quote, inference basis or None).
Step 3 cross-check; build_rules.py will use it in step 4. Self-check: python final_sources.py"""
S = {
 'SR-01.C1': ('F1', '整个页面由八张叠在一起的深绿色纸铺满', None),
 'SR-01.C2': ('F1', '画面正好一屏，不出现滚动条', None),
 'SR-01.C3': ('F1', '整个页面由八张叠在一起的深绿色纸铺满', 'input 只写了纸、底面和一组品牌文字；从宽判，只判明显多出的导航、按钮、文字或图案'),
 'SR-02.C1': ('F2', '透过最里面那个洞，能看到最深处的底面', None),
 'SR-02.C2': ('F2', '中等明度的绿色', None),
 'SR-02.C3': ('F2', '明显比洞口周围那几层很暗的纸亮', None),
 'SR-02.C4': ('F2', '中等明度的绿色', None),
 'DR-01.C1': ('M1', '画面一直是静止的：纸层不会自己漂移', None),
 'DR-01.C2': ('M1', '也不跟着鼠标移动，点击也没有变化', None),
 'SR-03.C1': ('F1', '看上去是一圈套一圈的洞', None),
 'SR-03.C2': ('F1', '八张叠在一起的深绿色纸', None),
 'SR-03.C3': ('F3', '洞的形状接近椭圆', None),
 'SR-03.C4': ('F3', '但不规则，像用手剪出来的', None),
 'SR-03.C5': ('F3', '边线平滑', None),
 'SR-03.C6': ('F3', '不是同一个形状的简单放大', None),
 'SR-03.C7': ('F3', '大致都围着页面中心', None),
 'SR-03.C8': ('F3', '比较均匀，只是略有宽窄', None),
 'SR-03.C9': ('F3', '大约隔着页面宽度的二十分之一', None),
 'SR-03.C10': ('F4', '最里面的洞宽度是页面的四分之一多一点', None),
 'SR-03.C11': ('F4', '高度大约是页面的三分之一', None),
 'SR-03.C12': ('F4', '第二到第五圈洞都完整地露在页面里', None),
 'SR-03.C13': ('F4', '第六圈的上下边正好贴着页面的上下边，左右还留着一段距离', None),
 'SR-03.C14': ('F4', '第七圈的右边刚好到页面右边缘', None),
 'SR-03.C15': ('F4', '第八圈的右边大部分已经在页面外，只在右上角和右下角露出一点弧线', None),
 'SR-03.C16': ('F4', '第七、第八圈比页面还高，上下都被页面边缘裁掉', None),
 'SR-03.C17': ('F4', '窗口变成窄长形时，洞也变成竖长的椭圆', None),
 'SR-04.C1': ('F1', '八张叠在一起的深绿色纸', None),
 'SR-04.C2': ('F5', '往里一张比一张暗', None),
 'SR-04.C3': ('F5', '最外面一张是比较鲜明的深绿色', None),
 'SR-04.C4': ('F5', '最里面一张接近黑色', None),
 'SR-04.C5': ('F5', '每张纸都是均匀的纯色，没有纹理', None),
 'SR-04.C6': ('F5', '没有纹理和描边', None),
 'SR-05.C1': ('F6', '每张纸都在它后面那张纸上投下黑色的阴影，最里面一张的阴影落在底面上', None),
 'SR-05.C2': ('F6', '落在洞的里侧', None),
 'SR-05.C3': ('F6', '黑色的阴影', None),
 'SR-05.C4': ('F6', '边缘柔和，离洞边越远越淡', None),
 'SR-05.C5': ('F6', '洞的上沿下面阴影最深最宽，洞的下沿处最浅', None),
 'SR-06.C1': ('F7', '左边是拼图图标，右边是品牌名“Enrichr”', None),
 'SR-06.C2': ('F7', '分成两行', None),
 'SR-06.C3': ('F7', '左边是拼图图标，右边是品牌名', None),
 'SR-06.C4': ('F7', '每行都水平居中', None),
 'SR-06.C5': ('F7', '品牌文字在页面正中', None),
 'SR-06.C6': ('F7', '浮在所有纸的前面，不被纸挡住', None),
 'SR-06.C7': ('F7', '整行大约占页面宽度的一半', None),
 'SR-06.C8': ('F8+F9', '均匀的亮柠檬黄，略微偏绿；颜色和图标一样', None),
 'SR-06.C9': ('F9', '笔画很粗的无衬线字体；又高又窄的无衬线字体', None),
 'SR-06.C10': ('F7', '文字下面有一层柔和的黑色阴影，略微往下偏', None),
 'SR-06.C11': ('F7', '窗口变窄时文字跟着缩小', None),
 'SR-06.C12': ('F7', '两行都不折行', None),
 'SR-07.C1': ('F8', '主体是方形', None),
 'SR-07.C2': ('F8', '上、左、下三边各凸出一个圆头', None),
 'SR-07.C3': ('F8', '右边凹进去一个圆形缺口', None),
 'SR-07.C4': ('F8', '均匀的亮柠檬黄', '整块均匀的一种颜色，里面就没有图案'),
 'SR-07.C5': ('F8', '没有描边', None),
 'SR-07.C6': ('F8', '和品牌名的大写字母 E 差不多高', None),
 'SR-07.C7': ('F8', '和品牌名上下居中对齐', None),
 'SR-07.C8': ('F8', '中间空出大约半个图标的宽度', None),
 'SR-08.C1': ('F7', '品牌名“Enrichr”', None),
 'SR-08.C2': ('F9', '笔画很粗的无衬线字体', None),
 'SR-08.C3': ('F9', '字母排得比较紧', None),
 'SR-08.C4': ('F9', '从顶部的米白色', None),
 'SR-08.C5': ('F9', '往下渐变到灰绿色', None),
 'SR-09.C1': ('F7', '标语“BUILT IN LAYERS”', None),
 'SR-09.C2': ('F9', '又高又窄的无衬线字体', None),
 'SR-09.C3': ('F9', '字母之间明显拉开', None),
 'SR-09.C4': ('F9', '字母高度大约是品牌名大写字母的一半', None),
 'SR-09.C5': ('F9', '两行之间的间隔比标语自己的字高小', None),
}

if __name__ == '__main__':
    import json, re
    from pathlib import Path
    here = Path(__file__).resolve().parent
    inp = json.loads((here.parents[1] / 'input.json').read_text(encoding='utf-8'))
    P = {}
    for field, prefix in (('functional_requirements', 'F'), ('motion_constraints', 'M')):
        for x in inp[field].split('\n\n'):
            m = re.match(r'(\d+)\. (.+)', x, re.S)
            P[prefix + m[1]] = m[2]
    rules = json.loads((here / 'eval_rules.json').read_text(encoding='utf-8'))
    ids = [f"{r['id']}.{e['id']}" for k in ('static_requirements', 'dynamic_requirements') for r in rules[k] for e in r['mandatory_evidence']]
    assert set(ids) == set(S), set(ids) ^ set(S)
    bad = [(k, q) for k, (ref, quote, _) in S.items() for q in quote.split('；')
           if not any(q in P[x] for x in ref.split('+'))]
    print('conditions', len(S), 'inferred', sum(v[2] is not None for v in S.values()), 'paragraphs unused', set(P) - {x for v in S.values() for x in v[0].split('+')}, 'bad', bad)
