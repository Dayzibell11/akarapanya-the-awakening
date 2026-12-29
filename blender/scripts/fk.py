import numpy as np,pickle
import os; S=os.environ.get('AKP_WORK','/tmp/akp')+'/'
def q2m(q):
    w,x,y,z=np.moveaxis(q,-1,0); m=np.zeros(q.shape[:-1]+(4,4)); 
    m[...,0,0]=1-2*(y*y+z*z);m[...,0,1]=2*(x*y-w*z);m[...,0,2]=2*(x*z+w*y)
    m[...,1,0]=2*(x*y+w*z);m[...,1,1]=1-2*(x*x+z*z);m[...,1,2]=2*(y*z-w*x)
    m[...,2,0]=2*(x*z-w*y);m[...,2,1]=2*(y*z+w*x);m[...,2,2]=1-2*(x*x+y*y);m[...,3,3]=1
    return m
def fk(R,q,loc):
    n=len(q);out=np.zeros((n,len(R['bones']),4,4));M=q2m(q);hi=R['bones'].index('J_Bip_C_Hips');M[:,hi,:3,3]=loc
    for i,p in enumerate(R['par']):
        L=R['rest'][i] if p<0 else np.linalg.inv(R['rest'][p])@R['rest'][i]
        out[:,i]=(L@M[:,i]) if p<0 else out[:,p]@L@M[:,i]
    return out
