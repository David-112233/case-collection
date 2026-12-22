"""Claude's per-condition verdicts for case-239 (manual_v2), agent-judged run 2026-12-22.

Every condition not listed for a subject is PASS. Each entry: (verdict, band, deduction, reason). Bands: light 0.25-0.75,
medium 0.75-1.25, severe 1.25-1.75. Evidence: evaluation/agent_judge_01/<subject>/ (default, hover, unhover, 1000-wide
screenshots, crops and pixel samples made from them, facts.json). No Judge API call (user 2026-12-22).
"""
GATES = {"GT": {"G1": "PASS", "G2": "PASS", "G3": "PASS", "G4": "FAIL", "G5": "PASS"},
         "kimi-k3": {"G1": "PASS", "G2": "PASS", "G3": "PASS", "G4": "PASS", "G5": "PASS"},
         "qwen3.8-max": {"G1": "PASS", "G2": "PASS", "G3": "PASS", "G4": "PASS", "G5": "PASS"},
         "deepseek-v4-pro-0813": {"G1": "PASS", "G2": "PASS", "G3": "PASS", "G4": "PASS", "G5": "PASS"}}
GATE_NOTES = {"GT": "G4 不过：GT 外链 jQuery（cdnjs）和 prefixfree（codepenassets）两个脚本，违反单文件、脚本内嵌的约定（与 case-237 GT 外链 normalize.css 同类，来源作品自带）。脚本这次都加载成功（HTTP 200），悬停效果正常。",
              "kimi-k3": "无外部资源。", "qwen3.8-max": "无外部资源。", "deepseek-v4-pro-0813": "无外部资源。"}

VERDICTS = {
  "GT": {},
  "kimi-k3": {
    "SR-01.C5": ("FAIL", "light", 0.75, "默认状态下磁带底边离地面投影约 60px（投影平行四边形在 y≈655–725，磁带底边 y≈600），磁带悬在空中，没有着地。投影与磁带脱开是同一事实，不在 SR-06.C1 重复扣。"),
    "SR-01.C7": ("FAIL", "light", 0.5, "正面上边缘从左往右是向上斜的（左 y≈160、右 y≈140），下边缘略向下；要求两条边都从左往右略向下斜，上边缘方向反了。"),
    "SR-02.C2": ("FAIL", "light", 0.25, "外壳近黑、右端面比正面暗（≈34 对 46）是对的，但顶面（≈58）比正面亮，明暗顺序不是“正面最亮、顶面居中”。"),
    "SR-05.C1": ("FAIL", "light", 0.5, "磁头区是正面上一块颜色略浅的梯形，上窄下宽、居中、底边贴下沿都对，但看不出凸出（没有侧边厚度或高差）。"),
  },
  "qwen3.8-max": {
    "SR-01.C3": ("FAIL", "medium", 1.0, "1280 宽和 1000 宽下磁带包围盒都是 318×464，大小完全不变，没有随视口宽度缩放。"),
    "SR-01.C6": ("FAIL", "light", 0.5, "右侧端面只有一条极细的暗线，看不到顶面；视角接近正对正面。"),
    "SR-01.C7": ("FAIL", "light", 0.5, "正面上下边缘从左往右都略向上斜（右端高），方向反了。"),
    "SR-02.C1": ("FAIL", "medium", 1.0, "正面画成竖长的矩形（约 318 宽、464 高），高明显大于宽，不是“以长边着地”的扁长方体；窗和文字仍是横排，等于把磁带压成竖长。站立方向（SR-01.C5）是同一事实，不重复扣。"),
    "SR-04.C4": ("FAIL", "light", 0.5, "两个卷轴是带中心孔的金黄色圆环，看不出一圈齿。两个卷轴同错。"),
    "SR-05.C1": ("FAIL", "light", 0.5, "磁头区是正面上一块颜色略浅的梯形，形状、位置都对，但看不出凸出。"),
  },
  "deepseek-v4-pro-0813": {
    "SR-01.C3": ("FAIL", "medium", 1.0, "1280 宽和 1000 宽下磁带正面都是约 500×366，大小不变，没有随视口宽度缩放。"),
    "SR-01.C6": ("FAIL", "medium", 1.0, "右端面没有贴在磁带上，而是变成画面右侧 x≈1156 处一条孤立的竖线；顶面也看不到。磁带看起来是一块没有厚度的平板，SR-01.C5 的“立体模型”是同一事实，不重复扣。"),
    "SR-01.C7": ("FAIL", "light", 0.5, "正面上下边缘从左往右都略向上斜，方向反了。"),
    "SR-02.C2": ("FAIL", "light", 0.5, "外壳是近黑深灰，但只看得到正面，右端面、顶面的明暗关系无法呈现（上游 SR-01.C6 缺面实际阻断，按 DEC-029 同判）。"),
    "SR-03.C1": ("FAIL", "light", 0.25, "文字“MISSY ELLIOTT MIX”在左上角，但左上角的螺丝压在首字母 M 上，M 看不全。"),
    "SR-04.C1": ("FAIL", "light", 0.5, "窗水平居中，但竖直方向明显偏上：窗中心在正面高度约 28% 处（正面 y≈284–650，窗 y≈340–440），不在正中。"),
    "SR-04.C4": ("FAIL", "light", 0.5, "两个卷轴是带中心孔的暗金色圆盘，看不出一圈齿。"),
    "SR-05.C1": ("FAIL", "light", 0.5, "磁头区是正面上一块略浅的梯形，形状、位置都对，但看不出凸出。"),
    "SR-06.C1": ("FAIL", "light", 0.5, "投影是磁带下方偏右的一团椭圆形柔影，只伸出磁带右缘约 100px，不像光从左侧低照的长影子。"),
    "SR-06.C3": ("FAIL", "light", 0.5, "默认状态下投影边缘就是模糊的柔边，不是清晰的边。"),
  },
}

SUMMARY = {
  "GT": "28 条全部通过；门禁 G4 因外链 jQuery、prefixfree 不过（来源作品自带）。",
  "kimi-k3": "画得最细：卷轴有放射纹、悬停抬起和投影变化都对。默认状态下磁带悬在投影上方，没有着地；正面上沿方向反了，顶面比正面亮，磁头区平贴。",
  "qwen3.8-max": "把磁带画成竖长的，宽高颠倒；大小不随视口宽度变化，看不到顶面。悬停效果正确。",
  "deepseek-v4-pro-0813": "右端面渲染成画面右边一条孤立的竖线，磁带看起来像平板；大小不随视口变化，窗偏上，默认投影就是模糊的。悬停效果正确。",
}
