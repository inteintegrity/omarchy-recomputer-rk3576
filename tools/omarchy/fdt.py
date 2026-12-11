"""Small read-only FDT decoder used for semantic patch verification."""
import struct
from pathlib import Path

def decode(path):
    data=Path(path).read_bytes()
    h=struct.unpack_from('>10I',data)
    magic,total,off_struct,off_strings,off_reserve,version,compatible,bootcpu,size_strings,size_struct=h
    assert magic==0xd00dfeed and total<=len(data) and version>=17
    strings=data[off_strings:off_strings+size_strings]
    nodes={};stack=[];i=off_struct
    def cstr(buf,index):
        end=buf.index(b'\0',index)
        return buf[index:end].decode('utf-8'),end+1
    while i<off_struct+size_struct:
        token=struct.unpack_from('>I',data,i)[0];i+=4
        if token==1:
            name,i=cstr(data,i);i=(i+3)&~3;stack.append(name)
            nodes.setdefault('/'+'/'.join(stack[1:]),{})
        elif token==2:stack.pop()
        elif token==3:
            length,offset=struct.unpack_from('>II',data,i);i+=8
            name,_=cstr(strings,offset)
            nodes['/'+'/'.join(stack[1:])][name]=data[i:i+length];i=(i+length+3)&~3
        elif token==4:continue
        elif token==9:break
        else:raise ValueError('Unknown FDT token')
    assert not stack
    end=off_reserve
    while True:
        address,length=struct.unpack_from('>QQ',data,end);end+=16
        if address==length==0:break
    return nodes,data[off_reserve:end],bootcpu
