# Ink is separate from the printed substrates. Curves converted to portable outlines.
fonts={}
def label(s,x,y,z,h,a,style='Bold',space=1,back=False,curved=False):
 p=pathlib.Path(os.getenv('PB_FONTS','/usr/share/fonts/truetype/liberation'))/('LiberationSans-'+style+'.ttf')
 if style not in fonts and p.exists():fonts[style]=bpy.data.fonts.load(str(p))
 c=bpy.data.curves.new('Pad print','FONT');c.body=s;c.size=1;c.resolution_u=6;c.align_x='CENTER';c.align_y='CENTER';c.space_character=space
 if style in fonts:c.font=fonts[style]
 temp=bpy.data.objects.new('outline',c);cs[3].objects.link(temp);bpy.context.view_layer.update();me=bpy.data.meshes.new_from_object(temp.evaluated_get(bpy.context.evaluated_depsgraph_get()));bpy.data.objects.remove(temp,do_unlink=True);bpy.data.curves.remove(c)
 mi=[min(v.co[i] for v in me.vertices) for i in (0,1)];ma=[max(v.co[i] for v in me.vertices) for i in (0,1)];k=h/(ma[1]-mi[1])
 for v in me.vertices:
  u=(v.co.x-(mi[0]+ma[0])/2)*k;w=(v.co.y-(mi[1]+ma[1])/2)*k;v.co=(x+(-u if back else u),y+w,z+(.0057*(w+3.05)**2+.005*u*u if curved else 0))
 if back:me.flip_normals()
 ob=bpy.data.objects.new('Ink | '+s,me);cs[3].objects.link(ob);me.materials.append(a);return ob
