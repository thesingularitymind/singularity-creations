s = open('index.html').read()

# Find main function start and end
idx = s.find('// main')
end_idx = s.find('gl_FragColor=vec4(c,1.);}', idx)
if end_idx >= 0:
    end_idx += len('gl_FragColor=vec4(c,1.);}')
    
    new_main = '''// main
void main(){
vec2 uv=gl_FragCoord.xy/R;
vec2 p=(uv-.5)*R;
float T=time*.03;

// --- VORONOI ---
vec2 gv=floor(p/60.);
vec2 gf=fract(p/60.)-.5;
float d1=9.,d2=9.;
int cell=-1;
for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){
 vec2 g=vec2(float(x),float(y));
 vec2 pt=vor(gv+g,T)+g;
 float d=length(pt-gf);
 if(d<d1){d2=d1;d1=d;cell=int(dot(gv+g,vec2(73.7,53.3)));}
 else if(d<d2){d2=d;}}

float edge=.045+.01*sin(T+float(cell)*.1);
float v=pow(edge/d1,.8);
vec2 cr=p*(v+.01);
vec2 cp=abs(cr)/60.;
float cEdge=.04+.005*sin(T+float(abs(cell))*17.3);
float crack=step(cEdge,cp.x+cp.y);

// Plate color with FBM texture layers
float fbm=vn(p*.05)*.5+.5;
fbm*=vn(p*.15+T*.02)*.5+.5;
float plateBase=ramp(v*1.2+fbm*.3-.15);
plateBase*=.7+.3*vn(p*.4+T*.01);

// Junction detection (where 3+ cells meet)
float junc=step(.04,d2);
float juncHeat=junc*fbm;

// Crack coloring with heat pockets
float crackHeat=vn(p*.08+T*.02)*.5+.5;
float cBright=crack*(.4+crackHeat*.5+junc*.4);
vec3 crackColor=vec3(1.,.85,.5)*ramp(cBright*1.5);

// Focal heat zone
vec2 focalPt=R*.35*vec2(.6,.55);
float fd=length(p-focalPt);
float focalGlow=exp(-fd*fd*.000003)*(0.6+0.3*sin(T*.5));
vec3 focalColor=vec3(1.,.9,.6)*ramp(focalGlow*.5);
c=focalColor;

// Add plate with texture
c+=plateBase*vec3(.15,.08,.04)*(0.8+.2*fbm);

// Add cracks
if(crack>.05)c+=crackColor*vec3(.6,.4,.2);

// Add bright junctions
c+=juncHeat*ramp(v*2.+crackHeat*.5)*vec3(1.,.95,.7)*.8;

// Embers: irregular heat spots
for(int i=0;i<5;i++){
 float ph=i*137.508+T*.12;
 vec2 ep=.5+.5*sin(vec2(ph,ph*1.7));
 ep*=R;
 float n=vn(ep*.02+T*.5+float(i)*97.)*.5+.5;
 float d=length(gl_FragCoord.xy-ep);
 float e=exp(-d*d*.00006)*n;
 c+=ramp(e*.4)*vec3(.9,.7,.3);}

// Overlay striations
float striation=sin(uv.y*200.+vn(p*.1)*5.)*.5+.5;
c*=0.95+.05*striation;

// Final tone mapping
c=c/(c+.7);
c=pow(c,vec3(.92,.92,.95));

gl_FragColor=vec4(c,1.);}'''
    
    new_s = s[:idx] + new_main + s[end_idx:]
    open('index.html','w').write(new_s)
    print('replaced')
else:
    print('not found')
