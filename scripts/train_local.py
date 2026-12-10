"""Single-GPU Windows QLoRA. Full training is opt-in: --smoke-steps is isolated."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import time

from local_sft_common import (ROOT,DEFAULT_MODEL,local_environment,read_jsonl,write_json,
    load_tokenizer,prepare_examples,AssistantCollator,require_cuda,load_quantized)
local_environment()

def arguments():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model',default=DEFAULT_MODEL)
    p.add_argument('--epochs',type=float,default=3)
    p.add_argument('--lr',type=float,default=2e-4)
    p.add_argument('--data-dir',type=Path,default=ROOT/'data/sft')
    p.add_argument('--output-dir',type=Path,default=ROOT/'train/out')
    p.add_argument('--resume',nargs='?',const='auto',default='auto',help='auto, none or checkpoint directory')
    p.add_argument('--smoke-steps',type=int,default=0,help='1..20 optimizer steps, writes ONLY to a smoke directory')
    p.add_argument('--smoke-dir',type=Path,default=ROOT/'train/smoke_1p5b')
    p.add_argument('--offline',action='store_true',help='Use cached model files only')
    p.add_argument('--analyze-only',action='store_true',help='Token-length and mask checks, without loading GPU weights')
    p.add_argument('--check-cuda',action='store_true',help='NF4 backward and paged optimizer probe only')
    return p.parse_args()

def main():
    args=arguments()
    if args.epochs<=0 or args.lr<=0: raise ValueError('epochs and lr must be positive')
    if not 0<=args.smoke_steps<=20: raise ValueError('Smoke test must be at most 20 optimizer steps')
    import torch
    from datasets import Dataset
    from peft import LoraConfig,get_peft_model,prepare_model_for_kbit_training
    from transformers import Trainer,TrainerCallback,set_seed
    from transformers.trainer_utils import get_last_checkpoint
    from trl import SFTConfig,SFTTrainer
    if args.check_cuda:
        _,details=require_cuda(); write_json(ROOT/'train/cuda_check.json',details)
        print(json.dumps(details,indent=2)); return
    out=args.smoke_dir if args.smoke_steps else args.output_dir
    out.mkdir(parents=True,exist_ok=True)
    tok=load_tokenizer(args.model,args.offline)
    train_rows=read_jsonl(args.data_dir/'train.jsonl')
    val_rows=read_jsonl(args.data_dir/'val.jsonl')
    system=(args.data_dir/'system_prompt.txt').read_text(encoding='utf-8')
    for row in train_rows+val_rows:
        if row['messages'][0]!={'role':'system','content':system}: raise ValueError('SYSTEM mismatch in data')
    train,stats=prepare_examples(train_rows,tok)
    val,val_stats=prepare_examples(val_rows,tok,stats['max_seq_len'])
    write_json(out/'length_stats.json',{'train':stats,'val':val_stats})
    print('TOKEN_LENGTHS',json.dumps(stats))
    print('VAL_TOKEN_LENGTHS',json.dumps(val_stats))
    if stats['dropped_no_target'] or val_stats['dropped_no_target']:
        raise ValueError('Cap removes all assistant targets from some examples; inspect length_stats.json before training')
    if args.analyze_only: return
    dtype,cuda_info=require_cuda()
    write_json(out/'cuda_check.json',cuda_info)
    if args.smoke_steps:
        # Ensure the longest capped conversations participate in the memory test.
        count=min(len(train),args.smoke_steps*16)
        ranked=sorted(range(len(train)),key=lambda i:len(train[i]['input_ids']),reverse=True)
        chosen=ranked[:min(16,count)]
        remaining=[i for i in range(len(train)) if i not in chosen]
        needed=count-len(chosen)
        if needed: chosen += [remaining[min(len(remaining)-1,int(i*len(remaining)/needed))] for i in range(needed)]
        train=[train[i] for i in chosen]
        val=sorted(val,key=lambda x:len(x['input_ids']),reverse=True)[:4]
    data_hashes={f:hashlib.sha256((args.data_dir/f).read_bytes()).hexdigest() for f in ['train.jsonl','val.jsonl','system_prompt.txt']}
    config={'model':args.model,'epochs':args.epochs,'lr':args.lr,'max_seq_len':stats['max_seq_len'],
            'lora_r':32,'lora_targets':'all-linear','batch_size':1,'grad_accumulation':16,
            'compute_dtype':str(dtype),'seed':42,'smoke_steps':args.smoke_steps,'data_hashes':data_hashes,
            'assistant_only_loss':'custom exact native-template prefix labels; user/system/padding=-100'}
    ckpt=None
    if args.resume=='auto': ckpt=get_last_checkpoint(str(out))
    elif args.resume!='none':
        ckpt=str(Path(args.resume).resolve())
        if not Path(ckpt,'trainer_state.json').is_file(): raise ValueError('Invalid checkpoint: '+ckpt)
    if ckpt and args.smoke_steps:
        saved_step=json.loads(Path(ckpt,'trainer_state.json').read_text(encoding='utf-8'))['global_step']
        if saved_step>=args.smoke_steps:
            raise ValueError('This smoke checkpoint already reached the requested step cap; choose a fresh smoke directory.')
    old_config=out/'run_config.json'
    if ckpt and old_config.exists():
        old=json.loads(old_config.read_text(encoding='utf-8'))
        for key in ('model','max_seq_len','lora_r','lora_targets','data_hashes','epochs','lr','smoke_steps'):
            if old.get(key)!=config[key]: raise ValueError(f'Resume configuration changed: {key}. Use a new output directory.')
    elif not ckpt and (out/'lora_adapter/adapter_config.json').exists():
        raise ValueError('Adapter already exists without a resumable checkpoint. Choose a new output directory.')
    write_json(old_config,config)
    set_seed(42)
    torch.cuda.reset_peak_memory_stats()
    model=load_quantized(args.model,dtype,args.offline)
    model.config.use_cache=False
    model=prepare_model_for_kbit_training(model,use_gradient_checkpointing=True,
                                          gradient_checkpointing_kwargs={'use_reentrant':False})
    # k-bit preparation promotes frozen embeddings/output heads to fp32; keep
    # those large frozen matrices in compute dtype to conserve laptop VRAM.
    model.get_input_embeddings().to(dtype=dtype)
    model.get_output_embeddings().to(dtype=dtype)
    model=get_peft_model(model,LoraConfig(r=32,lora_alpha=32,lora_dropout=0.0,
                    target_modules='all-linear',bias='none',task_type='CAUSAL_LM'))
    model.print_trainable_parameters()
    csv_path=out/'log.csv'
    step_times=[]
    nvml_peak=0
    try:
        import pynvml
        pynvml.nvmlInit(); gpu_handle=pynvml.nvmlDeviceGetHandleByIndex(0)
    except Exception:
        pynvml=None; gpu_handle=None

    class LocalLog(TrainerCallback):
        started=None
        def sample(self):
            nonlocal nvml_peak
            if pynvml is not None:
                try: nvml_peak=max(nvml_peak,pynvml.nvmlDeviceGetMemoryInfo(gpu_handle).used)
                except Exception: pass
        def on_step_begin(self,args,state,control,**kwargs):
            torch.cuda.synchronize(); self.started=time.perf_counter(); self.sample()
        def on_substep_end(self,args,state,control,**kwargs): self.sample()
        def on_step_end(self,args,state,control,**kwargs):
            torch.cuda.synchronize(); self.sample()
            step_times.append(time.perf_counter()-self.started)
            if state.global_step%10==0: control.should_save=True
        def on_log(self,args,state,control,logs=None,**kwargs):
            fields=['timestamp','step','epoch','loss','eval_loss','learning_rate','grad_norm','seconds_per_optimizer_step','peak_allocated_gib','peak_reserved_gib']
            row={'timestamp':time.strftime('%Y-%m-%dT%H:%M:%S'),'step':state.global_step,'epoch':state.epoch,
                 'seconds_per_optimizer_step':step_times[-1] if step_times else '',
                 'peak_allocated_gib':torch.cuda.max_memory_allocated()/2**30,
                 'peak_reserved_gib':torch.cuda.max_memory_reserved()/2**30}
            row.update({k:(logs or {}).get(k,'') for k in ['loss','eval_loss','learning_rate','grad_norm']})
            existed=csv_path.exists() and csv_path.stat().st_size>0
            with csv_path.open('a',encoding='utf-8',newline='') as f:
                writer=csv.DictWriter(f,fieldnames=fields)
                if not existed: writer.writeheader()
                writer.writerow(row)

    smoke=bool(args.smoke_steps)
    training_args=SFTConfig(output_dir=str(out),num_train_epochs=args.epochs,
        max_steps=args.smoke_steps if smoke else -1,learning_rate=args.lr,
        per_device_train_batch_size=1,per_device_eval_batch_size=1,gradient_accumulation_steps=16,
        gradient_checkpointing=True,gradient_checkpointing_kwargs={'use_reentrant':False},
        bf16=dtype==torch.bfloat16,fp16=dtype==torch.float16,optim='paged_adamw_8bit',
        max_length=stats['max_seq_len'],packing=False,
        dataset_kwargs={'skip_prepare_dataset':True},dataset_num_proc=1,
        # Labels are already checked and masked, including every assistant turn.
        assistant_only_loss=False,completion_only_loss=False,
        dataloader_num_workers=0,dataloader_pin_memory=False,
        eval_strategy='epoch',save_strategy='epoch',save_total_limit=2,
        load_best_model_at_end=True,metric_for_best_model='eval_loss',greater_is_better=False,
        prediction_loss_only=True,eval_accumulation_steps=1,
        logging_strategy='steps',logging_steps=1,logging_first_step=True,
        report_to='none',push_to_hub=False,seed=42,data_seed=42,
        warmup_ratio=.05,lr_scheduler_type='cosine',weight_decay=.01,
        remove_unused_columns=False,save_safetensors=True)
    class LossOnlySFTTrainer(SFTTrainer):
        def compute_loss(self,model,inputs,return_outputs=False,num_items_in_batch=None):
            # TRL's optional entropy/accuracy metrics duplicate full-vocabulary
            # logits. Use the same supervised CE loss without those VRAM copies.
            inputs['use_cache']=False
            return Trainer.compute_loss(self,model,inputs,return_outputs=return_outputs,
                                        num_items_in_batch=num_items_in_batch)

    trainer=LossOnlySFTTrainer(model=model,args=training_args,train_dataset=Dataset.from_list(train),
        eval_dataset=Dataset.from_list(val),processing_class=tok,
        data_collator=AssistantCollator(tok.pad_token_id),callbacks=[LocalLog()])
    start=time.perf_counter()
    try:
        result=trainer.train(resume_from_checkpoint=ckpt)
        trainer.save_state()
        destination=out/('smoke_adapter' if smoke else 'lora_adapter')
        trainer.save_model(str(destination)); tok.save_pretrained(destination)
        steady=step_times[1:] or step_times
        seconds=sum(steady)/len(steady) if steady else None
        full_steps=math.ceil(math.ceil(len(train_rows)/16)*args.epochs)
        report={'status':'passed','smoke':smoke,'global_step':trainer.state.global_step,
                'seconds_per_optimizer_step':seconds,'gradient_accumulation':16,
                'seconds_per_microstep':seconds/16 if seconds else None,
                'wall_seconds':time.perf_counter()-start,
                'peak_allocated_gib':torch.cuda.max_memory_allocated()/2**30,
                'peak_reserved_gib':torch.cuda.max_memory_reserved()/2**30,
                'sampled_device_peak_gib':nvml_peak/2**30 if nvml_peak else None,
                'estimated_full_optimizer_steps':full_steps,
                'estimated_training_hours_excluding_validation':seconds*full_steps/3600 if seconds else None,
                'estimate_note':'Warm-up excluded; longest examples included in smoke; excludes full validation, saving, thermal changes.',
                'best_checkpoint':trainer.state.best_model_checkpoint,
                'best_eval_loss':trainer.state.best_metric,'metrics':result.metrics}
        write_json(out/('smoke_report.json' if smoke else 'training_report.json'),report)
        print('RUN_REPORT',json.dumps(report,indent=2))
    except Exception as exc:
        write_json(out/'failure.json',{'error_type':type(exc).__name__,'error':str(exc),
            'peak_allocated_gib':torch.cuda.max_memory_allocated()/2**30,
            'peak_reserved_gib':torch.cuda.max_memory_reserved()/2**30})
        raise
    finally:
        if pynvml is not None:
            try: pynvml.nvmlShutdown()
            except Exception: pass

if __name__=='__main__': main()
