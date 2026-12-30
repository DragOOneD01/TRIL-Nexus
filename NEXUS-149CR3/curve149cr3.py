"""NEXUS-149CR3 training-evolution artifacts (pure stdlib CSV + SVG).

Reads only the training log entries already produced by the dev loop; never
touches exam data or GSM8K. No matplotlib or external dependency.
"""

import csv
from html import escape
from pathlib import Path


def write_curve(out_dir, logs, early_stop, version='NEXUS-149CR3'):
    out_dir = Path(out_dir)
    rows = sorted(logs, key=lambda r: r['step'])
    csv_path = out_dir / 'training-curve.csv'
    with csv_path.open('x', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['step', 'dev_exact', 'dev_loss', 'stopped'])
        for row in rows:
            writer.writerow([row['step'], f"{row['dev_exact']:.6f}",
                             f"{row['dev_loss']:.6f}",
                             str(bool(row.get('stopped'))).lower()])

    width, height = 900, 520
    left, right, top, bottom = 80, 40, 60, 70
    plot_w = width - left - right
    plot_h = height - top - bottom
    steps = [r['step'] for r in rows] or [0]
    x_min, x_max = min(steps), max(steps)
    if x_max == x_min:
        x_max = x_min + 1

    def sx(step):
        return left + (step - x_min) / (x_max - x_min) * plot_w

    def sy(value):
        value = max(0.0, min(1.0, float(value)))
        return top + (1.0 - value) * plot_h

    def polyline(key, colour, label):
        points = ' '.join(f'{sx(r["step"]):.2f},{sy(r[key]):.2f}'
                          for r in rows)
        circles = ''.join(
            f'<circle cx="{sx(r["step"]):.2f}" cy="{sy(r[key]):.2f}" '
            f'r="3" fill="{colour}"><title>step {r["step"]}: '
            f'{r[key]:.4f}</title></circle>' for r in rows)
        return (f'<polyline points="{points}" fill="none" stroke="{colour}" '
                f'stroke-width="2.5"/>{circles}'
                f'<text x="{width - right - 150}" y="{top + (12 if key == "dev_exact" else 32)}" '
                f'font-family="Consolas,monospace" font-size="13" '
                f'fill="{colour}">{escape(label)}</text>')

    grid = []
    for tick in (0.0, 0.25, 0.5, 0.75, 1.0):
        y = sy(tick)
        grid.append(f'<line x1="{left}" y1="{y:.2f}" x2="{width - right}" '
                    f'y2="{y:.2f}" stroke="#d0d7de" stroke-width="1"/>'
                    f'<text x="{left - 12}" y="{y + 4:.2f}" text-anchor="end" '
                    f'font-family="Consolas,monospace" font-size="12" '
                    f'fill="#333">{tick:.2f}</text>')
    x_ticks = []
    span = x_max - x_min
    raw_step = max(1, round(span / 6))
    for step in range(x_min, x_max + 1, raw_step):
        x = sx(step)
        x_ticks.append(f'<line x1="{x:.2f}" y1="{height - bottom}" '
                       f'x2="{x:.2f}" y2="{height - bottom + 5}" '
                       f'stroke="#333"/>'
                       f'<text x="{x:.2f}" y="{height - bottom + 22}" '
                       f'text-anchor="middle" font-family="Consolas,monospace" '
                       f'font-size="12" fill="#333">{step}</text>')
    best_step = early_stop.get('best_step')
    best_marker = ''
    if best_step is not None:
        bx = sx(best_step)
        best_marker = (f'<line x1="{bx:.2f}" y1="{top}" x2="{bx:.2f}" '
                       f'y2="{height - bottom}" stroke="#2da44e" '
                       f'stroke-width="1.5" stroke-dasharray="5 4"/>'
                       f'<text x="{bx + 6:.2f}" y="{top + 14}" '
                       f'font-family="Consolas,monospace" font-size="12" '
                       f'fill="#2da44e">best_step={best_step} '
                       f'({float(early_stop.get("best_score") or 0):.4f})</text>')
    subtitle = (f"best_step={best_step}; best_score="
                f"{early_stop.get('best_score')}; stopped_early="
                f"{early_stop.get('stopped_early')}; evaluations="
                f"{len(rows)}")
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{height}" viewBox="0 0 {width} {height}">',
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
        f'<text x="{left}" y="28" font-family="Consolas,monospace" '
        f'font-size="18" font-weight="bold" fill="#111">'
        f'{escape(version)} training evolution (dev selection metric only)</text>',
        f'<text x="{left}" y="46" font-family="Consolas,monospace" '
        f'font-size="12" fill="#555">{escape(subtitle)}</text>',
        *grid, *x_ticks,
        f'<line x1="{left}" y1="{top}" x2="{width - right}" y2="{top}" '
        f'stroke="#333"/>',
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{height - bottom}" '
        f'stroke="#333"/>',
        f'<text x="{left + plot_w / 2:.2f}" y="{height - 18}" '
        f'text-anchor="middle" font-family="Consolas,monospace" '
        f'font-size="13" fill="#333">optimizer step</text>',
        f'<text x="20" y="{top + plot_h / 2:.2f}" text-anchor="middle" '
        f'transform="rotate(-90 20 {top + plot_h / 2:.2f})" '
        f'font-family="Consolas,monospace" font-size="13" '
        f'fill="#333">dev exact / dev loss (0..1)</text>',
        polyline('dev_exact', '#0969da', 'dev_exact (higher is better)'),
        polyline('dev_loss', '#bf3989', 'dev_loss = 1 - dev_exact'),
        best_marker,
        '</svg>',
    ]
    svg_path = out_dir / 'training-curve.svg'
    svg_path.write_text('\n'.join(parts) + '\n', encoding='utf-8',
                        newline='\n')
    return dict(csv=str(csv_path), svg=str(svg_path), points=len(rows))
