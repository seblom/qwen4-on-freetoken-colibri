#!/usr/bin/env python3
"""Generate the English executive PDF from the archived benchmark results.

Run with: uv run --with reportlab python results/generate_comparison_pdf.py
"""
import json
from pathlib import Path
import sys

from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle, PageBreak

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'coding-benchmark'))
from reporting import summary

INK = colors.HexColor('#17263A')
BLUE = colors.HexColor('#205B83')
TEAL = colors.HexColor('#087E83')
MUTED = colors.HexColor('#526477')
LIGHT = colors.HexColor('#EAF1F5')
LINE = colors.HexColor('#D6E0E7')
WHITE = colors.white


def load(name):
    return json.loads((ROOT.parent / 'coding-benchmark' / 'runs' / name / 'run.json').read_text())


def stats(name, mode):
    run = load(name)
    selected = [a for a in run['attempts'] if a['mode'] == mode]
    return summary({**run, 'attempts': selected, 'planned': [p for p in run['planned'] if p.endswith(':' + mode)]})


def main():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name='CoverTitle', fontName='Helvetica-Bold', fontSize=26, leading=29, textColor=INK, spaceAfter=8))
    styles.add(ParagraphStyle(name='Deck', fontName='Helvetica', fontSize=10.4, leading=14, textColor=MUTED, spaceAfter=12))
    styles.add(ParagraphStyle(name='Section', fontName='Helvetica-Bold', fontSize=13.2, leading=17, textColor=BLUE, spaceBefore=12, spaceAfter=6))
    styles.add(ParagraphStyle(name='Copy', fontName='Helvetica', fontSize=9.6, leading=13, textColor=INK, spaceAfter=6))
    styles.add(ParagraphStyle(name='SmallCopy', fontName='Helvetica', fontSize=8.2, leading=11, textColor=MUTED, spaceAfter=5))
    styles.add(ParagraphStyle(name='Cell', fontName='Helvetica', fontSize=8.1, leading=10.7, textColor=INK))
    styles.add(ParagraphStyle(name='CellHead', fontName='Helvetica-Bold', fontSize=8.1, leading=10.6, textColor=WHITE))
    story = []
    def p(value, style='Copy'):
        return Paragraph(value, styles[style])
    def heading(value):
        story.append(p(value, 'Section'))
    def grid(headers, rows, widths):
        body = [[p(str(v), 'CellHead') for v in headers]] + [[p(str(v), 'Cell') for v in row] for row in rows]
        table = Table(body, colWidths=[w*mm for w in widths], repeatRows=1, hAlign='LEFT')
        table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), BLUE), ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [WHITE, LIGHT]),
            ('LINEBELOW', (0,0), (-1,0), 0.6, BLUE), ('LINEBELOW', (0,1), (-1,-1), 0.45, LINE),
            ('LEFTPADDING', (0,0), (-1,-1), 6), ('RIGHTPADDING', (0,0), (-1,-1), 6),
            ('TOPPADDING', (0,0), (-1,-1), 6), ('BOTTOMPADDING', (0,0), (-1,-1), 6)]))
        story.append(table)
    def bars(items):
        chart = Drawing(175*mm, 82)
        for i, (name, value, shade) in enumerate(items):
            y = 67-i*19
            chart.add(String(0, y+1, name, fontName='Helvetica', fontSize=8.5, fillColor=INK))
            chart.add(Rect(170, y, 275, 10, fillColor=LIGHT, strokeColor=None))
            chart.add(Rect(170, y, 275*value/65, 10, fillColor=shade, strokeColor=None))
            chart.add(String(451, y+1, f'{value:.2f} t/s', fontName='Helvetica-Bold', fontSize=8.5, fillColor=INK))
        story.append(chart)

    cases = [
        ('FreeToken Qwen4 NVFP4', 'Off', '135,168', 'qwen4-valid', 'off'),
        ('FreeToken Qwen4 NVFP4', 'High', '135,168', 'qwen4-valid', 'high'),
        ('Colibri Qwen4 UD-Q4_K_XL', 'High', '132,000', 'qwen4-colibri-q4-high-132k', 'high'),
        ('FreeToken Qwen3-Coder Q5_K_M', 'Off', '102,400', 'qwen3-coder-q5-100k', 'off'),
    ]
    comparisons = [(label, reasoning, context, stats(run, mode)) for label, reasoning, context, run, mode in cases]
    q4_high = comparisons[1][3]['first']; colibri = comparisons[2][3]['first']
    ratio = q4_high['generation_mean']/colibri['generation_mean']
    story += [p('Local Qwen benchmark comparison', 'CoverTitle'),
              p('FreeToken vs Colibri on a 32 GB RAM laptop with an 8 GB NVIDIA RTX 5070 Laptop GPU<br/>Recorded experiments | December 2026', 'Deck'),
              p(f'<b>Finding.</b> FreeToken Qwen4 NVFP4 with high reasoning achieved 96% final pass rate and {q4_high["generation_mean"]:.2f} tokens/s generation, about {ratio:.1f}× the Colibri Q4 generation rate. This configuration offers a strong, usable local AI setup on the tested hardware.')]
    heading('Coding accuracy and speed')
    rows = []
    for label, reasoning, context, s in comparisons:
        first, best = s['first'], s['best']
        rows.append([label, reasoning, context, f'{first["pass_count"]}/50 ({first["pass_percent"]:.0f}%)', f'{best["pass_count"]}/50 ({best["pass_percent"]:.0f}%)', f'{first["prefill_mean"]:.2f}', f'{first["generation_mean"]:.2f}', f'{first["latency_mean"]:.2f}'])
    grid(['Model / runtime', 'Reasoning', 'Context', 'Pass@1', 'Best pass', 'Prefill t/s', 'Gen. t/s', 'Latency s'], rows, [39,19,21,23,23,17,17,16])
    story.append(Spacer(1,5))
    story.append(p('First-attempt mean throughput and latency. Final pass is the best attempt per exercise. FreeToken reports server timing; Colibri rates are client estimates from usage and streaming.', 'SmallCopy'))
    heading('Generation throughput (tokens per second)')
    bars([('FreeToken Qwen4 / off', comparisons[0][3]['first']['generation_mean'], BLUE), ('FreeToken Qwen4 / high', q4_high['generation_mean'], TEAL), ('Colibri Qwen4 Q4 / high', colibri['generation_mean'], MUTED), ('FreeToken Qwen3-Coder / off', comparisons[3][3]['first']['generation_mean'], BLUE)])
    story.append(p('The high-reasoning Qwen4 runs completed 50 exercises each. Two separate 16,384-token follow-ups recovered P10 for FreeToken and B09 for Colibri, increasing best observed pass rates to 49/50 (98%) and 48/50 (96%) respectively. These supplements have a larger output budget.'))
    heading('Test protocol and interpretation')
    story.append(p('50 synthetic coding exercises in Python, Bash, SQL, debugging, refactoring, Docker Compose and security. The same 144 reference cases were verified before inference. Temperature 0, top-p 1; up to two retries. The primary output limits were 4,096 tokens for reasoning off and 8,192 for high. Candidates were checked in isolated containers.'))
    story.append(p('Checkpoint quantization, engine, cache layout, context and timing methods differ. These observations compare whole tested configurations on one machine. They do not establish the independent effect of the runtime or quantization.', 'SmallCopy'))
    story.append(PageBreak())
    story += [p('Memory experiment and practical setup', 'CoverTitle'), p('Colibri Q5 host-pool trial and the validated FreeToken recommendation', 'Deck')]
    heading('Colibri Q5: increasing the host expert pool')
    values = []
    for label, run_id in [('Automatic (11.04 GiB)', 'qwen4-colibri-q5-high-132k'), ('Explicit 14 GiB', 'qwen4-colibri-q5-pool14-p01')]:
        a = load(run_id)['attempts'][0]; r = a['response']; e = a['evaluation']
        values.append([label, r, e, min(x['ram_available_mib'] for x in a['hardware'])])
    standard, tuned = values
    metrics = [
        ('Generation (t/s)', f'{standard[1]["generation_tps"]:.2f}', f'{tuned[1]["generation_tps"]:.2f}'),
        ('Prefill (t/s)', f'{standard[1]["prefill_tps"]:.2f}', f'{tuned[1]["prefill_tps"]:.2f}'),
        ('Duration (s)', f'{standard[1]["seconds"]:.2f}', f'{tuned[1]["seconds"]:.2f}'),
        ('Output tokens', f'{standard[1]["completion_tokens"]:,}', f'{tuned[1]["completion_tokens"]:,}'),
        ('Minimum available RAM (MiB)', f'{standard[3]:,}', f'{tuned[3]:,}'),
        ('Checks passed', '1/3', '1/3'),
    ]
    grid(['P01 single matched exercise', standard[0], tuned[0]], metrics, [75,50,50])
    multiplier = tuned[1]['generation_tps']/standard[1]['generation_tps']
    story.append(Spacer(1,5))
    story.append(p(f'Generation throughput increased {multiplier:.2f}×. The full Q5 benchmark was stopped after P01 because of low throughput. The higher pool reached approximately 24 GiB engine RSS and left little RAM headroom. Cache state and routing history differed, and accuracy did not improve in this one trial.'))
    heading('Recommended local AI configuration')
    story.append(p('For the tested HP OMEN laptop (Ryzen AI 9 365, 32 GB RAM, RTX 5070 Laptop 8 GB), FreeToken 0.2.5 running <b>FlashML/Qwen4-35B-A3B-NVFP4</b> offered responsive local coding and general text assistance, vision and long-context support. High reasoning is appropriate for challenging coding tasks; off mode offers lower mean latency for simpler requests.'))
    grid(['Setting', 'Validated value'], [
        ('Inference', 'Hybrid CPU/GPU, automatic expert fetch, 8 CPU threads'),
        ('Expert cache / KV', '512 GPU expert slots, NVFP4 KV cache, FP8 index cache'),
        ('Context / prefill', '135,168-token capacity, 512-token prefill chunk'),
        ('Memory', '24 GiB container limit, memory ratio 0.85, disk-backed PLE'),
        ('Local API', '127.0.0.1:28080/v1 (OpenAI-compatible)'),
    ], [52,123])
    story.append(Spacer(1,5))
    story.append(p('A real multimodal request processed 132,310 input + 53 output tokens (132,363 total) with correct markers and image colors. The separate tuning matrix measured 60.24 t/s hybrid generation versus 28.25 t/s offload. This makes the selected configuration practical for everyday local AI use on comparable hardware, while workload, thermals and concurrent applications may change results.'))
    story.append(p('Full reproducibility instructions, raw results, HTML reports and source code: <link href="https://github.com/seblom/qwen4-on-freetoken-colibri" color="#205B83">github.com/seblom/qwen4-on-freetoken-colibri</link>', 'SmallCopy'))
    def footer(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(LINE); canvas.line(17*mm, 16*mm, A4[0]-17*mm, 16*mm)
        canvas.setFont('Helvetica', 8); canvas.setFillColor(MUTED)
        canvas.drawString(17*mm, 11*mm, 'Local Qwen coding and inference benchmarks | December 2026')
        canvas.drawRightString(A4[0]-17*mm, 11*mm, f'{doc.page}')
        canvas.restoreState()
    doc = SimpleDocTemplate(str(ROOT/'benchmark_comparison_summary.pdf'), pagesize=A4, leftMargin=17*mm, rightMargin=17*mm, topMargin=16*mm, bottomMargin=20*mm, title='Local Qwen benchmark comparison', author='Qwen benchmark contributors')
    doc.build(story, onFirstPage=footer, onLaterPages=footer)

if __name__ == '__main__':
    main()
