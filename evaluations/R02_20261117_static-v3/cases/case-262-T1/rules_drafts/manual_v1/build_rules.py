"""Build eval_rules.json and the listing part of review.md for case-262.
Rules were derived from input_full.json (step 2, input_full_refs); after step 4 every condition cites the final input.json
(source_refs F1-F9, see final_sources.py), literally or as an inference with its basis.
Run from the repo root: python cases/case-262-T1/rules_drafts/manual_v1/build_rules.py"""
import hashlib, json, re
from pathlib import Path

from final_sources import S

CASE = Path(__file__).resolve().parents[2]
OUTDIR = CASE / 'rules_drafts' / 'manual_v1'
INPUT = CASE / 'input_full.json'
FINAL = CASE / 'input.json'
inp = json.loads(INPUT.read_text(encoding='utf-8'))
FR = 'functional_requirements'
assert not inp['motion_constraints'] and not inp['forbidden']
ITEMS = {}
for line in inp[FR].splitlines():
    m = re.match(r'(\d+(?:\.\d+)+) (.+)', line)
    if m:
        ITEMS[m[1]] = m[2]
HEADINGS = {'2.3', '2.4'}  # section titles without content

JM = ['j', 'm']
ALL = ['1280×800', '1920×1080', '500×800']
VP = {
    'wide': ('1280×800 默认状态截图。', ['wide']),
    'zoom': ('1280×800 默认状态截图；给 Judge 附相关部位的 3 倍放大截图。', ['wide']),
    'tall': ('1920×1080 默认状态截图。', ['tall']),
    'big': ('2560×1440 与 1920×1080 默认状态截图，比较海报大小。', ['tall', 'big']),
    'narrow': ('500×800 默认状态截图。', ['narrow']),
    'scale': ('1280×800 与 500×800 默认状态截图，比较相对大小和位置。', ['wide', 'narrow']),
    'vc': ('1920×1080 与 500×800 默认状态截图。', ['tall', 'narrow']),
    'all': ('1280×800、1920×1080、500×800 三个视口的默认状态截图。', ['wide', 'tall', 'narrow']),
}
MERGE = '合为一条，只判一次、定一档：先按评分细则 §6 的轻中重定义定档，出错成员数只决定档内低/中/高段。'
P, PJ, J = 'program', 'program+judge', 'judge'
KIND = {P: 'computed_or_geometry', PJ: 'geometry_or_color_with_visual', J: 'screenshot_visual'}
R, KEYS = [], {}


def req(rid, desc, target, typ='element'):
    R.append({'id': rid, 'dimension': 'static', 'type': typ, 'description': desc, 'target': target,
              'source_fields': [FR], 'mandatory_evidence': []})


def ev(ref, quote, check, decider, vp='wide', target=None, members=None, note=None, key=None):
    """ref: input_full item numbers joined by +; quote: literal text inside the first item."""
    r = R[-1]
    refs = ref.split('+')
    assert all(x in ITEMS for x in refs) and quote in ITEMS[refs[0]], (r['id'], ref, quote)
    when, samples = VP[vp]
    target = target or r['target']
    e = {'id': f"C{len(r['mandatory_evidence']) + 1}", 'mandatory': True, 'source': 'input', 'source_fields': [FR],
         'source_refs': refs, 'source_quote': quote, 'target': target, 'applies_when': when,
         'check': check + (MERGE if members else ''), 'kind': KIND[decider], 'decider': decider,
         'viewport': samples[0], 'state': 'default', 'required_objects': [target], 'sample_viewports': samples}
    if members:
        e['member_scoring'] = 'one_evidence_multiple_members'
        e['members'] = members
    if note:
        e['note'] = note
    r['mandatory_evidence'].append(e)
    if key:
        assert key not in KEYS
        KEYS[key] = f"{r['id']}.{e['id']}"


