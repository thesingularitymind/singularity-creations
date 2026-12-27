with open('index.html', 'r') as f:
    content = f.read()

# 1. Add micro_noise function after fbm
micro_noise = "float mn(vec2 p){return vn(p*.8)*.3+vn(p*2.5)*.15+vn(p*6.)*.08;}"
fs_idx = content.find("return s;}", content.find("float fbm"))
if fs_idx > 0:
    insert_pos = fs_idx + len("return s;}")
    content = content[:insert_pos] + '\n' + micro_noise + content[insert_pos:]

# 2. Replace plate coloring - add grain, pits, heat variation to plates
old_plate = " vec3 c=ramp(cell*.85-stir*.3);"
new_plate = """ float htp=pow(edge/(cell+.01),2.5);
 float grn=mn(p*8.+T*.01);
 float pit=smoothstep(.35,.38,vn(p*15.));
 vec3 plat=mix(ramp(.018+pit*.04),ramp(cell*.85-stir*.3),.7);
 vec3 c=plat+grn*.035-pit*.02+vec3(htp*.08,htp*.025,0.);"""
content = content.replace(old_plate, new_plate)

# 3. Replace crack rendering with buried glow and varied width
old_crack = """ vec3 crackColor=mix(ramp(.08+edge*3.),vec3(1.,.7,.12),pow(edge,5.)*crackGlow);
 c+=crackColor*vec3(.5,.3,.1);"""
new_crack = """ float cburied=smoothstep(.06,.02,edge)*(1.-pow(edge,3.));
 vec3 crackCore=mix(vec3(1.,.55,.05),vec3(1.,.92,.55),pow(edge,3.)*crackGlow);
 vec3 crackGlow2=vec3(1.,.45,.04)*cburied*.55;
 c=mix(c,crackCore*pow(edge,4.)*crackGlow*.6,pow(edge,2.5)*crackGlow*.45);
 c+=crackGlow2;"""
content = content.replace(old_crack, new_crack)

# 4. Replace ember blobs with structured embers  
old_ember = """ vec3 ec=vec2(em.x-em.xi,em.y-em.yi);
 float elen=length(ec);
 c+=vec3(1.,.65,.08)*exp(-elen*14.)*(1.-burst.t*.2);"""
new_ember = """ vec2 euc=(gl_FragCoord.xy-.5*R)/R.y;
 vec2 ed=euc-vec2(em.x,em.y);
 float el=length(ed);
 float an=atan(ed.y,ed.x);
 float flare=1.+sin(an*3.+em.ph)*.35+sin(an*5.+em.ph*1.3)*.15;
 c+=vec3(1.,.7,.12)*exp(-el*12.)*flare*(1.-burst.t*.18);"""
content = content.replace(old_ember, new_ember)

with open('index.html', 'w') as f:
    f.write(content)

print("Patch applied successfully")
