import struct,sys,os
d=open(sys.argv[1],'rb').read();out=sys.argv[2]
print(d[:4],struct.unpack('<4I',d[4:20]))
v=struct.unpack('<I',d[4:8])[0]
fl,base=struct.unpack('<IQ',d[20:32]);p=32
if v>=3: dirp=struct.unpack('<Q',d[32:40])[0];p=dirp
else: p=32+64
print('flags',fl,'base',base,'dir',p)
n=struct.unpack('<I',d[p:p+4])[0];p+=4
print(n)
for i in range(n):
    l=struct.unpack('<I',d[p:p+4])[0];p+=4
    name=d[p:p+l].rstrip(b'\0').decode();p+=l
    o,s=struct.unpack('<QQ',d[p:p+16]);p+=32
    f=struct.unpack('<I',d[p:p+4])[0];p+=4
    print(s,f,name)
    name=name.replace('res://','')
    q=os.path.normpath(os.path.join(out,name))
    assert q.startswith(out)
    os.makedirs(os.path.dirname(q),exist_ok=True)
    open(q,'wb').write(d[base+o:base+o+s])
