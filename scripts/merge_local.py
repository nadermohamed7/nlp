"""CPU-only fp16 adapter merge used by export_ollama.ps1; no quantized base merge."""
import argparse
import os
os.environ['CUDA_VISIBLE_DEVICES']=''
from pathlib import Path
from local_sft_common import ROOT,local_environment,write_json
local_environment()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--adapter',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--model',default=None)
    p.add_argument('--offline',action='store_true')
    args=p.parse_args()
    import torch
    from peft import PeftConfig,PeftModel
    from transformers import AutoModelForCausalLM,AutoTokenizer
    config=PeftConfig.from_pretrained(str(args.adapter),local_files_only=True)
    name=args.model or config.base_model_name_or_path
    if args.model and args.model!=config.base_model_name_or_path: raise ValueError('Adapter/base model mismatch')
    if args.output.exists() and any(args.output.iterdir()): raise ValueError('Merged directory is not empty; choose a new directory.')
    torch.set_num_threads(max(1,min(4,os.cpu_count() or 1)))
    base=AutoModelForCausalLM.from_pretrained(name,torch_dtype=torch.float16,device_map={'':'cpu'},
        low_cpu_mem_usage=True,local_files_only=args.offline,trust_remote_code=False)
    adapted=PeftModel.from_pretrained(base,str(args.adapter),device_map={'':'cpu'},is_trainable=False,local_files_only=True)
    merged=adapted.merge_and_unload(safe_merge=True)
    # Adapter weights can have been promoted to fp32; enforce an fp16 export.
    merged.to(dtype=torch.float16,device='cpu')
    merged.save_pretrained(args.output,safe_serialization=True,max_shard_size='1GB')
    tok=AutoTokenizer.from_pretrained(str(args.adapter),local_files_only=True)
    tok.save_pretrained(args.output)
    write_json(args.output/'merge_manifest.json',{'base_model':name,'adapter':str(args.adapter.resolve()),
        'device':'cpu','dtype':'float16','chat_template_saved':bool(tok.chat_template)})
    print('CPU fp16 merge saved:',args.output)

if __name__=='__main__': main()
