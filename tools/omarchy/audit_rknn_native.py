"""Run three synthetic-input inferences with an existing RK3576 model."""
from pathlib import Path
import ctypes as c
import json,math,time,hashlib
work=Path('/var/tmp/omarchy-hardware-audit-20261210')
class Counts(c.Structure):_fields_=[('n_input',c.c_uint32),('n_output',c.c_uint32)]
class Attr(c.Structure):
 _fields_=[('index',c.c_uint32),('n_dims',c.c_uint32),('dims',c.c_uint32*16),('name',c.c_char*256),('n_elems',c.c_uint32),('size',c.c_uint32),('fmt',c.c_int),('type',c.c_int),('qnt_type',c.c_int),('fl',c.c_int8),('zp',c.c_int32),('scale',c.c_float),('w_stride',c.c_uint32),('size_with_stride',c.c_uint32),('pass_through',c.c_uint8),('h_stride',c.c_uint32)]
class Version(c.Structure):_fields_=[('api',c.c_char*256),('driver',c.c_char*256)]
class Input(c.Structure):_fields_=[('index',c.c_uint32),('buf',c.c_void_p),('size',c.c_uint32),('pass_through',c.c_uint8),('type',c.c_int),('fmt',c.c_int)]
class Output(c.Structure):_fields_=[('want_float',c.c_uint8),('is_prealloc',c.c_uint8),('index',c.c_uint32),('buf',c.c_void_p),('size',c.c_uint32)]
assert c.sizeof(Attr)==376 and c.sizeof(Input)==32 and c.sizeof(Output)==24
lib=c.CDLL(str(work/'librknnrt.so'))
def fn(name,args):
 f=getattr(lib,name);f.argtypes=args;f.restype=c.c_int;return f
U=c.c_uint32;Ctx=c.c_uint64;P=c.c_void_p
init=fn('rknn_init',[c.POINTER(Ctx),P,U,U,P]);query=fn('rknn_query',[Ctx,c.c_int,P,U]);destroy=fn('rknn_destroy',[Ctx])
inputs_set=fn('rknn_inputs_set',[Ctx,U,c.POINTER(Input)]);run=fn('rknn_run',[Ctx,P]);get=fn('rknn_outputs_get',[Ctx,U,c.POINTER(Output),P]);release=fn('rknn_outputs_release',[Ctx,U,c.POINTER(Output)])
model=(work/'court_mobilenetv3_rk3576_fp16.rknn').read_bytes();buf=c.create_string_buffer(model);ctx=Ctx()
report={'model_sha256':hashlib.sha256(model).hexdigest(),'input':'synthetic zeros','personal_images_used':False}
rc=init(c.byref(ctx),buf,len(model),0,None);report['init_return']=rc
if rc:print(json.dumps(report,indent=2));raise SystemExit(1)
try:
 count=Counts();assert query(ctx,0,c.byref(count),c.sizeof(count))==0
 assert count.n_input==1 and 1<=count.n_output<=16
 version=Version();assert query(ctx,5,c.byref(version),c.sizeof(version))==0
 report['runtime']=version.api.decode();report['driver']=version.driver.decode()
 attr=Attr();assert query(ctx,1,c.byref(attr),c.sizeof(attr))==0
 assert 1<=attr.n_elems<=16*1024*1024
 report['input_dims']=list(attr.dims)[:attr.n_dims]
 data=(c.c_uint8*attr.n_elems)()
 inputs=(Input*1)();inputs[0].index=0;inputs[0].buf=c.cast(data,P);inputs[0].size=attr.n_elems;inputs[0].type=3;inputs[0].fmt=1
 assert inputs_set(ctx,1,inputs)==0
 durations=[];samples=[]
 for iteration in range(3):
  start=time.monotonic();assert run(ctx,None)==0
  outputs=(Output*count.n_output)()
  for n in range(count.n_output):outputs[n].want_float=1;outputs[n].index=n
  assert get(ctx,count.n_output,outputs,None)==0
  try:
   durations.append(round((time.monotonic()-start)*1000,3))
   for out in outputs:
    assert out.buf and out.size>0
    array=c.cast(out.buf,c.POINTER(c.c_float))
    values=[float(array[i]) for i in range(min(16,out.size//4))]
    assert all(math.isfinite(v) for v in values)
    if iteration==0:samples.append({'bytes':out.size,'first_values':values})
  finally:assert release(ctx,count.n_output,outputs)==0
 report.update(passed=True,iterations=3,inference_ms=durations,outputs=samples,performance_benchmark=False)
finally:destroy(ctx)
print(json.dumps(report,indent=2),flush=True)

