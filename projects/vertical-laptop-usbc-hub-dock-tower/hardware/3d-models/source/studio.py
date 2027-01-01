# SPDX-License-Identifier: MIT
# Apply metric transforms and save the isolated assembly for review.
def metric(ob):
 if ob.type=='MESH':
  ob.data.transform(Matrix.Scale(.001,4));ob.location*=.001
  # Give individual editable parts a useful local centre.
  coords=np.asarray([v.co[:] for v in ob.data.vertices]);center=Vector((coords.min(axis=0)+coords.max(axis=0))/2)
  ob.data.transform(Matrix.Translation(-center));ob.location+=center;ob.data.update()
 elif ob.type=='FONT':ob.location*=.001;ob.data.size*=.001;ob.data.extrude*=.001
bpy.context.view_layer.update()
for ob in list(s.objects):metric(ob)
bpy.context.view_layer.update()
checks=[]
for x,y,ax,v in links:
 lo,hi=bounds(x)[ax];left,right=bounds(y)[ax];overlap=(min(hi,right)-max(lo,left))*1000
 assert overlap>=v-.001,(x.name,y.name)
 checks.append(dict(a=x.name,b=y.name,axis=ax,overlap_mm=round(float(overlap),4),minimum_mm=v))
(W/'bearing.json').write_text(json.dumps(checks,indent=2))
for screen in bpy.data.screens:
 for ar in screen.areas:
  if ar.type=='VIEW_3D':
   area=ar.spaces.active;area.clip_start=.0005;area.region_3d.view_distance=.325;area.region_3d.view_location=(0,0,.038);area.region_3d.view_rotation=Vector((-.58,1,-.61)).to_track_quat('-Z','Y');area.shading.color_type='MATERIAL';area.overlay.show_overlays=False
bpy.ops.wm.save_as_mainfile(filepath=str(W/'02_assembly.blend'))
