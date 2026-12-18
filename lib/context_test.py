import subprocess
import json

MARKERS=('ALFA-73051','BRAVO-48297','CHARLIE-91623')


def prompt_for(container,target):
    # Tokenizer and chat template from the running checkpoint; reserve generation and template margin.
    code='''import json,sys
from transformers import AutoTokenizer
from freetoken.tokenizer.renderers.qwen4 import Qwen4Renderer
t=AutoTokenizer.from_pretrained('/model/tokenizer-compat',local_files_only=True)
r=Qwen4Renderer(t)
markers=json.loads(sys.argv[2]); target=int(sys.argv[1])-256
unit=' The archival record contains ordinary neutral descriptions of landscape and weather.\\n'
def make(n):
 return 'Secret code one: '+markers[0]+'\\n'+unit*n+'Secret code two: '+markers[1]+'\\n'+unit*n+'Secret code three: '+markers[2]+'\\nReturn all three secret codes exactly, in order.'
def count(p):
 return len(r.render_ids([{'role':'user','content':p}],None,{'reasoning_effort':'off'}))
lo,hi=0,target
while lo<hi:
 mid=(lo+hi+1)//2
 if count(make(mid))<=target: lo=mid
 else: hi=mid-1
p=make(lo); print(json.dumps({'prompt':p,'expected_tokens':count(p)}))'''
    return json.loads(subprocess.check_output(['docker','exec',container,'python','-c',code,str(target),json.dumps(MARKERS)],text=True,timeout=300))