# ================================================================ M1 page
req('SR-01', '页面与海报', 'page', 'region')
ev('1.2', '均匀的纯黑色', '海报以外的页面背景为均匀的纯黑色；深灰、其他颜色或带渐变、图案不满足。', PJ, 'tall')
ev('1.3', '水平、垂直都居中', '海报在页面中水平居中，左右两侧的黑色一样宽。海报占满页面宽度时视为居中。', P, 'all', members=ALL)
ev('1.3', '水平、垂直都居中', '海报在页面中垂直居中，上下的黑色一样高。', P, 'vc', members=['1920×1080', '500×800'])
ev('1.4', '高度约为宽度的 1.4 倍', '海报是竖放的长方形，高度约为宽度的 1.4 倍；接近正方形、横版或明显更细长不满足。', P, 'all', members=ALL)
ev('1.5', '海报高度正好等于页面高度，上下不留空', '1280×800 下海报从页面顶边一直到底边，上下没有黑边，也没有被切掉。', P)
ev('1.5', '海报四周都露出黑色背景，上下各只有窄窄一条', '1920×1080 下海报上下各露出窄窄一条黑色；上下不留空，或黑边明显很宽不满足。', P, 'tall')
ev('1.5', '页面再大，海报也不再变大', '页面从 1920×1080 变到 2560×1440 时，海报大小不变；跟着变大不满足。', P, 'big')
ev('1.5+1.6', '页面比海报窄时，海报连同字母和小字一起等比缩小到放得下', '500×800 下整张海报缩小到页面宽度以内，左右没有被切掉；海报被切掉一部分不满足。', P, 'narrow')
ev('1.5', '海报连同字母和小字一起等比缩小', '页面从 1280×800 变到 500×800 时，三个大字母和小字相对海报的大小、位置和换行都不变；字母或小字大小固定、重新换行或挪位不满足。海报本身没有缩小由上一条判，本条不看。', PJ, 'scale', members=['大字母', '小字'])
ev('1.6', '上下、左右都不能滚动', '页面不出现滚动条，用鼠标滚轮和键盘都滚不动，上下、左右都一样。', P, 'all', members=ALL)
ev('1.7', '正红色，很鲜艳', '海报底色为鲜艳的正红色；暗红、橙红、粉红或其他色系不满足。', PJ, target='poster')
ev('1.7+1.8', '均匀的正红色', '海报底色是均匀的一种红色，没有渐变、纹理或做旧效果。', PJ, target='poster')
ev('1.8', '海报四角为直角', '海报的四个角都是直角，没有圆角。', PJ, 'tall', target='poster', members=['左上角', '右上角', '左下角', '右下角'])
ev('1.8', '没有边框', '海报四周没有另加的边框或描边。', PJ, 'tall', target='poster')
ev('1.1', '没有其他文字、图案和按钮', '除三个大字母和四组小字外，页面上没有明显多出来的内容，如多余的文字、图标、图案或按钮。', PJ)

# ================================================================ M2 letters j, m
req('SR-02', '灰白字母 j 和 m 的共同样式与排布', 'letters.jm')
ev('1.1+2.1', '三个巨大的小写字母', '海报上有灰白色的小写字母 j 和 m，各一个，都认得出来；缺字、写成大写或认不出不满足。被海报边缘切掉的部分不算缺。', PJ, members=JM, key='jm')
ev('2.1', '无衬线的小写字母', '两个字母都是无衬线体；衬线体、手写体或像素字不满足。', J, members=JM)
ev('2.1', '竖笔宽度约为海报宽度的七分之一', '竖笔特别粗，约为海报宽度的七分之一；不到十分之一，或超过五分之一不满足。', PJ, members=JM)
ev('2.1', '两个字母的竖笔一样粗', 'j 的竖笔与 m 的两条竖笔粗细大致相同。', PJ)
ev('2.1', '灰白色，略微偏绿', '两个字母为很浅的灰白色，可以略微偏绿；纯白、明显的灰色、米黄色或其他色系不满足。', PJ, members=JM)
ev('2.1+1.8', '均匀的灰白色', '两个字母的灰白色是均匀的一种颜色，没有渐变、纹理或深浅分面。', PJ, members=JM)
ev('1.8', '没有渐变、描边、阴影和纹理', '两个字母的边缘清晰，没有另加的描边或轮廓线。', J, 'zoom', members=JM)
ev('1.8', '没有渐变、描边、阴影和纹理', '两个字母没有投影、内阴影或发光。', J, 'zoom', members=JM)
ev('2.2', '两者之间隔着一条竖直的红色空隙', 'j 在左、m 在右，两者之间有一条竖直的红色空隙；顺序颠倒、两个字母相碰或叠在一起不满足。', PJ, key='gap')
ev('2.2', '宽度约为竖笔宽度的一半多一点', '空隙的宽度约为竖笔宽度的一半多一点；只剩一条细缝，或比一条竖笔还宽不满足。', PJ)
ev('2.2', 'm 的左竖笔顶端与 j 的竖笔顶端在同一高度', 'm 的左竖笔顶端与 j 的竖笔顶端大致在同一高度；一眼看出高低不满足。', PJ)

