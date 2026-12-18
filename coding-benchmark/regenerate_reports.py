#!/usr/bin/env python3
"""Rebuild the English coding reports from saved data without running a model."""
import html
import json
from pathlib import Path
from reporting import publish, publish_comparison, summary

ROOT = Path(__file__).resolve().parent
REPORTS = ROOT / 'reports'

def load(name):
    return json.loads((ROOT / 'runs' / name / 'run.json').read_text())

def mode(run, value):
    return {**run, 'attempts': [a for a in run['attempts'] if a['mode'] == value],
            'planned': [p for p in run['planned'] if p.endswith(':' + value)]}

def fmt(value):
    return '—' if value is None else f'{value:.2f}' if isinstance(value, float) else str(value)

def table(headers, rows):
    def line(values, tag):
        return '<tr>' + ''.join(f'<{tag}>{html.escape(fmt(v))}</{tag}>' for v in values) + '</tr>'
    return '<table><thead>' + line(headers, 'th') + '</thead><tbody>' + ''.join(line(r, 'td') for r in rows) + '</tbody></table>'

def page(title, content):
    return f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{html.escape(title)}</title><style>body{{font:16px system-ui;max-width:1250px;margin:2rem auto;padding:0 1rem;color:#17233b;background:#f6f7fa}}table{{border-collapse:collapse;width:100%;background:white;font-size:.88rem}}th,td{{border-bottom:1px solid #d5deeb;padding:.65rem;text-align:left}}th{{background:#e8eef5}}a{{color:#1753a1}}p{{line-height:1.55}}</style><h1>{html.escape(title)}</h1>{content}</html>'

def main():
    runs = [json.loads(p.read_text()) for p in sorted((ROOT / 'runs').glob('*/run.json'))]
    for run in runs:
        publish(run)
    comparisons = [
        ('comparison_qwen3_coder_qwen4.html', [load('qwen4-valid'), load('qwen3-coder-q5-100k')]),
        ('comparison_qwen4_colibri_freetoken_high.html', [mode(load('qwen4-valid'), 'high'), load('qwen4-colibri-q4-high-132k')]),
        ('comparison_qwen4_colibri_q5_pool14_p01.html', [load('qwen4-colibri-q5-high-132k'), load('qwen4-colibri-q5-pool14-p01')]),
    ]
    for filename, data in comparisons:
        publish_comparison(data, REPORTS / filename)
    cols = ['Run', 'Mode', 'Status', 'Completed/planned', 'Pass@1', 'Best pass', 'Initial/final score', 'Prefill t/s', 'Generation t/s']
    rows = []
    links = []
    for run in runs:
        name = run['run_id']
        links.append(f'<li><a href="../runs/{html.escape(name)}/benchmark_report.html">{html.escape(name)}</a> — {html.escape(run["status"])}</li>')
        for value in sorted({a['mode'] for a in run['attempts']}):
            s = summary(mode(run, value)); first, best = s['first'], s['best']
            rows.append([name, value, run['status'], f'{s["completed"]}/{s["planned"]}', f'{first["pass_count"]}/{first["n"]} ({first["pass_percent"]}%)', f'{best["pass_count"]}/{best["n"]} ({best["pass_percent"]}%)', f'{first["score"]}/{best["score"]}', first['prefill_mean'], first['generation_mean']])
    content = '<p>All measured coding runs, including interrupted pilots and supplemental single-exercise runs. Main results use the same 50 exercises. The original prompt language is Italian. The full model responses and artifacts are preserved in their original language.</p>' + table(cols, rows)
    content += '<h2>Comparisons</h2><ul>' + ''.join(f'<li><a href="{html.escape(name)}">{html.escape(name)}</a></li>' for name,_ in comparisons) + '</ul><h2>All run reports</h2><ul>' + ''.join(links) + '</ul><p><a href="../../results/performance_report.html">Inference, vision, context and tuning measurements</a></p>'
    (REPORTS/'index.html').write_text(page('Local Qwen coding benchmarks', content))
    md = ['# Benchmark results', '', 'All stored coding runs. The invalid initial Qwen4 pilot is retained for audit only.', '', '| ' + ' | '.join(cols) + ' |', '| ' + ' | '.join('---' for _ in cols) + ' |']
    md.extend('| ' + ' | '.join(map(fmt,row)) + ' |' for row in rows)
    md += ['', '## Reports', '', '[All HTML reports](coding-benchmark/reports/index.html)', '', '[Inference, vision, context and tuning measurements](results/performance_report.html)', '', 'The main Q4 Colibri run passes 47/50, rising to 48/50 including B09 at 16K. FreeToken high passes 48/50, rising to 49/50 including P10 at 16K. Q5 was interrupted after P01; the 14 GiB cache trial is a single performance measurement.']
    (ROOT.parent/'REPORT.md').write_text('\n'.join(md)+'\n')

if __name__ == '__main__':
    main()
