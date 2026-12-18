import pathlib
import subprocess
import time
import threading


def command(*args):
    return subprocess.check_output(args,text=True,timeout=10).strip()


def sample(container):
    mem={k:int(v.split()[0])//1024 for k,v in (line.split(':',1) for line in pathlib.Path('/proc/meminfo').read_text().splitlines()) if k in ('MemTotal','MemAvailable','SwapTotal','SwapFree')}
    gpu=command('nvidia-smi','--query-gpu=utilization.gpu,memory.used,memory.free,temperature.gpu,power.draw,clocks.sm,clocks.mem','--format=csv,noheader,nounits').splitlines()[0].split(',')
    result=dict(time=time.time(),ram_available_mib=mem['MemAvailable'],ram_used_mib=mem['MemTotal']-mem['MemAvailable'],swap_used_mib=mem['SwapTotal']-mem['SwapFree'])
    for key,value in zip(('gpu_util','vram_used_mib','vram_free_mib','gpu_temp','gpu_watts','gpu_sm_mhz','gpu_mem_mhz'),gpu):
        try: result[key]=float(value)
        except ValueError: result[key]=None
    result['cpu_ticks']=[int(v) for v in pathlib.Path('/proc/stat').read_text().splitlines()[0].split()[1:]]
    try: result['gpu_throttle']=command('nvidia-smi','--query-gpu=clocks_event_reasons.active','--format=csv,noheader,nounits')
    except subprocess.SubprocessError: result['gpu_throttle']=None
    result['swap_io']=dict((k,int(v)) for k,v in (line.split() for line in pathlib.Path('/proc/vmstat').read_text().splitlines()) if k in ('pswpin','pswpout','oom_kill'))
    if container:
        result['container_memory']=command('docker','stats','--no-stream','--format','{{.MemUsage}}',container)
        result['oom']=command('docker','inspect','-f','{{.State.OOMKilled}}',container)=='true'
    else:
        result['container_memory']=None
        result['oom']=False
    return result


class Monitor:
    def __init__(self,container,min_ram=2048,max_swap=512,max_temp=85):
        self.container=container; self.min_ram=min_ram; self.max_swap=max_swap; self.max_temp=max_temp; self.samples=[]; self.error=None; self.stop=threading.Event()
    def __enter__(self):
        self.samples.append(sample(self.container)); self.thread=threading.Thread(target=self.run,daemon=True); self.thread.start(); return self
    def run(self):
        while not self.stop.wait(2):
            try:
                s=sample(self.container)
                previous=self.samples[-1]['cpu_ticks']; current=s['cpu_ticks']; delta=[a-b for a,b in zip(current,previous)]; total=sum(delta[:8]); s['cpu_util_percent']=100*(1-(delta[3]+delta[4])/total) if total>0 else None
                self.samples.append(s)
                if s['oom'] or s['ram_available_mib']<self.min_ram or s['swap_used_mib']-self.samples[0]['swap_used_mib']>self.max_swap or (s['gpu_temp'] or 0)>=self.max_temp:
                    self.error='Hardware threshold exceeded'; subprocess.run(['docker','stop','-t','5',self.container],timeout=20); return
            except Exception as exc:
                self.error=str(exc); return
    def __exit__(self,*args):
        self.stop.set(); self.thread.join()