req('SR-03', '字母 j', 'letter.j')
ev('2.3.1', '上方的一个点', 'j 的竖笔上方有一个点。', PJ, key='dot')
ev('2.3.2', '接近正方形的直角方块，不是圆点', 'j 的点是接近正方形的直角方块；圆点、圆角方块或明显的长条不满足。', PJ)
ev('2.3.2', '与竖笔同宽', '点的宽度与竖笔大致相同。', PJ)
ev('2.3.2', '左右边缘对齐', '点在竖笔的正上方，没有向左或向右错开。只看左右位置，宽度不同由上一条判。', PJ)
ev('2.3.2', '顶端约在海报从上往下四分之一不到的位置', '点的顶端在海报从上往下约四分之一的位置；不到六分之一，或超过三分之一不满足。', PJ)
ev('2.3.2', '高度约为点高度的三分之二', '点与竖笔之间隔着一段红色，高度约为点高度的三分之二；两者相碰、只剩细缝，或隔开超过一个点的高度不满足。', PJ)
ev('2.3.3', '与海报左边缘的距离约为竖笔宽度的一半多一点', 'j 的竖笔靠近海报左侧，与左边缘的距离约为竖笔宽度的一半多一点；贴住左边缘，或距离超过一条竖笔的宽度不满足。', PJ)
ev('2.3.3', '顶端平直', 'j 的竖笔顶端是水平切平的；斜切、圆头不满足。', J)
ev('2.3.3', '约在海报从上往下五分之二的位置', 'j 的竖笔顶端约在海报从上往下五分之二的位置；不到三分之一，或超过一半不满足。', PJ)
ev('2.3.4+2.3.1', '竖笔下端向左下方弯成弧形，越过竖笔的左边缘继续向左', 'j 的竖笔下端向左弯成一个弧形的钩，钩越过竖笔的左边缘；没有弯钩、折角而不是弧形，或弯向右边不满足。', J, key='hook')
ev('2.3.4', '末端被海报左边缘竖直切断，黑色背景上看不到它', 'j 的弯钩一直伸到海报左边缘，在那里被竖直切断；在海报里就收了尾，或伸出海报、露在黑色背景上不满足。', PJ)
ev('2.3.4+2.2', '弯钩的最低处接近海报底边，只留一条窄窄的红色', 'j 弯钩的最低处接近海报底边，下面只留一条窄窄的红色；被底边切掉，或下面空出一大片红色不满足。', PJ)

req('SR-04', '字母 m', 'letter.m')
ev('2.4.1', '左竖笔、中竖笔和两个拱', 'm 能看到左竖笔、中竖笔和它们上方向右的两个拱；缺少其中任何一部分不满足。第三条竖笔由最后一条判。', PJ, members=['左竖笔', '中竖笔', '第一个拱', '第二个拱'], key='m_parts')
ev('2.4.2', '左端约在海报从左往右十分之三的位置', 'm 的左端约在海报从左往右十分之三的位置；不到五分之一，或超过五分之二不满足。', PJ)
ev('2.4.2', '高度约为海报高度的五分之二多一点', 'm 很大，高度约为海报高度的五分之二多一点；不到三分之一，或超过五分之三不满足。', PJ)
ev('2.4.2+2.2', '底端约在六分之五的位置', 'm 的底端约在海报从上往下六分之五的位置；高于四分之三，或贴到海报底边不满足。', PJ)
ev('2.4.3', '左竖笔和中竖笔的底端平直', 'm 两条竖笔的底端是水平切平的；斜切、圆头或带脚不满足。', J, members=['左竖笔', '中竖笔'])
ev('2.4.3', '两条竖笔之间的红色空档约为竖笔宽度的 1.5 倍', 'm 两条竖笔之间的红色空档约为竖笔宽度的 1.5 倍；比竖笔还窄，或超过竖笔宽度的两倍不满足。', PJ)
ev('2.4.3', '左竖笔的顶端平直，转角为直角', 'm 的左竖笔顶端是水平切平的，转角为直角；斜切或圆角不满足。', J)
ev('2.4.4', '拱顶为圆弧', 'm 的两个拱都是圆弧形；尖顶、平顶或方角的拱不满足。', J, members=['第一个拱', '第二个拱'])
ev('2.4.4', '两个拱大小、形状基本相同', 'm 的两个拱高度和弧度基本相同，只比较海报里看得到的部分。', J)
ev('2.4.4', '略高于左竖笔的顶端', 'm 的拱顶比左竖笔的顶端略高一点；比左竖笔低，或高出一大截不满足。', PJ, 'zoom')
ev('2.4.4', '各有一个向下的红色尖形缺口', 'm 的左竖笔与第一个拱之间、两个拱之间的上沿各有一个向下的尖形红色缺口；上沿连成一条平线，没有缺口不满足。', J, 'zoom', members=['左竖笔与第一个拱之间', '两个拱之间'])
ev('2.4.5+2.4.1+2.4.2', '第二个拱刚过拱顶就被海报右边缘竖直切断，黑色背景上看不到它', 'm 的第二个拱一直伸到海报右边缘，过了拱顶不远就被竖直切断，看不到第三条竖笔；没伸到右边缘、露出第三条竖笔，或伸出海报露在黑色背景上不满足。', PJ)

