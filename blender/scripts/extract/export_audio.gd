extends SceneTree
func dump(p,out,maxs):
	var st=load(p); var L=min(st.get_length(),maxs); var pb=st.instantiate_playback(); pb.start(0)
	var sr=int(AudioServer.get_mix_rate()); var n=int(L*sr); var b=PackedByteArray(); b.resize(n*4); var i=0
	while i<n:
		var f=pb.mix_audio(1.0,min(4096,n-i))
		if f.size()==0: break
		for v in f:
			b.encode_s16(i*4,int(clamp(v.x,-1,1)*32767)); b.encode_s16(i*4+2,int(clamp(v.y,-1,1)*32767)); i+=1
			if i>=n: break
	var w=AudioStreamWAV.new(); w.format=AudioStreamWAV.FORMAT_16_BITS; w.stereo=true; w.mix_rate=sr; w.data=b; w.save_to_wav(out)
func _init():
	var o=OS.get_environment("AKP_WORK")+"/src/sfx/"
	print(AudioServer.get_mix_rate())
	for f in ["music/battle","music/fragile_symphony","sfx/amb_rooftop","sfx/block_1","sfx/burst","sfx/charge_1","sfx/charge_2","sfx/dash_1","sfx/dash_2","sfx/evade","sfx/freeze","sfx/hit_frost_1","sfx/hit_frost_2","sfx/hit_frost_3","sfx/hit_heavy_1","sfx/hit_heavy_2","sfx/hit_kinetic_1","sfx/hit_kinetic_4","sfx/ice_grave","sfx/ice_spikes_1","sfx/ice_spikes_2","sfx/kick_1","sfx/kick_2","sfx/land_1","sfx/land_2","sfx/parry_1","sfx/punch_1","sfx/release","sfx/shatter","sfx/smash_1","sfx/smash_2","sfx/smash_3","sfx/step_run_1","sfx/step_run_2","sfx/step_run_3","sfx/step_run_4","sfx/swing_1","sfx/swing_2","sfx/ult","sfx/ult_ready","sfx/wave","sfx/whoosh_1","sfx/whoosh_2","sfx/whoosh_3","sfx/whoosh_heavy_1","sfx/whoosh_heavy_2","voice/m1_p1","voice/m1_m1","voice/m1_m2","voice/ult_min","voice/ult_pakpong","voice/fin_last_pakpong"]:
		dump("res://assets/audio/%s.ogg"%f,o+f.get_file()+".wav",75.0)
	var jf=load("res://assets/fonts/NotoSansJP-Credit.ttf"); var a=FileAccess.open(OS.get_environment("AKP_WORK")+"/jp.ttf",FileAccess.WRITE); a.store_buffer(jf.data)
	quit()
