# sample every clip at 60fps -> npz of local quats (rest-relative) + hips loc
import bpy,numpy as np,sys,pickle
from mathutils import Matrix
import os; S=os.environ.get('AKP_WORK','/tmp/akp')+'/'
res={}
for c in ['pakpong','min']:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps=60
    bpy.ops.import_scene.gltf(filepath=S+f'src/{c}.glb')
    arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
    bones=[b.name for b in arm.data.bones]
    par=[bones.index(b.parent.name) if b.parent else -1 for b in arm.data.bones]
    rest=np.array([np.array(b.matrix_local) for b in arm.data.bones])
    clips={}
    for a in bpy.data.actions:
        f0,f1=a.frame_range; n=int(round(f1-f0))+1; fr=np.arange(n)+f0
        q=np.zeros((n,len(bones),4),np.float32); q[...,0]=1; loc=np.zeros((n,3),np.float32)
        for fc in a.layers[0].strips[0].channelbags[0].fcurves:
            if not fc.data_path.startswith('pose.bones'): continue
            b=bones.index(fc.data_path.split('"')[1]); v=[fc.evaluate(x) for x in fr]
            if fc.data_path.endswith('rotation_quaternion'): q[:,b,fc.array_index]=v
            elif fc.data_path.endswith('location') and bones[b].endswith('Hips'): loc[:,fc.array_index]=v
        q/=np.linalg.norm(q,axis=-1,keepdims=True); clips[a.name]=(q,loc)
    res[c]=dict(bones=bones,par=par,rest=rest,clips=clips); print(c,len(clips),list(clips)[:3])
pickle.dump(res,open(S+'clips.pkl','wb'))