# ================================================================ M3 letter a
req('SR-05', '黑色字母 a 的字形、位置与颜色', 'letter.a')
ev('1.1+3.2+3.5', '三个巨大的小写字母', '海报上有一个巨大的小写字母 a，叠在 j 和 m 的位置上，从露出的部分能认出是 a；没有 a，或认不出不满足。', PJ, key='a')
ev('3.1', '均匀的黑色', 'a 为黑色；灰色、深红或其他颜色不满足。', PJ)
ev('3.1+1.8', '均匀的黑色', 'a 是均匀的一种颜色，没有渐变、纹理或半透明叠色。', PJ)
ev('1.8', '没有渐变、描边、阴影和纹理', 'a 的边缘清晰，没有另加的描边或轮廓线。', J, 'zoom')
ev('1.8', '没有渐变、描边、阴影和纹理', 'a 没有投影、内阴影或发光。', J, 'zoom')
ev('3.2', '无衬线的小写字母', 'a 是无衬线体；衬线体、手写体或像素字不满足。', J)
ev('3.2', '笔画与 j、m 差不多粗', 'a 的笔画与 j、m 的竖笔差不多粗；明显更细，或明显更粗不满足。', PJ)
ev('3.2', '上方有弯钩、下方有圆肚的双层写法', 'a 是双层写法，上方有弯钩，下方有圆肚；写成一个圆圈加一条竖线不满足。', J)
ev('3.3', '高度与 m 接近', 'a 的高度与 m 接近；明显比 m 高或矮不满足。', PJ)
ev('3.3', '上下位置也与 m 大致相同', 'a 与 m 上下大致对齐，没有整体偏高或偏低。', PJ)
ev('3.3+3.6', '左端在 j 的竖笔里，紧贴竖笔的左边缘', 'a 的左端落在 j 的竖笔里，几乎碰到竖笔的左边缘；离左边缘明显空出一块灰白色，或超出竖笔左边缘被切掉一大块不满足。', PJ, 'zoom')

req('SR-06', 'a 透过 j 和 m 露出来的效果', 'overlap', 'relation')
ev('3.4', 'j 与 m 之间的空隙、m 第一个拱下方的空档都是完整的红色，看不到 a', '黑色只出现在 j 和 m 的笔画里；j 与 m 之间的空隙、m 第一个拱下方的空档都是完整的红色，露出黑色不满足。', PJ, members=['j 与 m 之间的空隙', 'm 第一个拱下方的空档'])
ev('3.5', '笔画的弧线隔着红色空隙仍能接上', 'j 竖笔里和 m 左竖笔里的黑色是同一个 a 的两部分：弯钩和圆肚的弧线隔着红色空隙顺着延伸，能对得上；上下错位，或像两个不相干的图形不满足。', J)
ev('3.6', '黑色分上下两块', 'j 的竖笔里有上下两块黑色，中间隔着灰白色；只有一块、连成一片，或块数更多不满足。', PJ, key='j_blocks')
ev('3.6', '左侧为圆弧', 'j 竖笔里两块黑色的左侧都是向左鼓的圆弧；直边或尖角不满足。', J, 'zoom', members=['上面一块', '下面一块'])
ev('3.6', '下端水平切平', 'j 竖笔里上面一块黑色的下端是水平切平的；圆头或斜切不满足。', J, 'zoom')
ev('3.6', '下面一块是圆肚的左半边，更高更大', 'j 竖笔里下面一块黑色比上面一块更高更大。', PJ)
ev('3.7', '黑色分三段', 'm 的左竖笔里有上、中、下三段黑色，之间隔着两块灰白色；段数不对或连成一片不满足。', PJ, key='m_blocks')
ev('3.7', '中间一条左低右高的斜带', 'm 左竖笔里中间那段黑色是一条左低右高的斜带；水平或左高右低不满足。', J, 'zoom')
ev('3.7', '竖笔底端的右角为灰白色，不是黑色', 'm 左竖笔底端的右角是一小块灰白色；整个底端都是黑色，或整个底端都是灰白色不满足。', PJ, 'zoom')
ev('3.8', '左半边为黑色，右半边为灰白色', 'm 的第一个拱大约左半边为黑色、右半边为灰白色；整个拱同一种颜色，或黑色只占一小角不满足。', PJ, key='arch')
ev('3.8', '分界是一条向右下方弯的弧线', 'm 第一个拱里黑白的分界是一条向右下方弯的弧线；竖直或笔直的分界不满足。', J, 'zoom')
ev('3.9+3.4', 'j 的点和弯钩、m 的中竖笔和第二个拱都是完整的灰白色', 'j 的点和弯钩、m 的中竖笔和第二个拱都是完整的灰白色，里面没有黑色。', PJ, members=['j 的点', 'j 的弯钩', 'm 的中竖笔', 'm 的第二个拱'])

