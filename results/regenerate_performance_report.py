#!/usr/bin/env python3
"""Render inference, vision, context and tuning measurements in English."""
import html
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'coding-benchmark'))
from regenerate_reports import page, table

LABELS = {'PNG noto':'Known PNG', 'JPG noto':'Known JPEG', 'WEBP noto':'Known WebP', 'WebP noto':'Known WebP', 'Due immagini diverse':'Two distinct images', 'Immagini utente':'User images', 'OCR noto':'Known OCR', 'Due immagini':'Two images'}
COLS = ['Case', 'Strategy', 'Fetch', 'Threads', 'Input tokens', 'Output tokens', 'Prefill server t/s', 'Generation server t/s', 'Prefill client t/s', 'Generation client t/s', 'TTFT (s)', 'Duration (s)', 'Correct', 'Peak VRAM MiB', 'Peak RAM MiB', 'Error']
KEYS = ['case','strategy','fetch','threads','input_tokens','output_tokens','prefill_server_tps','generation_server_tps','prefill_estimate_tps','generation_tps','ttft','seconds','correct','peak_vram_mib','peak_ram_mib','error']

def row(data):
    values = [data.get(k) for k in KEYS]
    values[0] = LABELS.get(values[0], values[0])
    return values

def main():
    sections = ['<p>Measured runtime experiments, including failed attempts. Server and client timing methods are identified separately. Original JSON files contain the full response, telemetry and numerical measurements.</p>']
    for path in sorted(ROOT.glob('benchmark-*.json')):
        data = json.loads(path.read_text())
        content = table(COLS, [row(r) for r in data])
        sections.append(f'<h2>{html.escape(path.stem)}</h2><p><a href="{html.escape(path.name)}">Raw measurements (JSON)</a></p>{content}')
        path.with_suffix('.html').write_text(page('Inference performance — '+path.stem, content))
    path = ROOT/'qwen3-coder-q5-context-100k.json'
    data = json.loads(path.read_text())
    sections.append('<h2>Qwen3-Coder long-context verification</h2>'+table(COLS,[row({**data,'case':'102,400 configured context'})])+f'<p><a href="{path.name}">Raw measurements (JSON)</a></p>')
    bench = ROOT.parent/'coding-benchmark/runs'
    pool = []
    for name, label in [('qwen4-colibri-q5-high-132k','Automatic pool (11.04 GiB)'),('qwen4-colibri-q5-pool14-p01','14 GiB pool')]:
        run = json.loads((bench/name/'run.json').read_text()); a = run['attempts'][0]; r = a['response']; e = a['evaluation']
        pool.append([label, r['prefill_tps'], r['generation_tps'], r['seconds'], r['completion_tokens'], min(h['ram_available_mib'] for h in a['hardware']), r['peak_vram_mib'], f'{e["passed_tests"]}/{e["total_tests"]}'])
    sections.append('<h2>Colibri Q5 host-pool experiment (P01)</h2>'+table(['Host expert pool','Prefill t/s','Generation t/s','Duration (s)','Output tokens','Minimum available RAM MiB','Peak VRAM MiB','Checks passed'],pool)+'<p>One matched exercise per configuration. Pool size, cache state and routing history differ. The full Q5 run was stopped for low throughput.</p>')
    (ROOT/'performance_report.html').write_text(page('Inference, vision, context and tuning measurements',''.join(sections)))

if __name__ == '__main__':
    main()
