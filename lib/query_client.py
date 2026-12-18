#!/usr/bin/env python3
import argparse
import base64
import json
import pathlib
import sys
import time
import urllib.request


def api(base, path, body=None, timeout=300):
    req = urllib.request.Request(base + path, data=None if body is None else json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    return urllib.request.urlopen(req, timeout=timeout)


def model_id(base, timeout):
    with api(base, '/v1/models', timeout=timeout) as response:
        return json.load(response)['data'][0]['id']


def image_part(path, resize=None):
    data = pathlib.Path(path).read_bytes()
    if data.startswith(b'\x89PNG\r\n\x1a\n'):
        mime = 'image/png'
    elif data.startswith(b'\xff\xd8\xff'):
        mime = 'image/jpeg'
    elif data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        mime = 'image/webp'
    else:
        raise ValueError(f'Unsupported image format: {path}')
    if resize:
        from PIL import Image
        import io
        with Image.open(io.BytesIO(data)) as img:
            img.thumbnail((resize,resize)); buffer=io.BytesIO(); img.convert('RGB').save(buffer,format='PNG'); data=buffer.getvalue(); mime='image/png'
    return {'type': 'image_url', 'image_url': {'url': f'data:{mime};base64,' + base64.b64encode(data).decode('ascii')}}


def completion(base, model, messages, max_tokens=256, temperature=0, top_p=1, timeout=300, stream=True, callback=None, reasoning_effort="off"):
    body = dict(model=model, messages=messages, max_tokens=max_tokens, temperature=temperature, top_p=top_p, stream=stream, reasoning_effort=reasoning_effort)
    if stream:
        body['stream_options'] = {'include_usage': True}
    t0 = time.monotonic(); first = last = None; content = []; reasoning = []; usage = {}; timings = {}; finish = None
    with api(base, '/v1/chat/completions', body, timeout) as response:
        if stream:
            for raw in response:
                if not raw.startswith(b'data:'):
                    continue
                data = raw[5:].strip()
                if data == b'[DONE]':
                    break
                event = json.loads(data)
                if event.get('error'):
                    raise RuntimeError(event['error'])
                usage = event.get('usage') or usage
                timings = event.get('timings') or timings
                for choice in event.get('choices', []):
                    delta = choice.get('delta', {})
                    finish = choice.get('finish_reason') or finish
                    for field, chunks in [('reasoning_content', reasoning), ('content', content)]:
                        value = delta.get(field)
                        if value:
                            now = time.monotonic(); first = first or now; last = now
                            chunks.append(value)
                            if callback:
                                callback(field, value)
        else:
            event = json.load(response); choice = event['choices'][0]; msg = choice['message']
            content.append(msg.get('content') or ''); reasoning.append(msg.get('reasoning_content') or '')
            usage = event.get('usage') or {}; timings = event.get('timings') or {}; finish = choice.get('finish_reason')
    total = time.monotonic() - t0; out = usage.get('completion_tokens'); inp = usage.get('prompt_tokens')
    return dict(timings=timings, prefill_server_tps=timings.get('prompt_per_second'), generation_server_tps=timings.get('predicted_per_second'), content=''.join(content), reasoning_content=''.join(reasoning), usage=usage, finish_reason=finish, seconds=total, ttft=first-t0 if first else None, input_tokens=inp, output_tokens=out, generation_tps=(out-1)/(last-first) if out and out>1 and first and last>first else None, prefill_estimate_tps=inp/(first-t0) if inp and first else None)


def main():
    p=argparse.ArgumentParser(description='Local Qwen4 API client'); p.add_argument('text', nargs='*'); p.add_argument('--query'); p.add_argument('--prompt-file'); p.add_argument('--image', action='append',default=[]); p.add_argument('--resize',type=int,help='Maximum image dimension in pixels (requires Pillow)'); p.add_argument('--system'); p.add_argument('--model'); p.add_argument('--host',default='127.0.0.1'); p.add_argument('--port',type=int,default=28080); p.add_argument('--temperature',type=float,default=0); p.add_argument('--top-p',type=float,default=1); p.add_argument('--max-tokens',type=int,default=2048); p.add_argument('--timeout',type=float,default=300); p.add_argument('--stream',action=argparse.BooleanOptionalAction,default=True); p.add_argument('--json',action='store_true'); p.add_argument('--output'); p.add_argument('--interactive',action='store_true'); p.add_argument('--show-reasoning',action='store_true'); p.add_argument('--reasoning-effort',choices=['off','low','high','xhigh']); a=p.parse_args()
    base=f'http://{a.host}:{a.port}'; model=a.model or model_id(base,a.timeout); messages=[]
    if a.system: messages.append({'role':'system','content':a.system})
    prompt=a.query or (' '.join(a.text) if a.text else None)
    if a.prompt_file: prompt=pathlib.Path(a.prompt_file).read_text()
    if not prompt and not a.interactive: p.error('Specify a query')
    while True:
        if prompt is None:
            try: prompt=input('You> ')
            except EOFError: break
            if prompt.strip() in ('/exit','/quit'): break
            if not prompt.strip(): prompt=None; continue
        content=[{'type':'text','text':prompt}]+[image_part(x,a.resize) for x in a.image] if a.image else prompt
        messages.append({'role':'user','content':content})
        def show(field, value):
            if field=='content': print(value,end='',flush=True)
            elif a.show_reasoning: print(value,end='',file=sys.stderr,flush=True)
        result=completion(base,model,messages,a.max_tokens,a.temperature,a.top_p,a.timeout,a.stream,None if a.json else show,a.reasoning_effort or ("high" if a.show_reasoning else "off"))
        if a.json: print(json.dumps(result,ensure_ascii=False,indent=2))
        elif not a.stream: print(result['content'])
        else: print()
        if a.show_reasoning and not a.stream: print(result['reasoning_content'],file=sys.stderr)
        print(json.dumps({k:v for k,v in result.items() if k not in ('content','reasoning_content','usage')},ensure_ascii=False),file=sys.stderr)
        if a.output: pathlib.Path(a.output).write_text(json.dumps(result,ensure_ascii=False,indent=2) if a.json else result['content'])
        messages.append({'role':'assistant','content':result['content']}); prompt=None
        if not a.interactive: break

if __name__=='__main__':
    try: main()
    except (OSError,ValueError,RuntimeError) as exc:
        print(f'API error: {exc}',file=sys.stderr); sys.exit(1)