# ================================================================ M4 text
req('SR-07', '小字的排布', 'texts')
ev('4.1', '四组，每组两行', '小字分成四组，每组两行；缺组、并成一组，或一组不是两行不满足。只看分组和换行，文字对错由 SR-08 判。', PJ, key='texts')
ev('4.1', '前三组在海报右上部、m 的上方，从上到下排列', '前三组在海报的右上部、m 的上方，从上到下依次为演出名称、时间、地点；位置或顺序不对不满足。', PJ, members=['第一组', '第二组', '第三组'])
ev('4.1', '第四组单独在海报右下部、m 的下方', '第四组单独在海报的右下部、m 的下方。', PJ)
ev('4.2', '八行全部右对齐，右边缘在同一条竖线上', '八行小字都是右对齐，右边缘在同一条竖线上；左对齐、居中或参差不齐不满足。', P)
ev('4.2', '与海报右边缘的距离约为海报宽度的十八分之一', '小字的右边缘与海报右边缘之间留有约为海报宽度十八分之一的空；贴住边缘，或超过海报宽度的十分之一不满足。', P)
ev('4.3', '同组两行靠得很近', '同一组的两行紧挨着，明显比组与组之间近；拉开得像两组不满足。', P, members=['第一组', '第二组', '第三组', '第四组'])
ev('4.3', '前三组之间的空白大致相等', '第一、二组之间与第二、三组之间的空白大致相等。', P)
ev('4.3', '约为两行字的高度', '前三组之间的空白约为两行字的高度；不到一行字，或超过四行字不满足。', P, members=['第一、二组之间', '第二、三组之间'])
ev('4.3', '第一组的上方留有约为海报高度十分之一的空白', '第一组上方的空白约为海报高度的十分之一；几乎贴着顶边，或超过六分之一不满足。', P)
ev('4.3', '第四组的下方留白比它略小', '第四组靠近海报底边，下方的空白比第一组上方的略小；比第一组上方的大，或几乎贴着底边不满足。', P)
ev('4.6', '不碰到三个大字母', '小字都落在红色底面上，没有压到或碰到三个大字母。', PJ)

req('SR-08', '小字的文案与样式', 'texts.content')
CASE_NOTE = '大小写由“全部小写”一条判，本条不看。'
ev('4.4.1+4.4', '“47 promotions presents”“the jam”', '第一组两行依次为“47 promotions presents”“the jam”，逐字一致。' + CASE_NOTE, P)
ev('4.4.2+4.4', '“friday / july 15, 1977”“from 9:00 pm to 1:00am”', '第二组两行依次为“friday / july 15, 1977”“from 9:00 pm to 1:00am”，数字、标点和空格一致。' + CASE_NOTE, P)
ev('4.4.3+4.4', '“at clouds disco”“west tollcross, edinburgh”', '第三组两行依次为“at clouds disco”“west tollcross, edinburgh”，逐字一致。' + CASE_NOTE, P)
ev('4.4.4+4.4', '“with special guests”“the rezillos & the jolt / £1.50”', '第四组两行依次为“with special guests”“the rezillos & the jolt / £1.50”，数字和符号一致。' + CASE_NOTE, P)
ev('4.4', '全部小写', '小字在画面上全部显示为小写字母；出现大写不满足。', PJ, members=['第一组', '第二组', '第三组', '第四组'])
ev('4.5', '无衬线字体', '小字都是无衬线字体；衬线体、手写体不满足。不判具体是哪种字体。', J, members=['第一组', '第二组', '第三组', '第四组'])
ev('4.5', '较粗', '小字都是较粗的字重；常规或更细的字重不满足。', PJ, members=['第一组', '第二组', '第三组', '第四组'])
ev('4.5', '八行的字体、字号、粗细和颜色都相同', '八行小字字号相同；有的行明显更大或更小不满足。', P)
ev('4.5', '字号约为海报高度的五十分之一', '小字很小，字号约为海报高度的五十分之一；超过三十分之一，或小到不足八十分之一不满足。各行字号不同时看多数行。', P)
ev('4.5', '颜色为黑色', '小字都是黑色；白色、灰白色或其他颜色不满足。', PJ, members=['第一组', '第二组', '第三组', '第四组'])

