"""Where each condition comes from in the final input.json: (paragraph, literal quote, inference basis or None).
Step 3 cross-check; build_rules.py will use it in step 4. Self-check: python final_sources.py"""
TWO = '每条杆子都能看到两个长长的面'
S = {
 'SR-01.C1': ('F1', '均匀的亮黄绿色', None),
 'SR-01.C2': ('F1', '均匀的亮黄绿色', None),
 'SR-01.C3': ('F1', '上面只有一个用粗方杆搭成的镂空立方体框架', None),
 'SR-01.C4': ('F1', '左右居中', None),
 'SR-01.C5': ('F1', '上下大致居中', None),
 'SR-01.C6': ('F1', '框架将近有页面的一半高', None),
 'SR-01.C7': ('F1', '页面变宽或变窄，框架的大小都不变', None),
 'SR-01.C8': ('F1', '不出现滚动条', None),
 'SR-02.C1': ('F1', '用粗方杆搭成的镂空立方体框架', None),
 'SR-02.C2': ('F2', '从斜上方正对着立方体的一个角看过去', None),
 'SR-02.C3': ('F2', '外轮廓是一个正六边形', None),
 'SR-02.C4': ('F2', '一个角朝正上方，一个角朝正下方，左右两条边竖直', None),
 'SR-02.C5': ('F2', '没有近大远小', None),
 'SR-02.C6': ('F3', '六条沿着六边形的边', None),
 'SR-02.C7': ('F3', '六条从正中心分别通到六个角', None),
 'SR-02.C8': ('F3', '杆子之间是空的，能看到背景', '六条边和六条通向中心的杆子正好围出六块空当'),
 'SR-03.C1': ('F3', '方杆的截面是正方形', None),
 'SR-03.C2': ('F3', '粗细都一样', None),
 'SR-03.C3': ('F3', '大约有整个框架的六分之一宽', None),
 'SR-03.C4': ('F3', '棱角分明', None),
 'SR-03.C5': ('F4', '没有描边', None),
 'SR-03.C6': ('F4', '也没有阴影', None),
 'SR-04.C1': ('F4', '朝右的面最亮，是番茄红', None),
 'SR-04.C2': ('F4', '朝上的面深一些，是砖红色', None),
 'SR-04.C3': ('F4', '朝左的面最暗，是深红褐色', None),
 'SR-04.C4': ('F4', '只看面朝哪边', None),
 'SR-04.C5': ('F4', '每个面都是干净的纯色', None),
 'SR-05.C1': ('F5', '每条杆子都在正中间断开', None),
 'SR-05.C2': ('F5', '每条杆子都在正中间断开', None),
 'SR-05.C3': ('F5', '剩下的两段仍然在一条直线上', None),
 'SR-05.C4': ('F5', '大约是杆子粗细的五分之二', None),
 'SR-05.C5': ('F5', '十二处断口一样宽', None),
 'SR-05.C6': ('F5', '垂直切掉了一小截', None),
 'SR-05.C7': ('F6', '能看到下段朝上的断面', None),
 'SR-05.C8': ('F6', '能看到右上段朝左的断面', None),
 'SR-05.C9': ('F6', '能看到左上段朝右的断面', None),
 'SR-05.C10': ('F6', '上段压住下段', None),
 'SR-05.C11': ('F6', '左下段压住右上段', None),
 'SR-05.C12': ('F6', '右下段压住左上段', None),
 'SR-06.C1': ('F7', '由三根短杆在角上接成一个整体，没有接缝', None),
 'SR-06.C2': ('F7', '左右两根朝上的面连成一个“∧”形', None),
 'SR-06.C3': ('F4', TWO, '左右两根各有两个可见的长面，一个朝上，另一个就是朝框架内部的侧面；两根在角上接成一体，侧面也在正中相接'),
 'SR-06.C4': ('F7', '向下的那根在它们后面，上端被挡住', None),
 'SR-06.C5': ('F4', TWO, '竖着的杆子能看到的两个长面就是左右两个侧面'),
 'SR-06.C6': ('F7', '向上的那根在最前面，挡住左右两根靠里的一头', None),
 'SR-06.C7': ('F7', '它的两个侧面分别和左右两根的侧面连成一片', None),
 'SR-06.C8': ('F4', TWO, '左右两根除了与竖杆连成一片的侧面，另一个可见的长面就是朝上的面'),
 'SR-06.C9': ('F7', '朝上的面连成一个尖角朝外的“V”形', None),
 'SR-06.C10': ('F7', '伸向中心的一根和向下的一根，朝外的侧面连成一片', None),
 'SR-06.C11': ('F4', TWO, '沿上边的短杆除了朝上的面、向下的短杆除了朝外的侧面，另一个可见的长面都在框架内侧'),
 'SR-06.C12': ('F7', '朝外的侧面连成一片“L”形', None),
 'SR-06.C13': ('F4', TWO, '向上的短杆和沿下边的短杆除了朝外的侧面，另一个可见的长面分别是朝内的侧面和朝上的面'),
 'SR-06.C14': ('F7', '伸向中心的那根在它们后面，靠近转角的一头被挡住', None),
 'SR-07.C1': ('F8', '正中心是一个由六根短杆接成的整体，像一个立体的十字，没有接缝', None),
 'SR-07.C2': ('F8', '它们的棱正好在画面正中的一点相接', None),
 'SR-07.C3': ('F8', '靠近中心的一头被前面三根挡住', None),
 'SR-07.C4': ('F4', TWO, '竖着的杆子能看到的两个长面就是朝左和朝右的侧面'),
 'SR-07.C5': ('F4', TWO, '从斜上方看，左下到右上方向的杆子能看到的是朝上的面和朝右的面'),
 'SR-07.C6': ('F4', TWO, '从斜上方看，左上到右下方向的杆子能看到的是朝上的面和朝左的面'),
}

if __name__ == '__main__':
    import json
    from pathlib import Path
    here = Path(__file__).resolve().parent
    text = json.loads((here.parents[1] / 'input.json').read_text(encoding='utf-8'))['functional_requirements']
    para = {'F' + b.split('. ', 1)[0]: b for b in text.split('\n\n')}
    rules = json.loads((here / 'eval_rules.json').read_text(encoding='utf-8'))
    keys = [f"{r['id']}.{e['id']}" for r in rules['static_requirements'] for e in r['mandatory_evidence']]
    assert list(S) == keys, set(keys) ^ set(S)
    for k, (p, q, _) in S.items():
        assert q in para[p], (k, p, q)
    print(len(S), 'conditions; inferred:', [k for k, v in S.items() if v[2]])
