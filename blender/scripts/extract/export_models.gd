extends SceneTree
var OUT=OS.get_environment("AKP_WORK")+"/src/"
func _init():
	for c in ["pakpong","min"]:
		var r=load("res://assets/characters/%s/model.glb"%c).instantiate()
		root.add_child(r)
		var ap=AnimationPlayer.new(); ap.name="AP"; r.add_child(ap); ap.owner=r
		ap.root_node=ap.get_path_to(r)
		var lib=AnimationLibrary.new()
		for a in ["fight","loco"]:
			var l=load("res://assets/anims/%s.res"%a)
			for n in l.get_animation_list():
				var s=String(n)
				if a=="loco" and not s.begins_with(c+"-"): continue
				var an=l.get_animation(n).duplicate(); lib.add_animation(s.replace(c+"-","L_"),an)
		ap.add_animation_library("",lib)
		var d=GLTFDocument.new(); var st=GLTFState.new()
		print(c, d.append_from_scene(r,st), " ", d.write_to_filesystem(st,OUT+c+".glb"))
		DirAccess.make_dir_recursive_absolute(OUT+"tex/"+c)
		for f in ["body","bottoms","brow","eyelash","eyeline","eyewhite","face","hair","hair1","hair2","hairback","highlight","iris","mouth","neck","shoes","tops","band"]:
			var p="res://assets/characters/%s/%s.webp"%[c,f]
			if ResourceLoader.exists(p):
				var im=load(p).get_image(); if im.is_compressed(): im.decompress()
				im.clear_mipmaps(); im.save_png(OUT+"tex/%s/%s.png"%[c,f]); print(f,im.get_size())
	quit()
