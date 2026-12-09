#!/usr/bin/env python3
"""Plot per-seed validity and Wilson intervals from direct-summary.json as SVG."""
import argparse
import html
import json
import math
from pathlib import Path


def make_svg(summary):
    rows = [row for row in summary if row['level'] != 'overall']
    if not rows:
        raise ValueError('no level rows')
    levels = sorted({row['level'] for row in rows})
    seeds = sorted({row['seed'] for row in rows})
    if any(type(x) is not int for x in levels + seeds):
        raise ValueError('levels and seeds must be integers')
    index = {}
    for row in rows:
        key = row['level'], row['seed']
        if key in index:
            raise ValueError('duplicate level and seed')
        values = [row[name] for name in ('wilson_95_low', 'fraction_valid', 'wilson_95_high')]
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in values) or not 0 <= values[0] <= values[1] <= values[2] <= 1:
            raise ValueError('invalid fraction or interval')
        index[key] = values
    if len(index) != len(levels) * len(seeds):
        raise ValueError('incomplete level and seed matrix')
    width, height = 900, 560
    left, right, top, bottom = 85, 860, 90, 450
    def x(level):
        return (left + right) / 2 if len(levels) == 1 else left + levels.index(level) * (right - left) / (len(levels) - 1)
    def y(value):
        return bottom - value * (bottom - top)
    colors = ['#0072B2', '#D55E00', '#009E73', '#CC79A7', '#E69F00', '#000000']
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
             '<rect width="100%" height="100%" fill="white"/>',
             '<g font-family="sans-serif" font-size="14" fill="#111">',
             '<text x="450" y="28" text-anchor="middle" font-size="21">Método directo: resultados provisionales</text>',
             '<text x="450" y="51" text-anchor="middle">Fracción de planes válidos e intervalo de Wilson del 95 % por semilla</text>',
             f'<text x="20" y="{(top + bottom) / 2}" transform="rotate(-90 20 {(top + bottom) / 2})" text-anchor="middle">Fracción válida</text>',
             f'<text x="{(left + right) / 2}" y="505" text-anchor="middle">Nivel de dificultad</text>']
    for tick in range(6):
        value = tick / 5
        yy = y(value)
        parts.append(f'<line x1="{left}" y1="{yy}" x2="{right}" y2="{yy}" stroke="#ddd"/><text x="{left-10}" y="{yy+5}" text-anchor="end">{value:.1f}</text>')
    for level in levels:
        parts.append(f'<text x="{x(level):.2f}" y="{bottom+25}" text-anchor="middle">{level}</text>')
    for pos, seed in enumerate(seeds):
        color = colors[pos % len(colors)]
        offset = (pos - (len(seeds)-1)/2) * 10
        points = []
        for level in levels:
            low, value, high = index[(level, seed)]
            xx = x(level) + offset
            points.append(f'{xx:.2f},{y(value):.2f}')
            parts.append(f'<path d="M {xx:.2f} {y(low):.2f} V {y(high):.2f} M {xx-4:.2f} {y(low):.2f} H {xx+4:.2f} M {xx-4:.2f} {y(high):.2f} H {xx+4:.2f}" fill="none" stroke="{color}"/>')
            parts.append(f'<circle cx="{xx:.2f}" cy="{y(value):.2f}" r="4" fill="{color}"/>')
        parts.append(f'<polyline points="{" ".join(points)}" fill="none" stroke="{color}" stroke-width="2"/>')
        parts.append(f'<text x="{left+pos*140}" y="540" fill="{color}">● Semilla {html.escape(str(seed))}</text>')
    parts.append('</g></svg>')
    return '\n'.join(parts) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('summary', type=Path)
    parser.add_argument('output_svg', type=Path)
    args = parser.parse_args()
    with args.summary.open(encoding='utf-8') as f:
        document = json.load(f)
    svg = make_svg(document['summary'])
    with args.output_svg.open('x', encoding='utf-8') as f:
        f.write(svg)


if __name__ == '__main__':
    main()