for k,(x,y) in keys.items():label(k,x,y,19.877,3.48,navy if k in 'XY' else white)
for k,(x,y) in pills.items():label(k,x,-43.1,18.118,1.29,navy,space=1.09)
for k,(x,y) in shoulders.items():label(k,x,y+3.05,.468,2.35,white,back=True,curved=True)
label('PocketBit',-12.75,46.44,20.02,2.95,white,'BoldItalic')
for j,c in enumerate([vio,lilac,orange]):box('Dawn',-27.35+1.56*j,46.4,1.17,2.85,.12,20.014,20.031,c,3,ang=-16)
label('R E T R O',20.7,46.46,20.02,1.48,mist,space=1.08);disk('Status',28.4,46.4,.71,20.01,20.06,mint,3,hi=.04)
for j,c in enumerate([navy,vio,lilac,orange]):box('Stripe',-21.52+2.15*j,-48.39,1.76,2.64,.13,18.112,18.129,c,3,ang=-26)
label('P B   /   8 4',-6.24,-48.4,18.12,1.28,gray,space=1.18)
# Rear identity and port legends, read with the top edge up after turning the device over
label('PocketBit',0,-8, -.025,4.8,white,'BoldItalic',back=True)
label('R E T R O     /     S 3',0,-14.5,-.025,1.44,mist,space=1.22,back=True)
label('OPEN HARDWARE    +    NO. 084',0,-25.85,-.024,1.23,mist,space=1.18,back=True)
for x,s in [(-18,'AUDIO'),(0,'USB-C'),(16.8,'microSD')]:label(s,x,-47.5,-.02,1.45,white,space=1.16,back=True)
for x,s in [(-16,'-    VOL    +'),(16,'POWER')]:label(s,x,43.8,-.02,1.48,white,space=1.17,back=True)
for f in fonts.values():bpy.data.fonts.remove(f)
# Store interface in the assembly basis, separate from presentation views.
M={'name':'PocketBit Retro','slug':'open-esp32-retro-handheld-console','category':'hybrid','project':84,'batch':3,'phase':1,'license':'MIT','revision':'P1.0','units':'mm','axes':{'origin':'centre of rear tangent plane','X':'+right from front','Y':'+top','Z':'+toward viewer from front','centers':'XY except end ports which use XZ'},'envelope':{'height':108,'width':74,'depth':20,'corner_R':8,'extents_xyz':[[-37,37],[-54,54],[0,20]],'face_z':18.1,'wall_side':2,'front_skin':1.8,'rear_skin':1.8,'split_z':9.6,'finish':['warm grey','transparent indigo']},'display':{'type':'2.8 inch IPS','pixels':[320,240],'window_wh':[58,44],'window_center':[0,21.5],'radius':1.4,'opening_land_z':[18.22,19.65],'face_clearance_wh':[60,46],'bezel':{'center':[0,23],'wh':[66,53],'z':[18.22,20],'adhesive':.12},'lcd_body_max_wh':[61.6,46.7],'lcd_body_z':[12.65,16.30],'lens_lower_wh':[59.7,45.7],'lens_upper_wh':[57.38,43.38],'note':'Active-area diagonal and FPC exit must be checked against selected module. Render is a display concept.'},'pcb':{'family':'ESP32-S3','height':98,'width':66,'thickness':1.2,'center':[0,0],'corner_R':3,'z':[9.6,10.8],'mounts':{'count':6,'centers':mounts,'screw':'M2 x 12 low pan thread forming, from rear','board_hole_d':2.3,'back_post_od':5.3,'back_through_d':2.4,'counterbore_d':4.5,'counterbore_depth':2.1,'front_post_od':4.6,'front_pilot_d':1.65,'front_pilot_z':[10.8,15.15],'nominal_bite':3.3}},'battery':{'nominal_mAh':2000,'type':'1S protected pouch','independent_bay':True,'center':[0,-13.5],'clear_wh':[53,37],'floor_z':1.8,'wall_top_z':7.75,'pack_max_xyz':[51.8,35.8,6],'tape':.3,'insulation':.3,'lead_exit_x':[8,16],'keepout_under_pcb':'No protrusions, components or sharp joints over cell. Recheck swelling per cell data.'},'front_controls':{'radial_clearance':.30,'retainer_z':[15.3,16.3],'switch_height_above_pcb':4.5,'dpad':{'center':[cx,cy],'span':23.1,'arm_width':7.36,'switch_pitch_radius':7.8,'pivot_height_above_pcb':3},'ABXY':{'centers':keys,'radius_from_group_center':10.25,'angle_ccw_deg':12,'diameter':9.06,'hole_d':9.66},'pills':{'centers':pills,'rotation_deg':14,'key_wh':[8.36,3.06],'hole_wh':[8.96,3.66]}},'shoulders':{'centers':shoulders,'key_wh':[12.8,16.4],'hole_wh':[13.4,17],'retainer_z':[4.3,5.25],'switch_height_below_pcb':3.5,'pocket_depth':2.5,'grip_ribs_per_key':3},'ports':[{'id':n,'end':('-Y' if j<2 else '+Y'),'center_xz':[x,z],'opening_wh':[w,h],'corner_R':r} for j,(n,x,z,w,h,r) in enumerate(ports)]+[{'id':'3.5mm audio','end':'-Y','center_xz':[-18,6.27],'hole_d':5.1}],'wheel':{'axis_xy':[-16,47],'z':[5.32,8.38],'teeth':36,'nominal_od':14,'D_bore_d':2.62,'flat_relative_x':.91},'power':{'cap_wh':[8.4,3.25],'axis':'-Y','stop_y':52},'speaker':{'slots_xy_length':slots,'width':1.35,'tilt_from_y_deg':28,'seat_center':[21.6,-43.1],'seal_wh':[19.6,14],'seal_z':[12.3,16.3]},'status':'digital fit, unbuilt. Stock components are reference envelopes, no verified PCB, firmware or safety certification.'}
json.dump(M,open(out/'MECHANICAL_INTERFACE.json','w'),ensure_ascii=False,indent=2)
