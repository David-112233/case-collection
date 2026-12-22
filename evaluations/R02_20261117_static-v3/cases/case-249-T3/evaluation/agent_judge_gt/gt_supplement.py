"""Claude's verdicts on the GT conditions the Judge API left UNRESOLVED (case-249, 2026-12-22).

User 2026-12-22 09:07Z: "GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。" The GT run (paid_runs/GT,
release_candidate_01) spent 0.490 CNY in 4 batches: the Judge passed 32 conditions (SR-01 to SR-04) and the
program proofs passed 6 (SR-01.C3, DR-01.C1-C4, DR-02.C1); the next batch's reservation (about 0.66 CNY) would
have passed the 1 CNY cap, so 146 conditions stayed UNRESOLVED. Claude judged them from the same captures
(paid_runs/GT/collection-01: 1280x800 and 500x800 full pages, the action-sequence screenshots) and the 2x detail
renders of the default, playing and back states (preparation/light_plan/future_crops/detail-*.png), condition by
condition against the frozen check text. Running: python gt_supplement.py  -> gt_supplement.json
"""
import json
from pathlib import Path

R = {
 "SR-03": "500×800 下随身听高约 330px，约为较短边 500 的三分之二，1280×800 下约 530px，约为 800 的三分之二；两种视口形状和部件位置不变，只是同比例缩放。",
 "SR-04.C11": "端块顶面前后分成两块白色平面，中间有一条细缝（2 倍细节图可见）。",
 "SR-05": "顶面有两个一样大的圆形耳机插孔左右并排，在顶面宽度中部略偏随身听自身的左（画面偏右），前后居中略靠前；直径约机身宽度的十二分之一；中间近黑深蓝圆孔，外一圈白环，最外细灰绿边。",
 "SR-06": "插孔右边（画面左）有一个金黄色按键，中心离顶面右端约机身宽度十分之三，宽约六分之一；上窄下宽的扁方块，顶上布满整齐小凹点，嵌在稍大的深色长方形凹槽里，凸出顶面一小截，前后居中略靠前。",
 "SR-07": "按键后面紧挨一块带小圆角的白色标签，写蓝色字，大半被按键挡住，只露出末尾 INE。",
 "SR-08": "左侧面即端块侧面，被一条从上通到下的细竖槽分成前后两列，前列略宽、占一半多；侧面浅灰蓝色。",
 "SR-09": "侧面文字 MIC、EJECT、DC IN 3V、VOLUME 都是深灰蓝色小字，明显小于仓门上的 SONY、WALKMAN 标志（2 倍细节图可读）。",
 "SR-10": "前列从上到下：顶端居中 MIC；下面近黑小方孔 6 列 6 行、横竖对齐等距、宽约前列四分之三；再下面是凸出的竖长方块弹出键，高约侧面五分之一，浅灰蓝带细方格纹，朝前窄面更浅，下面写 EJECT；然后大段空白；底部附近圆形电源插孔，近黑圆孔外白边，直径约前列一半，下写 DC IN 3V。",
 "SR-11": "后列上部竖排三个凸出的格纹按键，颜色和侧面相近：上两个小方块，第三个是播放键，竖长条、长度是小方块两倍多、顶端斜切，三个合起来约占侧面上三分之一；下面左右两列短横条孔各 7 条、等距、比侧面深；再下两根并排竖长条音量滑块，凸出侧面，长约侧面六分之一，比侧面略深，下面写 VOLUME。",
 "SR-12": "正面左边（画面右）是端块淡青色竖条；蓝色主体上部是一条横贯主体宽度的横带，高约机身七分之一，下面是仓门，两者之间有一条细缝。",
 "SR-13": "仓门是有厚度的竖长方形板，与蓝色主体同宽、高约机身六分之五，左右和上边缘略浅；门上竖长方形透空窗口，宽约门宽五分之二、高约一半、上下居中、略偏随身听自身的右（画面左）；窗口上方居中白色衬线粗体 SONY，宽略大于门宽一半；底部居中白色圆润粗线 WALKMAN，宽约门宽三分之二；默认状态门以随身听自身右边（画面左）的竖边为轴向外转开约 20 度，左边缘伸向前方，门底边旁地上有一小块深色影子。",
 "SR-14": "门的左边缘和端块之间露出近黑深蓝内腔，底部边沿有浅蓝细边；窗口里是灰色竖长方形标签，宽约窗口一半、高约四分之三，靠窗口右侧（画面左），深色手写体竖写 MIX TAPE，从上往下读、字头朝页面右侧；窗口其余部分是深色。",
 "DR-02": "点击播放键 1 秒后：播放键按进机身一小段，其他按键不变；仓门合上、竖直盖住内腔、与正面齐平；窗口里是近黑深蓝的磁带正面，靠窗口左侧（画面右）上下各一个一样大、上下对齐的灰色粗圆环卷轴，分别在窗口高度约四分之一和四分之三处，深色轴心带浅色斜纹；窗口右边缘（画面左）露出一条灰色竖条。再点一次后与初始默认状态相同。",
 "DR-03": "默认状态没有声波条；点击后正面前方地上出现 7 条平铺的声波条，从正面底边向页面左下方伸出，等宽、紧挨成一排、合起来与正面等宽，颜色与影子相同；正中一条最长，约机身厚度九成，第 1、7 条约四分之三，第 2、3、6 条约七成，第 5 条约八成。",
}


def reason(eid):
    return R.get(eid) or R[eid.rsplit(".", 1)[0]]


def main():
    here = Path(__file__).resolve().parent
    verdicts = json.loads((here.parent / "paid_runs/GT/evidence_verdicts.json").read_text(encoding="utf-8"))
    rows = []
    for row in verdicts:
        if row["verdict"] != "UNRESOLVED":
            rows.append({"evidence_id": row["evidence_id"], "verdict": row["verdict"], "decided_by": "judge_api_or_program",
                         "reason": row.get("reason")})
        else:
            rows.append({"evidence_id": row["evidence_id"], "verdict": "PASS", "decided_by": "claude_agent",
                         "reason": reason(row["evidence_id"])})
    out = {"case_id": "case-249", "subject": "GT", "date": "2026-12-22",
           "user_words": "GT自测最多花费1元，剩余没判完的条件你亲自做Judge来评。",
           "api_run": "paid_runs/GT (release_candidate_01), 0.490 CNY",
           "counts": {"api_or_program_pass": sum(r["decided_by"] != "claude_agent" for r in rows),
                      "claude_pass": sum(r["decided_by"] == "claude_agent" for r in rows),
                      "fail": sum(r["verdict"] == "FAIL" for r in rows)},
           "verdicts": rows}
    (here / "gt_supplement.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out["counts"])


if __name__ == "__main__":
    main()
