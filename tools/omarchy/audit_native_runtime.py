"""Bounded native GPU, root-storage, KVM and device-permission audit."""
import ctypes as c
import ctypes.util
import fcntl
import hashlib
import json
import os
from pathlib import Path
import tempfile
import time
results={}
payload=os.urandom(8*1024*1024)
fd,name=tempfile.mkstemp(prefix='omarchy-storage-audit-',dir='/var/tmp')
try:
 start=time.monotonic()
 with os.fdopen(fd,'wb') as stream:
  stream.write(payload);stream.flush();os.fsync(stream.fileno())
 with open(name,'rb') as stream:
  if hasattr(os,'posix_fadvise'):os.posix_fadvise(stream.fileno(),0,0,os.POSIX_FADV_DONTNEED)
  observed=stream.read()
 results['storage_8mib_write_fsync_read']={'passed':hashlib.sha256(observed).digest()==hashlib.sha256(payload).digest(),'seconds':round(time.monotonic()-start,3),'performance_benchmark':False}
finally:Path(name).unlink(missing_ok=True)
for path in ['/dev/kvm','/dev/mpp_service','/dev/rga','/dev/dma_heap/system','/dev/dma_heap/system-uncached']:
 try:
  fd=os.open(path,os.O_RDWR|os.O_CLOEXEC)
  result={'ordinary_user_can_open':True}
  if path=='/dev/kvm':result['api_version']=fcntl.ioctl(fd,0xAE00,0)
  os.close(fd);results[path]=result
 except OSError as error:results[path]={'ordinary_user_can_open':False,'errno':error.errno,'error':str(error)}
def bind(lib,name,restype,args):
 fn=getattr(lib,name);fn.restype=restype;fn.argtypes=args;return fn
try:
 e=c.CDLL(ctypes.util.find_library('EGL'));g=c.CDLL(ctypes.util.find_library('GLESv2'))
 ptr=c.c_void_p;I=c.c_int;U=c.c_uint;F=c.c_float
 getproc=bind(e,'eglGetProcAddress',ptr,[c.c_char_p])
 platform=c.CFUNCTYPE(ptr,U,ptr,c.POINTER(I))(getproc(b'eglGetPlatformDisplayEXT'))
 display=platform(0x31DD,None,None);major=I();minor=I()
 assert bind(e,'eglInitialize',U,[ptr,c.POINTER(I),c.POINTER(I)])(display,c.byref(major),c.byref(minor))
 assert bind(e,'eglBindAPI',U,[U])(0x30A0)
 config=ptr();count=I();attrs=(I*15)(0x3033,1,0x3040,4,0x3024,8,0x3023,8,0x3022,8,0x3021,8,0x3038,0,0)
 assert bind(e,'eglChooseConfig',U,[ptr,c.POINTER(I),c.POINTER(ptr),I,c.POINTER(I)])(display,attrs,c.byref(config),1,c.byref(count)) and count.value
 context=bind(e,'eglCreateContext',ptr,[ptr,ptr,ptr,c.POINTER(I)])(display,config,None,(I*3)(0x3098,2,0x3038))
 surface=bind(e,'eglCreatePbufferSurface',ptr,[ptr,ptr,c.POINTER(I)])(display,config,(I*5)(0x3057,16,0x3056,16,0x3038))
 assert bind(e,'eglMakeCurrent',U,[ptr,ptr,ptr,ptr])(display,surface,surface,context)
 renderer=bind(g,'glGetString',c.c_char_p,[U])(0x1F01).decode()
 def shader(kind,source):
  handle=bind(g,'glCreateShader',U,[U])(kind)
  text=c.c_char_p(source);bind(g,'glShaderSource',None,[U,I,c.POINTER(c.c_char_p),c.POINTER(I)])(handle,1,c.byref(text),None)
  bind(g,'glCompileShader',None,[U])(handle);ok=I()
  bind(g,'glGetShaderiv',None,[U,U,c.POINTER(I)])(handle,0x8B81,c.byref(ok));assert ok.value
  return handle
 vertex=shader(0x8B31,b'attribute vec2 position; void main(){gl_Position=vec4(position,0.0,1.0);}')
 fragment=shader(0x8B30,b'precision mediump float; void main(){gl_FragColor=vec4(0.25,0.5,0.75,1.0);}')
 program=bind(g,'glCreateProgram',U,[])()
 for handle in [vertex,fragment]:bind(g,'glAttachShader',None,[U,U])(program,handle)
 bind(g,'glBindAttribLocation',None,[U,U,c.c_char_p])(program,0,b'position')
 bind(g,'glLinkProgram',None,[U])(program);ok=I()
 bind(g,'glGetProgramiv',None,[U,U,c.POINTER(I)])(program,0x8B82,c.byref(ok));assert ok.value
 bind(g,'glUseProgram',None,[U])(program)
 vertices=(F*6)(-1,-1,3,-1,-1,3)
 bind(g,'glVertexAttribPointer',None,[U,I,U,c.c_ubyte,I,ptr])(0,2,0x1406,0,0,c.cast(vertices,ptr))
 bind(g,'glEnableVertexAttribArray',None,[U])(0)
 bind(g,'glViewport',None,[I,I,I,I])(0,0,16,16)
 bind(g,'glDrawArrays',None,[U,I,I])(4,0,3)
 pixel=(c.c_ubyte*4)();bind(g,'glReadPixels',None,[I,I,I,I,U,U,ptr])(8,8,1,1,0x1908,0x1401,c.cast(pixel,ptr))
 error=bind(g,'glGetError',U,[])()
 values=list(pixel);passed=error==0 and all(abs(a-b)<=1 for a,b in zip(values,[64,128,191,255]))
 results['gpu_shader_render_readback']={'passed':passed,'renderer':renderer,'hardware_renderer':'Mali' in renderer and 'llvmpipe' not in renderer,'pixel':values,'gl_error':error}
 bind(e,'eglMakeCurrent',U,[ptr,ptr,ptr,ptr])(display,None,None,None)
 bind(e,'eglDestroySurface',U,[ptr,ptr])(display,surface);bind(e,'eglDestroyContext',U,[ptr,ptr])(display,context);bind(e,'eglTerminate',U,[ptr])(display)
except Exception as error:results['gpu_shader_render_readback']={'passed':False,'error':repr(error)}
print(json.dumps(results,indent=2),flush=True)

