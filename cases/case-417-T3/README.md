# 3D Landscape

来源：<https://codepen.io/alvaromontoro/pen/vYGgZmK>（作者 alvaromontoro，CodePen 公开作品，默认 MIT 许可）

当前阶段：`gt_ready`（入库于 2026-12-27），归属 duet。阶段以 [registry.csv](../registry.csv) 为准。

- 审核编号：C366；档位：T3（按 GT 判定：指针移到窗口不同区域会让整幅画倾斜，按难度模型 v2.1 为 T3）。
- 特色：分层立体山景

| 文件 | 说明 |
|---|---|
| `original_srcdoc.html` | 原始捕获，不改 |
| `source.html` | 来源预览（去掉 CodePen 控制台包装） |
| `source_original.html` | 修改前的来源副本；入库时与 `source.html` 相同，GT 改动后二者会不同，**不要因为相同而删除** |
| `ground_truth.html` | 准静态参考答案（GT） |
| `review_20261227/` | GT 与来源的差异、自检脚本和记录 |
| `metadata.json` | 来源、哈希、采集记录 |
| `classification.json` | 档位与入库依据 |

下一步：用户看 GT；通过后按 [case-construction](../../reference/skills/case-construction/SKILL.md) 做第一步（写 `input_full.json`），每步做完停下等用户。

## GT 相对来源的改动（2026-12-27，duet）

`ground_truth.html` 以 `source.html` 为基础，表中没有列出的结构、文案、配色都不动。完整差异见 [review_20261227/source_to_gt.diff](review_20261227/source_to_gt.diff)。

| 改动 | 原因 |
|---|---|
| 删除 CodePen 样板：apple-touch-icon、`apple-mobile-web-app-title`、favicon、mask-icon、canonical、`<body translate="no">` 的属性、CodePen 自带的运行脚本 | 与作品和评分无关 |
| 删除倾斜时的过渡，直接到位 | 准静态要求去掉过渡 |
| 删除两处被注释掉的代码 | 没有任何作用 |

- **静止状态：** 深绿底上一座分层的立体剪影山景：后面是橙黄色雪山，受光面浅米色，中间一座木架瞭望塔，前面四五层由浅到深的绿色尖顶树林，每层都是锯齿形剪影，各层处在不同深度，整幅画略带透视。
- **保留的交互：** 窗口分成三行三列九块，指针在哪一块，整幅画就朝那个方向倾斜 20 度，各层因深度不同而错开；指针在正中时画面是正的。
- **外部资源：** 无。
- **窄屏：** 尺寸随窗口短边变化，375px 宽时完整。
- **来源自带、未改：** 无。
- **自检：** 见 [review_20261227/static_check.md](review_20261227/static_check.md)。
