"""Shared local-only tokenization, quantization and assistant-label masking."""
import json
import math
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODEL = 'Qwen/Qwen2.5-1.5B-Instruct'

def local_environment():
    # Downloads are local caches only; no experiment trackers, uploads or cloud compute.
    os.environ.setdefault('HF_HOME', str(ROOT / 'train/hf_cache'))
    os.environ.setdefault('HF_HUB_DISABLE_TELEMETRY', '1')
    os.environ.setdefault('DO_NOT_TRACK', '1')
    os.environ.setdefault('WANDB_DISABLED', 'true')
    os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')

def read_jsonl(path):
    with Path(path).open(encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]

def write_json(path, data):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')

def load_tokenizer(model, offline=False):
    from transformers import AutoTokenizer
    tok=AutoTokenizer.from_pretrained(model,local_files_only=offline,trust_remote_code=False)
    if not tok.chat_template: raise ValueError('Model tokenizer has no chat template.')
    if tok.pad_token_id is None: tok.pad_token=tok.eos_token
    tok.padding_side='right'
    return tok

def assistant_example(tok,messages):
    """Keep native rendering; verify prefix boundaries before assigning assistant labels.

    Qwen2.5's native template does not expose generation masks. Computing exact
    token prefixes avoids a template rewrite and masks every non-assistant turn.
    """
    ids=tok.apply_chat_template(messages,tokenize=True,add_generation_prompt=False)
    labels=[-100]*len(ids)
    ranges=[]
    for i,m in enumerate(messages):
        if m['role']!='assistant': continue
        before=tok.apply_chat_template(messages[:i],tokenize=True,add_generation_prompt=True)
        after=tok.apply_chat_template(messages[:i+1],tokenize=True,add_generation_prompt=False)
        if ids[:len(before)]!=before or ids[:len(after)]!=after:
            raise ValueError('Chat-template prefix is not token-stable; refusing unsafe assistant masking.')
        if len(after)<=len(before): raise ValueError('Empty assistant span.')
        labels[len(before):len(after)]=ids[len(before):len(after)]
        ranges.append([len(before),len(after)])
    if not ranges: raise ValueError('No assistant target tokens.')
    return {'input_ids':ids,'attention_mask':[1]*len(ids),'labels':labels},ranges

def length_statistics(lengths):
    values=sorted(lengths)
    def pct(p): return values[max(0,math.ceil(p*len(values))-1)]
    return dict(count=len(values),min=values[0],mean=sum(values)/len(values),
                p50=pct(.5),p90=pct(.9),p95=pct(.95),p99=pct(.99),max=values[-1])

def prepare_examples(rows,tok,max_length=None):
    examples=[]; ranges=[]
    for row in rows:
        ex,spans=assistant_example(tok,row['messages'])
        examples.append(ex); ranges.append(spans)
    stats=length_statistics([len(e['input_ids']) for e in examples])
    # Use the actual maximum if all fit, otherwise the hard 512-token hardware cap.
    chosen=min(512,stats['max']) if max_length is None else max_length
    if not 1<=chosen<=512: raise ValueError('max_length must be within 1..512.')
    shortened=[]; dropped=[]
    for i,ex in enumerate(examples):
        cut={k:v[:chosen] for k,v in ex.items()}
        if not any(x!=-100 for x in cut['labels'][1:]):
            dropped.append(i); continue
        shortened.append(cut)
    stats.update(max_seq_len=chosen,truncated_examples=sum(len(e['input_ids'])>chosen for e in examples),
                 dropped_no_target=len(dropped),dropped_row_indices=dropped,
                 partial_assistant_examples=sum(any(a<chosen<b for a,b in rs) for rs in ranges))
    return shortened,stats

class AssistantCollator:
    def __init__(self,pad_token_id): self.pad_token_id=pad_token_id
    def __call__(self,features):
        import torch
        width=max(len(x['input_ids']) for x in features)
        return {k:torch.tensor([x[k]+[fill]*(width-len(x[k])) for x in features],dtype=torch.long)
                for k,fill in [('input_ids',self.pad_token_id),('attention_mask',0),('labels',-100)]}

def require_cuda():
    import torch
    import bitsandbytes as bnb
    if not torch.cuda.is_available(): raise RuntimeError('CUDA unavailable: torch.cuda.is_available() is False')
    # Execute both an NF4 CUDA matmul/backward and a paged 8-bit optimizer update.
    dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    layer=bnb.nn.Linear4bit(64,64,bias=False,compute_dtype=dtype,quant_type='nf4',compress_statistics=True).cuda()
    x=torch.randn(2,64,device='cuda',dtype=dtype,requires_grad=True)
    layer(x).float().sum().backward()
    # >100k entries exercises bitsandbytes' paged/UVM state allocation too.
    param=torch.nn.Parameter(torch.randn(131072,device='cuda'))
    opt=bnb.optim.PagedAdamW8bit([param],lr=2e-4)
    param.square().mean().backward(); opt.step(); torch.cuda.synchronize()
    details={'torch':torch.__version__,'cuda':torch.version.cuda,'bitsandbytes':bnb.__version__,
             'gpu':torch.cuda.get_device_name(0),'compute_dtype':str(dtype),
             'total_vram_gib':torch.cuda.get_device_properties(0).total_memory/2**30,
             'nf4_backward_and_paged_optimizer':'passed'}
    del layer,x,param,opt
    torch.cuda.empty_cache()
    return dtype,details

def load_quantized(model,dtype,offline=False):
    from transformers import AutoModelForCausalLM,BitsAndBytesConfig
    quant=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4',
                            bnb_4bit_use_double_quant=True,bnb_4bit_compute_dtype=dtype)
    return AutoModelForCausalLM.from_pretrained(model,quantization_config=quant,
        torch_dtype=dtype,device_map={'':0},attn_implementation='sdpa',
        low_cpu_mem_usage=True,local_files_only=offline,trust_remote_code=False)