# ================================================================ assemble
final = json.loads(FINAL.read_text(encoding='utf-8'))
PARA = {'F' + b.split('. ', 1)[0]: b for b in final[FR].split('\n\n')}
assert list(S) == [f"{r['id']}.{e['id']}" for r in R for e in r['mandatory_evidence']]
for r in R:
    for e in r['mandatory_evidence']:
        para, quote, basis = S[f"{r['id']}.{e['id']}"]
        assert quote in PARA[para], (r['id'], e['id'], quote)
        e['input_full_refs'] = e['source_refs']
        e['source_refs'], e['source_quote'] = [para], quote
        e['source_basis'] = ('推断：' + basis) if basis else '明确写出'
EV = {f"{r['id']}.{e['id']}": e for r in R for e in r['mandatory_evidence']}
used = {x for e in EV.values() for x in e['input_full_refs']}
assert set(ITEMS) - used == HEADINGS, sorted(set(ITEMS) - used)


def ids(*rids, skip=()):
    return [k for k in EV if k.split('.')[0] in rids and k not in skip]


def pre(up, down, when):
    assert all(k in EV for k in [up, *down]) and up not in down
    return {'upstream': up, 'object': EV[up]['target'], 'viewport': 'wide', 'downstream': down, 'when': when}


A_ANY = ['SR-06.C1', 'SR-06.C12']  # still observable without the a
prerequisites = [
    pre(KEYS['jm'], ids('SR-02', 'SR-03', 'SR-04', 'SR-06', skip=[KEYS['jm']]) + ['SR-05.C11'], '确认缺少 j 或 m 时，只阻断与该字母有关的条件和成员'),
    pre(KEYS['dot'], [f'SR-03.C{i}' for i in range(2, 7)], '确认 j 没有点'),
    pre(KEYS['hook'], ['SR-03.C11', 'SR-03.C12'], '确认 j 没有弯钩'),
    pre(KEYS['m_parts'], ['SR-04.C5', 'SR-04.C6', 'SR-04.C8', 'SR-04.C9', 'SR-04.C10', 'SR-04.C11', 'SR-04.C12', 'SR-06.C10', 'SR-06.C11', 'SR-06.C12'], '确认 m 缺少某一部分时，只阻断与该部分有关的条件和成员'),
    pre(KEYS['a'], ids('SR-05', 'SR-06', skip=[KEYS['a'], *A_ANY]), '确认没有 a'),
    pre(KEYS['texts'], ids('SR-07', 'SR-08', skip=[KEYS['texts']]), '确认缺少某组或某行小字时，只阻断与它有关的条件和成员'),
]
assert '完整的灰白色' in EV['SR-06.C12']['check']
MODULES = [
    {'id': 'M1', 'name': '页面整体', 'cap': 1.0, 'requirements': ['SR-01']},
    {'id': 'M2', 'name': '灰白字母 j 和 m', 'cap': 3.5, 'requirements': ['SR-02', 'SR-03', 'SR-04']},
    {'id': 'M3', 'name': '黑色字母 a', 'cap': 4.0, 'requirements': ['SR-05', 'SR-06']},
    {'id': 'M4', 'name': '小字', 'cap': 1.5, 'requirements': ['SR-07', 'SR-08']},
]
assert sum(m['cap'] for m in MODULES) == 10
assert sorted(x for m in MODULES for x in m['requirements']) == sorted(r['id'] for r in R)

