"""One Stop | Windows build & screening room. All drawing and sound in studio/*.blood.
This program handles Blood 0.0.28 compilation, buffers, preview I/O and codecs only.
"""
from pathlib import Path
import subprocess as sp, threading, ctypes as c, re, sys, os, time, argparse
import llvmlite.binding as llvm
import numpy as np
import imageio_ffmpeg as io
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parent
os.chdir(root)
for d in ('qa','tmp','out'): Path(d).mkdir(exist_ok=True)
blood=root.parent/'.tools/blood/bin/blood.exe'
if not blood.is_file():blood=os.environ.get('BLOOD','blood')
os.environ['BLOOD_CACHE_DIR']=str(root.parent/'.tools/cache') if (root.parent/'.tools/cache').is_dir() else str(root/'tmp/cache')
llvm.initialize_native_target()
llvm.initialize_native_asmprinter()
tm=llvm.Target.from_default_triple().create_target_machine(cpu=llvm.get_host_cpu_name(),features=llvm.get_host_cpu_features().flatten(),opt=3)
bindings=[]
def build(fast=False):
    start=time.time()
    folder=root/'tmp/ir'
    sp.run([blood,'build','--emit','ir','-o',folder],cwd='studio',check=True)
    parts=[]
    for f in sorted(folder.glob('*.ll')):
        if not re.search(r'-(const_shard|shard_)',f.name):continue
        ir=f.read_text(encoding='utf-8')
        for entry in ('image','sound'):
            x=re.search(r'define [^\n]*@(blood\$tram_tram\.'+entry+r'\$[a-f0-9]+)\(',ir)
            if x:
                # Export a calling convention adapter. Blood function uses a slice descriptor.
                ir+=f'\ndefine i64 @host_{entry}(ptr %desc, i64 %a, i64 %b, i64 %c) {{\n  %r = call fastcc i64 @{x[1]}(ptr %desc,i64 %a,i64 %b,i64 %c)\n  ret i64 %r\n}}\n'
        parts.append(llvm.parse_assembly(ir))
    m=parts.pop(0)
    for other in parts:m.link_in(other)
    m.data_layout=str(tm.target_data)
    for x in [*m.functions,*m.global_variables]:
        if not x.is_declaration and not x.name.startswith(('host_','llvm.')):
            x.visibility='default'
            x.linkage='internal'
    m.verify()
    pb=llvm.create_pass_builder(tm,llvm.PipelineTuningOptions(speed_level=1 if fast else 3))
    pm=llvm.create_new_module_pass_manager()
    pm.add_global_dead_code_eliminate_pass()
    pm.add_strip_dead_prototype_pass()
    pm.run(m,pb)
    print('lowered',round(time.time()-start,2),flush=True)
    if not fast: pb.getModulePassManager().run(m,pb)
    else:
        opt=llvm.create_new_module_pass_manager()
        opt.add_sroa_pass()
        opt.add_instruction_combine_pass()
        opt.add_simplify_cfg_pass()
        opt.run(m,pb)
    m.verify()
    print('optimised',round(time.time()-start,2),flush=True)
    (root/'tmp/film.bc').write_bytes(m.as_bitcode())
    return m
def link(m):
    global engine
    for fn in m.functions:
        if fn.is_declaration and not fn.name.startswith('llvm.'):
            if not fn.name.startswith('__blood_trap'):raise ValueError(fn.name)
            def trap(site,name=fn.name):
                print('Blood trap',name,hex(site or 0),flush=True)
                os._exit(99)
            callback=c.CFUNCTYPE(None,c.c_void_p)(trap)
            bindings.append(callback)
            llvm.add_symbol(fn.name,c.cast(callback,c.c_void_p).value)
    engine=llvm.create_mcjit_compiler(m,tm)
    engine.finalize_object()
    def bind(name):
        p=engine.get_function_address('host_'+name)
        if p:return c.CFUNCTYPE(c.c_uint64,c.c_void_p,c.c_uint64,c.c_uint64,c.c_uint64)(p)
    return bind('image'),bind('sound')
class Slice(c.Structure):
    _fields_=[('start',c.c_void_p),('length',c.c_uint64)]
def call(func,buf,*args):
    s=Slice(buf.ctypes.data,buf.size)
    return func(c.byref(s),*args)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('frames',type=int,nargs='*')
    p.add_argument('-w','--width',type=int,default=960)
    p.add_argument('--fast',action='store_true')
    p.add_argument('--reuse',action='store_true')
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    start=time.time()
    draw,sound=link(llvm.parse_bitcode(Path('tmp/film.bc').read_bytes()) if args.reuse else build(args.fast))
    assert draw
    print('linked',round(time.time()-start,2),flush=True)
    if args.check:sys.exit()
    w=args.width
    h=w*9//16
    for i in args.frames or [0]:
        buf=np.zeros(w*h*5,np.uint32)
        st=time.time()
        n=call(draw,buf,w,h,i)
        print(i,n,hex(int(buf[0])),round(time.time()-st,4),flush=True)
        Image.frombytes('RGB',(w,h),buf[:w*h].tobytes(),'raw','BGRX').save('qa/%04d.png'%i)
