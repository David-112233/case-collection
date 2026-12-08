"""Offline plot of existing Codex visual ratings; never creates ratings."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from statistics import mean, median

from ..common import read, sha, write


def export(scores_path, manifest_path, out):
    scores_path, manifest_path, out = map(Path, (scores_path, manifest_path, out))
    source, manifest = read(scores_path), read(manifest_path)
    identity = lambda row: (row['case_id'], row['model_id'])
    ratings, cohort = source['items'], manifest['items']
    if len({identity(row) for row in ratings}) != len(ratings):
        raise ValueError('Duplicate visual rating identity.')
    if len({identity(row) for row in cohort}) != len(cohort):
        raise ValueError('Duplicate cohort identity.')
    expected = {identity(row): row for row in cohort}
    if {identity(row) for row in ratings} != set(expected):
        raise ValueError('Visual ratings do not cover the exact declared cohort.')
    for row in ratings:
        if row['status'] != 'SCORED' or row['source'] != 'Codex':
            raise ValueError('Only existing scored Codex ratings may enter this plot.')
        if type(row['score']) not in (int, float) or not 0 <= row['score'] <= 10:
            raise ValueError('Existing visual rating is outside the declared 0–10 scale.')
        if row['output_sha256'] != expected[identity(row)]['output_sha256']:
            raise ValueError('Visual rating and declared output identities differ.')

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager

    font = font_manager.FontProperties(family=['Microsoft YaHei'])
    font_manager.findfont(font, fallback_to_default=False)
    plt.rcParams.update({'font.family': 'Microsoft YaHei', 'axes.unicode_minus': False})
    models = sorted({row['model_id'] for row in ratings})
    values = [[row['score'] for row in ratings if row['model_id'] == model] for model in models]
    figure, axis = plt.subplots(figsize=(8.2, 6.1))
    boxes = axis.boxplot(values, positions=range(1, len(models) + 1), widths=.42,
                         patch_artist=True, showfliers=False,
                         medianprops={'color': '#172b4d', 'linewidth': 2})
    palette = ['#b9d7ea', '#f2cc9c', '#c9dfbd']
    for i, (box, model, series) in enumerate(zip(boxes['boxes'], models, values)):
        box.set_facecolor(palette[i % len(palette)])
        # Deterministic horizontal offsets expose tied values without changing scores.
        counts = Counter(series)
        seen = Counter()
        xs = []
        for score in series:
            rank = seen[score]
            xs.append(i + 1 + (rank - (counts[score] - 1) / 2) * .028)
            seen[score] += 1
        axis.scatter(xs, series, s=25, color='#263b53', alpha=.68, zorder=3)
    axis.set_xticks(range(1, len(models) + 1),
                    [f'{model}\nn = {len(series)}；中位数 {median(series):g}'
                     for model, series in zip(models, values)])
    axis.set_ylim(0, 10)
    axis.set_yticks(range(11))
    axis.set_ylabel('外观分（0–10）')
    figure.suptitle('Codex 初版外观评分分布', fontsize=16, y=.965)
    figure.text(.5, .90, '仅展示已保存的外观评分；非综合成绩，非人评一致性结果',
                ha='center', fontsize=10, color='#526174')
    axis.grid(axis='y', alpha=.2)
    axis.set_axisbelow(True)
    figure.text(.5, .035, '箱体：四分位范围；横线：中位数；须线：1.5×IQR；圆点：每份既有评分',
                ha='center', fontsize=9, color='#526174')
    figure.subplots_adjust(top=.85, bottom=.19, left=.10, right=.96)

    out.mkdir(parents=True, exist_ok=False)
    data = {'schema_version': 'codex-initial-visual-distribution/1.0',
            'title': 'Codex 初版外观评分分布', 'scale': [0, 10],
            'boundary': 'Existing Codex initial visual ratings only; no new ratings, '
                        'no combined scores, no human agreement or research acceptance claim.',
            'source': {'scores_path': str(scores_path.resolve()), 'scores_sha256': sha(scores_path),
                       'manifest_path': str(manifest_path.resolve()), 'manifest_sha256': sha(manifest_path)},
            'items': ratings,
            'descriptive_statistics': [
                {'model_id': model, 'count': len(series), 'mean': mean(series),
                 'median': median(series), 'minimum': min(series), 'maximum': max(series)}
                for model, series in zip(models, values)]}
    write(out / 'visual_distribution_data.json', data)
    figure.savefig(out / 'codex_initial_visual_boxplot.png', dpi=180)
    figure.savefig(out / 'codex_initial_visual_boxplot.svg')
    plt.close(figure)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).parent
    parser.add_argument('--scores', type=Path, default=here / 'visual_scores.json')
    parser.add_argument('--manifest', type=Path, default=here / 'visual_manifest.json')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    data = export(args.scores, args.manifest, args.out)
    print({'out': str(args.out.resolve()), 'count': len(data['items']),
           'descriptive_statistics': data['descriptive_statistics']})


if __name__ == '__main__':
    main()