rules = {
    'schema_version': 'semantic-eval-rules/3.0',
    'case_id': 'case-262',
    'tier': 'T1',
    'rule_status': 'FROZEN_BY_USER_INSTRUCTION',
    'freeze': {'status': 'FROZEN_BY_USER_INSTRUCTION', 'date': '2026-12-27', 'by': 'user', 'user_words': '冻结，做到自检停',
               'before_outputs': True, 'ground_truth_sha256': hashlib.sha256((CASE / 'ground_truth.html').read_bytes()).hexdigest(),
               'note': '用户 2026-12-27 确认冻结 GT、input.json、规则和模块上限；冻结时还没有任何模型输出。生成模型输出之前，GT 自检若发现规则有错可以改并记录（用户 2026-12-27，AGENTS.md 4.5）；生成之后不再改。'},
    'input_sha256': hashlib.sha256(FINAL.read_bytes()).hexdigest(),
    'input_source': {'path': 'input.json', 'status': 'final_input',
                     'note': '条件最初由完整版 input_full.json 推出（各条 input_full_refs）；第四步一致性检查后（用户 2026-12-27“都按清单改”），来源改为最终 input.json 的段落（F1–F9）。'},
    'output_contract_ref': 'scripts/eval_rules_generation/preparation/output_contract_v2.json',
    'scoring_policy_ref': 'scripts/eval_rules_generation/preparation/evaluation_policy_v2.json#/scoring_policy',
    'severity_anchor_ref': 'scripts/eval_rules_generation/preparation/severity_anchors_v1_1.json',
    'source_policy': {
        'requirements': 'input.json 的全部需求（逐条由 input_full.json 展开），每个能独立失败的事实一条；不加常识条件。forbidden 为空，没有题目专属门禁。',
        'gt': 'ground_truth.html 不作要求来源；第四步已用于核对。',
        'model_outputs': '尚无本案模型输出。',
    },
    'render_baseline': {
        'status': 'DRAFT',
        'viewports': {'wide': {'width': 1280, 'height': 800}, 'tall': {'width': 1920, 'height': 1080},
                      'big': {'width': 2560, 'height': 1440}, 'narrow': {'width': 500, 'height': 800},
                      'note': '海报的大小、居中、缩放和滚动用到其他视口；字母和小字都在 1280×800 的截图上判。'},
        'browser_args': ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
        'detail_crops': 'j 的竖笔、m 的左竖笔和第一个拱、m 的上沿缺口，给 Judge 附 3 倍放大截图。',
        'resources': 'JS 开启；允许外部字体。',
    },
    'measure_policy': {
        'left_right': '左右、上下都指画面方向。',
        'approximate': '“约”和比例按清楚可辨的差别判，看得出接近即满足，明显不符才不满足。',
        'program_first': '尺寸、位置、颜色和滚动由程序先判；程序不确定时交 Judge，不判 FAIL。',
        'members': '取值相同的要求作用在多个字母、部位、文字组或视口上时合为一条，任一成员不满足即不满足，按出错的成员数在档内取值。',
        'letter_size': '字母被海报边缘切掉的部分不量；a 只露出一部分，高度和位置按看得到的弧线估计。',
        'font': '小字只判无衬线和字重，不判具体字体。大字母用字体、矢量图形或别的画法都可以，只看画出来的样子。',
        'runtime_status': 'Semantic draft only; selectors, bindings and the executable plan are produced in the preparation stage.',
    },
    'quality_gate': [
        {'id': 'G1', 'description': 'HTML 能形成可评测的 DOM；仅解析器或环境失败不算模型致命失败。', 'source': 'project_output_contract'},
        {'id': 'G2', 'description': '按通用 v2 允许 JS；不因含脚本或事件属性判违规。', 'source': 'project_output_contract'},
        {'id': 'G3', 'description': '允许外部字体、字体样式表、图片和普通链接；资源可用性单独检查。', 'source': 'project_output_contract'},
        {'id': 'G4', 'description': '单个完整 HTML；页面 CSS 内嵌在 head/style 或元素 style 属性；JS 内嵌，不依赖外部脚本文件。', 'source': 'project_output_contract'},
        {'id': 'G5', 'description': 'input.forbidden 为空；不另造案例禁令。', 'source': 'input.forbidden'},
    ],
    'static_requirements': R,
    'dynamic_requirements': [],
    'dimension_policy': {'dimensions': ['D'], 'reason': 'DEC-053：只算一个总分。motion_constraints 为空，没有动态条件。'},
    'granularity_policy': {
        'parallel': '同一要求、同一取值作用在多个同类对象或视口上时合为一条，只判一次、定一档；成员见各条 members。取值不同的分开设条件。',
        'facts': '能独立失败的事实各写一条：有无、位置、大小、形状、颜色、方向分开。',
        'consequences': '由另一条件必然带来的结果不重复设条件，清单见 review.md。',
    },
    'score_modules': {
        'status': '用户 2026-12-27 定（“通过，上限按建议”），在任何模型输出生成前设定。模块按 input_full 的四节划分，每个模块就是完整的一节。',
        'formula': 'D = Σ_模块 max(0, 上限 − 模块内失败 Evidence 扣分之和)；上限合计 10。Final = max(0, D − 2 × 独立普通门禁违规数)；致命门禁计 0（DEC-050、DEC-053）。',
        'assignment': '模块由整条 Requirement 组成，每条恰好属于一个模块；依赖失败（DEC-029）记在下游条件所在模块。',
        'modules': MODULES,
    },
    'dependency_policy': {
        'version': 'model-dependency-fail/1.0',
        'rule': 'Confirmed missing model prerequisite that actually blocks another independent mandatory condition: both FAIL (DEC-029). Locator, network or collection failure: UNRESOLVED. Unblocked members/conditions still evaluated.',
        'prerequisites': prerequisites,
    },
    'attribution_policy': {
        'direct_duplicates': '同一事实只扣一次；门禁与 Evidence 不重复。',
        'shared': {
            '描边、阴影、颜色均匀': '1.8 对海报、j 和 m、a 都适用，分属三个模块，各判各的。',
            '露出海报': '字母伸出海报、露在黑色背景上，j 由 SR-03.C11 判，m 由 SR-04.C12 判。',
            '黑色越界': '黑色出现在红色处由 SR-06.C1 判；出现在应为灰白色的部位由 SR-06.C12 判。',
            '大小写': '小字的大小写只由 SR-08.C5 判，四条文案条件不看大小写。',
            '多余元素': '只由 SR-01.C15 判。',
        },
        'owner_index': [{'evidence_id': k, 'target': e['target'], 'state': e['state']} for k, e in EV.items()],
    },
    'scoring': {'note': '只列门禁路由；扣分来自通用 scoring policy。',
                'gates': {'fatal': {'gate_ids': ['G1']}, 'ordinary': {'gate_ids': ['G2', 'G3', 'G4', 'G5']}}},
    'multi_member_verdict_policy': {
        'PASS': '所有适用成员均通过。', 'FAIL': '任一成员确认失败即 FAIL，只判一档、扣一次；先按 §6 定档，失败成员数决定档内低/中/高段。',
        'UNRESOLVED': '无确认 FAIL 且有成员未判定。', 'mixed_fail_unresolved': '保留 FAIL 与独立未决；未决阻止正式发布。'},
    'draft_review': {'reviewer': 'duet (Claude) implementer self-review', 'independent_review': False, 'date': '2026-12-27',
                     'checked': ['source quotes are literal substrings of final input.json paragraphs', 'consistency review (step 4) applied', 'every input_full item is cited by at least one rule',
                                 'module and dependency IDs resolve', 'check_rules.py structural check'],
                     'not_performed': ['GT self-test', 'Judge run', 'API calls']},
    'evidence_count': {'static': len(EV), 'dynamic': 0, 'total': len(EV)},
}
(OUTDIR / 'eval_rules.json').write_text(json.dumps(rules, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')

DN = {P: '程序', PJ: '程序→Judge', J: 'Judge'}
lines = []
for m in MODULES:
    n = sum(len(r['mandatory_evidence']) for r in R if r['id'] in m['requirements'])
    lines.append(f"\n## {m['id']} {m['name']}：上限 {m['cap']}，{n} 条")
    for r in (r for r in R if r['id'] in m['requirements']):
        lines.append(f"\n### {r['id']} {r['description']}\n\n| ID | input_full | 判定内容 | 方式 |\n|---|---|---|---|")
        for e in r['mandatory_evidence']:
            lines.append(f"| {e['id']} | {'、'.join(e['input_full_refs'])} | {e['check'].replace(MERGE, '【并列合一】')} | {DN[e['decider']]} |")
lines.append('\n## 合并清单\n\n| 条件 | 合并的对象 |\n|---|---|')
for k, e in EV.items():
    if 'members' in e:
        lines.append(f"| {k} | {'、'.join(e['members'])} |")
MARK = '<!-- 以下由 build_rules.py 生成，勿手改 -->'
rv = OUTDIR / 'review.md'
head = rv.read_text(encoding='utf-8').split(MARK)[0] if rv.exists() else ''
rv.write_text(head + MARK + '\n' + '\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
print('evidence', len(EV), 'merged', sum('members' in e for e in EV.values()), {DN[d]: sum(e['decider'] == d for e in EV.values()) for d in DN}, 'items', len(ITEMS))
for r in R:
    print(r['id'], len(r['mandatory_evidence']), end='; ')
print()
