/* ---------- live sculptures: the moving parts of the hall, drawn with WebGL2 over the film through the film's own camera.
   createSculptures(canvas, 'models/') resolves to { resize(cssW,cssH,dpr), draw({cam,view,time,spin,alpha}), software, stats }.
   Light comes from panoramas and spots exported out of the Blender scene; colour leaves through a table of the film's own grade. ---------- */
function createSculptures(canvas, base) {
  const FOCAL = 1600 * 24 / 36, NEAR = .1, FAR = 80, TAU = Math.PI * 2, SHADOW = 512, ENV_W = 512, ENV_H = 256, ENV_LEVELS = 6;
  const CENTRES = [[-5, 11, 1.85], [5, 11, 1.95], [-5.1, 21, 1.7], [5, 21, 2.1], [-5, 31, 2.05], [5, 31, 1.6]]; // where the panoramas were taken
  const TUBE = { r: .29, ior: 1.35, x: -5.1, y0: 18.96, step: 1.02 };                                             // the glass around the plates

  /* ---------- shaders ---------- */
  const HEAD = '#version 300 es\nprecision highp float;precision highp int;precision highp sampler2DArray;precision highp sampler2DArrayShadow;\n';
  const ENV = `
  const float PI=3.14159265;
  vec2 dirUv(vec3 d){return vec2(atan(d.y,d.x)/(2.*PI)+.5,acos(clamp(d.z,-1.,1.))/PI);}
  vec3 uvDir(vec2 u){float p=(u.x-.5)*2.*PI,t=u.y*PI;return vec3(sin(t)*cos(p),sin(t)*sin(p),cos(t));}`;

  const MODEL_VS = HEAD + `
  layout(location=0) in vec3 aPos; layout(location=1) in vec3 aNor;
  uniform mat4 uVP; uniform mat4x3 uModel; uniform vec3 uCam,uTwist,uTube; uniform float uUnit,uStretch,uGrow; uniform bool uGlass;
  centroid out vec3 vPos,vNor,vLocal;
  /* where a point inside the solid glass cylinder is seen: the spot on the surface its light leaves through */
  vec3 throughGlass(vec3 p){
    vec2 c=uCam.xy-uTube.xy, q=p.xy-uTube.xy; float D=length(c),R=uTube.z,n=${TUBE.ior.toFixed(3)}; vec2 f=c/D,s=vec2(-f.y,f.x); q=vec2(dot(q,s),dot(q,f));
    float el=atan(uCam.z-p.z,D),se=sin(el),ne=sqrt(n*n-se*se)/cos(el),lo=-1.45,hi=1.45; vec2 S;
    for(int i=0;i<16;i++){ float a=(lo+hi)*.5; vec2 m=vec2(sin(a),cos(a)); S=R*m; vec2 t=refract(normalize(S-vec2(0.,D)),m,1./ne);
      if(S.x+t.x/t.y*(q.y-S.y)<q.x)lo=a;else hi=a; }
    return vec3(uTube.xy+s*S.x+f*S.y,p.z+length(S-q)*tan(asin(se/n)));
  }
  void main(){
    vec3 p=aPos*uUnit; vLocal=p; p.z+=sign(p.z)*uStretch; vec3 n=aNor;
    if(uTwist.x!=0.){ float a=-uTwist.x*clamp((p.z-uTwist.y)/(uTwist.z-uTwist.y),0.,1.),c=cos(a),s=sin(a); mat2 r=mat2(c,s,-s,c); p.xy=r*p.xy; n.xy=r*n.xy; }
    vPos=uModel*vec4(p,1.); vNor=mat3(uModel)*n;
    if(uGrow>0.)vPos+=vNor*uGrow*(uVP*vec4(vPos,1.)).w; // glare: a lamp fills even the pixels it only grazes
    gl_Position=uVP*vec4(vPos,1.);
    if(uGlass){ vec4 q=uVP*vec4(throughGlass(vPos),1.); q.z=gl_Position.z/gl_Position.w*q.w; gl_Position=q; }
  }`;

  const MODEL_FS = HEAD + ENV + `
  centroid in vec3 vPos,vNor,vLocal; out vec4 outColor;
  uniform sampler2DArray uEnv; uniform sampler2DArrayShadow uShadow; uniform sampler2D uLut;
  uniform vec3 uCam,uCentre,uSh[9],uColor,uEmit; uniform float uRough,uMetal,uCoat,uCoatRough,uIor,uAlpha; uniform int uPiece,uBallN; 
  uniform vec3 uLPos[2],uLDir[2],uLColor[2]; uniform vec2 uLCone[2]; uniform mat4 uLMat[2]; uniform mat4x3 uModel; uniform mat3 uRing; uniform float uOpen; uniform vec4 uBall[60],uTint[60];
  const vec3 ROOM0=vec3(-7.5,-1.,0.),ROOM1=vec3(7.5,42.2,5.2);
  float sq(float x){return x*x;}
  float spread; // how far the mirror ray swings from one pixel to the next: finer detail than this would only flicker
  vec3 lut(vec3 c){
    vec3 v=clamp((log2(max(c,1e-6))+10.)/16.,0.,1.)*32.; float b=min(floor(v.b),31.); vec2 p=vec2(v.r+.5,(v.g+.5)/33.);
    return mix(texture(uLut,vec2((b*33.+p.x)/1089.,p.y)).rgb,texture(uLut,vec2((b*33.+33.+p.x)/1089.,p.y)).rgb,v.b-b);
  }
  /* the panorama was taken from one point; walls are re-aimed from where the ray really starts */
  vec3 envAt(vec3 p,vec3 r,float rough){
    vec3 t=mix((ROOM0-p)/r,(ROOM1-p)/r,step(0.,r)); float d=max(min(t.x,min(t.y,t.z)),.01); vec3 q=p+r*d-uCentre;
    vec2 u=dirUv(normalize(q)); float lod=clamp(log2(max(max(rough*rough,.0195),spread*.3)/.0174),0.,5.),z=float(uPiece); vec3 c=textureLod(uEnv,vec3(u,z),max(lod,1.)).rgb; if(lod>=1.)return c;
    /* a mirror magnifies the panorama, so its own pixels need a smoother filter than the built-in one */
    const vec2 S=vec2(512.,256.); vec2 g=u*S-.5,f=fract(g); g-=f; vec2 f2=f*f,f3=f2*f,w0=(1.-3.*f+3.*f2-f3)/6.,w1=(4.-6.*f2+3.*f3)/6.,w3=f3/6.,s1=w0+w1,a=(g-.5+w1/s1)/S,b=(g+1.5+w3/(1.-s1))/S;
    vec3 m=mix(mix(textureLod(uEnv,vec3(b,z),0.).rgb,textureLod(uEnv,vec3(a.x,b.y,z),0.).rgb,s1.x),mix(textureLod(uEnv,vec3(b.x,a.y,z),0.).rgb,textureLod(uEnv,vec3(a,z),0.).rgb,s1.x),s1.y);
    return mix(m,c,lod);
  }
  vec3 ambient(vec3 n){
    return max(uSh[0]*.282095+.488603*(uSh[1]*n.y+uSh[2]*n.z+uSh[3]*n.x)+1.092548*(uSh[4]*n.x*n.y+uSh[5]*n.y*n.z+uSh[7]*n.x*n.z)+uSh[6]*.315392*(3.*n.z*n.z-1.)+uSh[8]*.546274*(n.x*n.x-n.y*n.y),0.);
  }
  /* a part knows its neighbours as balls (uBall: centre and radius in the part's own space; uTint: colour, and 0 matt, 1 metal, 2 glowing).
     They block the light of the hall and give back their own, and they show up in each other's reflections. */
  ivec2 near(){ if(uBallN<=20)return ivec2(0,uBallN); int k=int((vLocal.z-.72)/3.3*29.+.5)*2; return ivec2(max(k-6,0),min(k+8,uBallN)); }
  vec3 neighbours(vec3 amb,vec3 n){
    ivec2 g=near(); float open=1.; vec3 add=vec3(0.),all=uSh[0]*.282095;
    for(int i=g.x;i<g.y;i++){
      if(uPiece==0&&distance(uTint[i].rgb,uColor)<.1)continue; // a relay blob is not its own neighbour
      vec3 d=uBall[i].xyz-vLocal; float R=uBall[i].w,l=length(d); if(l<R*1.02)continue;
      float nl=dot(n,d)/l,h=l/R,h2=h*h,o=max(nl,0.)/h2; if(1.-h2*nl*nl>0.)o=pow(clamp((nl*h+1.)*.5/h2,0.,1.),1.5);
      add+=o*uTint[i].rgb*(uTint[i].a>1.5?vec3(1.):all); open*=1.-o;
    }
    return amb*open+add;
  }
  const vec3 AX=vec3(0.,.98006658,.19866933),BX=vec3(.82109,0.,.57076);
  vec3 reflected(vec3 p,vec3 r,float rough){
    vec3 c=envAt(p,r,rough),d=r*mat3(uModel); float a=max(rough*rough,.004),close=1e3; ivec2 g=uPiece==0&&uMetal<.5?ivec2(0):near(); // the relay's stand-in balls are too crude to be seen in its varnish
    for(int i=g.x;i<g.y;i++){
      vec3 o=vLocal-uBall[i].xyz; float R=uBall[i].w,b=dot(o,d),oo=dot(o,o); if(b>=0.||oo<R*R*1.04)continue;
      float m=sqrt(max(oo-b*b,0.)),w=max(-b*max(a*3.5,spread*.5),.004),k=smoothstep(R+w,R-w,m); if(k<=0.)continue;
      float t=-b-sqrt(max(R*R-m*m,0.)); vec3 q=normalize(o+d*t),n=mat3(uModel)*q,r2=reflect(r,n),e=uTint[i].rgb;
      if(uTint[i].a<1.5){ vec3 far=R<.2?ambient(n):envAt(uModel*vec4(q*R+uBall[i].xyz,1.),r2,uTint[i].a>.5?max(rough,.25):max(rough,.08)); float f=pow(1.-max(dot(d,-q),0.),5.); e=uTint[i].a>.5?far*e:far*(.1+.8*f)+e*ambient(n); }
      c=mix(c,e,k); if(k>.5)close=min(close,t);
    }
    if(uPiece!=1)return c;
    /* the molecule also mirrors its glowing ring, a thin tube along an ellipse; rough metal sees it blurred */
    vec3 q=(p-uCentre)*uRing; d=r*uRing; vec3 N=cross(AX,BX); float s=dot(AX,BX),dn=dot(d,N),t=-dot(q,N)/dn; if(t<.02||t>close)return c;
    vec3 h=(q+d*t)/1.95; vec2 w=vec2(dot(h,AX),dot(h,BX)); w=vec2(w.x-s*w.y,(w.y-s*w.x)/uOpen)/(1.-s*s); float l=length(w);
    vec3 out3=((AX-s*BX)*w.x+(BX-s*AX)*w.y/uOpen)/(l*(1.-s*s)); float off=abs(l-1.),dist=off*1.95/length(out3),slope=dot(d,normalize(out3));
    dist*=abs(dn)/sqrt(dn*dn+slope*slope); // the ray passes the tube closer than it passes the curve within the ring's plane
    float blur=sqrt(sq(t*a*.9)+sq(.4*t*spread)+sq(.006)),e=.017;
    return c+vec3(11.,3.0216,.5468)*smoothstep(.45,.15,off)*clamp(1./(1.+exp(-1.7*(e-dist)/blur))-1./(1.+exp(1.7*(e+dist)/blur)),0.,1.);
  }
  vec2 split(float rough,float nv){ vec4 r=rough*vec4(-1.,-.0275,-.572,.022)+vec4(1.,.0425,1.04,-.04); float a=min(r.x*r.x,exp2(-9.28*nv))*r.x+r.y; return vec2(-1.04,1.04)*a+r.zw; }
  float shade(int i,vec3 p,vec3 n){
    vec4 h=uLMat[i]*vec4(p+n*.012,1.); vec3 s=h.xyz/h.w*.5+.5; float sum=0.;
    for(int k=0;k<12;k++){ float f=(float(k)+.5)/12.,a=float(k)*2.39996; sum+=texture(uShadow,vec4(s.xy+vec2(cos(a),sin(a))*sqrt(f)*.0085,float(uPiece*2+i),s.z-.0006)); }
    return sum/12.;
  }
  /* GGX for a small round lamp: aim at the point of the lamp nearest the mirror ray, and widen the lobe by its size */
  float lamp(vec3 n,vec3 v,vec3 r,vec3 toL,float rough){
    const float RAD=.12; vec3 cr=dot(toL,r)*r-toL; vec3 q=toL+cr*min(1.,RAD/max(length(cr),1e-5)); float d=length(q); vec3 l=q/d,h=normalize(l+v);
    float a=max(rough*rough,.003),a2=min(1.,a+RAD/(2.*length(toL))),nl=max(dot(n,l),0.),nv=max(dot(n,v),1e-3),nh=dot(n,h),k=nh*nh*(a*a-1.)+1.;
    float D=a*a/(PI*k*k)*sq(a/a2),V=.5/(nl*sqrt(nv*nv*(1.-a*a)+a*a)+nv*sqrt(nl*nl*(1.-a*a)+a*a)+1e-5); return D*V*nl;
  }
  void main(){
    if(uEmit.r+uEmit.g+uEmit.b>0.){ outColor=vec4(lut(uEmit),1.)*uAlpha; return; }
    vec3 n=normalize(vNor),v=normalize(uCam-vPos); if(!gl_FrontFacing)n=-n; if(uPiece==1)for(int i=0;i<uBallN;i++){ vec3 q=vLocal-uBall[i].xyz; if(abs(length(q)-uBall[i].w)<.006)n=mat3(uModel)*normalize(q); } // stored normals are too coarse for a mirror
    vec3 dx=dFdx(n),dy=dFdy(n); float bend=length(vec2(length(dx),length(dy))); float nv=clamp(dot(n,v),clamp(bend*1.6,.03,.4),1.); vec3 r=reflect(-v,n); spread=min(2.*sqrt(length(cross(dx,dy)))+.4*bend,.5);
    vec3 amb=neighbours(ambient(n),normalize(n*mat3(uModel)));
    float f0d=sq((uIor-1.)/(uIor+1.));
    vec3 f0=mix(vec3(f0d),uColor,uMetal),diff=uColor*(1.-uMetal); vec2 ab=split(uRough,nv),ac=split(uCoatRough,nv);
    vec3 es=f0*ab.x+ab.y; es*=1.+f0*(1./(ab.x+ab.y)-1.); float ec=uCoat*(.04*ac.x+ac.y);
    vec3 c=diff*amb*(1.-es*(1.-uMetal)),E[2],L[2];
    for(int i=0;i<2;i++){
      L[i]=uLPos[i]-vPos; float d2=dot(L[i],L[i]); vec3 l=L[i]/sqrt(d2); float cone=dot(-l,uLDir[i])-uLCone[i].x; E[i]=vec3(0.); if(cone<=0.)continue;
      E[i]=uLColor[i]*smoothstep(0.,uLCone[i].y,cone)/d2*shade(i,vPos,n); c+=diff*E[i]*max(dot(n,l),0.)/PI*(1.-es*(1.-uMetal));
    }
    /* the film was denoised, which melts a faint sharp reflection into a bright matt surface; so soften the varnish where the paint outshines it */
    float soft=clamp(dot(c,vec3(.3,.5,.2))*150.-.4,0.,1.),cr=mix(uCoatRough,.42,soft),br=mix(uRough,.45,soft*(1.-uMetal));
    vec3 spec=reflected(vPos,r,br)*es,coat=uCoat>0.?reflected(vPos,r,cr)*ec:vec3(0.);
    for(int i=0;i<2;i++){
      if(E[i].r<=0.)continue; vec3 l=normalize(L[i]); float fr=pow(1.-max(dot(l,normalize(l+v)),0.),5.);
      spec+=E[i]*(f0+(1.-f0)*fr)*lamp(n,v,r,L[i],br); if(uCoat>0.)coat+=E[i]*uCoat*(.04+.96*fr)*lamp(n,v,r,L[i],cr);
    }
    outColor=vec4(lut((c+spec)*(1.-ec)+coat),1.)*uAlpha;
  }`;

  const DEPTH_FS = HEAD + 'void main(){}';
  const FULL_VS = HEAD + 'out vec2 vUv;void main(){vUv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(vUv*2.-1.,0.,1.);}';
  const DECODE_FS = HEAD + 'in vec2 vUv;out vec4 o;uniform sampler2D uTex;void main(){o=vec4(exp2(texture(uTex,vUv).rgb*16.-8.),1.);}';
  /* each level holds the panorama blurred by a GGX lobe twice as wide as the one before */
  const BLUR_ENV_FS = HEAD + ENV + `
  in vec2 vUv; out vec4 o; uniform sampler2DArray uSrc; uniform float uLayer,uA; uniform int uN;
  void main(){
    vec3 n=uvDir(vUv),x=normalize(cross(abs(n.z)<.9?vec3(0,0,1):vec3(1,0,0),n)),y=cross(n,x),s=vec3(0.); float w=0.;
    for(int i=0;i<uN;i++){
      float u=(float(i)+.5)/float(uN),p=float(i)*2.3999632,c=sqrt((1.-u)/(1.+(uA*uA-1.)*u)),q=sqrt(1.-c*c); vec3 h=(x*cos(p)+y*sin(p))*q+n*c,l=2.*c*h-n; float nl=dot(n,l); if(nl<=0.)continue;
      float k=c*c*(uA*uA-1.)+1.,pdf=uA*uA/(PI*k*k)*.25,lod=.5*log2(1./(float(uN)*pdf)/(2.*PI*PI/float(${ENV_W * ENV_H})))+.6;
      s+=textureLod(uSrc,vec3(dirUv(l),uLayer),max(lod,0.)).rgb*nl; w+=nl;
    }
    o=vec4(s/w,1.);
  }`;
  /* the film's bloom: what is brighter than .72, averaged down, then blurred at three widths */
  const BRIGHT_FS = HEAD + `in vec2 vUv;out vec4 o;uniform sampler2D uTex;uniform vec2 uStep;uniform bool uCut;
  void main(){ vec3 s=vec3(0.); for(int i=0;i<16;i++){ vec3 c=texture(uTex,vUv+(vec2(i&3,i>>2)-1.5)*uStep*.25).rgb; s+=uCut?clamp((c-.72)/.28,0.,1.):c; } o=vec4(s/16.,1.); }`;
  const GAUSS_FS = HEAD + `in vec2 vUv;out vec4 o;uniform sampler2D uTex;uniform vec2 uStep;uniform float uSigma;
  void main(){ vec3 s=vec3(0.);float w=0.; int n=int(min(ceil(uSigma*2.6),24.)); for(int i=-n;i<=n;i++){ float g=exp(-.5*float(i*i)/(uSigma*uSigma)); s+=texture(uTex,vUv+uStep*float(i)).rgb*g; w+=g; } o=vec4(s/w,1.); }`;
  const FINAL_FS = HEAD + `in vec2 vUv;out vec4 o;uniform sampler2D uTex,uB0,uB1,uB2;uniform float uAlpha;
  void main(){ vec4 c=texture(uTex,vUv); vec3 g=clamp((texture(uB0,vUv).rgb*.10+(texture(uB1,vUv).rgb+texture(uB2,vUv).rgb)*.16)*vec3(1.,.62,.36),0.,1.);
    float a=dot(g,vec3(.4,.4,.2)); o=vec4(c.rgb+g*(1.-c.rgb),c.a+a*(1.-c.a))*uAlpha; }`;

  /* ---------- the balls a part is made of, or stands in for, in its own space ---------- */
  const COPPER = [.694, .254, .091, 1];
  function ballsOf(kind) {
    if (kind === 'relay') return [
      ...[[-.12, 2.24], [.2, 2.7], [.42, 2.14], [.74, 2.6], [.94, 2], [1.28, 2.42], [1.06, 2.76], [1.22, 2.1], [.54, 2.78]].map(([y, z]) => [.16, y, z, .27, .745, .202, 0, 0]),
      ...[[-1.32, 1.28], [-.98, 1.72], [-.9, .94], [-.54, 1.36], [-.04, 1.12], [.1, 1.5], [-.4, .92], [-.56, 1.7], [-1.2, 1]].map(([y, z]) => [-.1, y, z, .27, .687, .539, .381, 0])];
    if (kind === 'atoms') return [-1, 0, 1].map(s => [0, 1.22 * s * Math.cos(.2), 1.22 * s * Math.sin(.2), s ? .47 : .62, ...(s ? COPPER : [.0015, .0015, .0015, 0])]);
    if (kind === 'fruit') return [[-.02, 0, -.11, .14, .147, .042, .012, 0]];
    if (kind !== 'helix') return [];
    const out = [];
    for (let k = 0; k < 30; k++) {
      const t = k / 29, h = t * Math.PI * 3.4, x = .62 * Math.cos(h), y = .62 * Math.sin(h), z = .72 + t * 3.3, hot = [5, 11, 17, 23].includes(k);
      out.push([x, y, z, hot ? .135 : .115, ...(hot ? [1.7, .331, .018, 2] : [.871, .468, .042, 1])], [-x, -y, z, .115, .028, .147, .672, 0]);
    }
    return out;
  }

  /* ---------- small maths: 4x3 models are column arrays, 4x4 matrices column-major ---------- */
  const mul = (a, b) => { const o = new Float32Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) for (let k = 0; k < 4; k++) o[c * 4 + r] += a[k * 4 + r] * b[c * 4 + k]; return o };
  const rot3 = (axis, a) => { const [x, y, z] = axis, c = Math.cos(a), s = Math.sin(a), t = 1 - c; return [t * x * x + c, t * x * y + s * z, t * x * z - s * y, t * x * y - s * z, t * y * y + c, t * y * z + s * x, t * x * z + s * y, t * y * z - s * x, t * z * z + c] };
  const mul3 = (a, b) => { const o = Array(9).fill(0); for (let c = 0; c < 3; c++) for (let r = 0; r < 3; r++) for (let k = 0; k < 3; k++) o[c * 3 + r] += a[k * 3 + r] * b[c * 3 + k]; return o };
  const turnZ = a => rot3([0, 0, 1], a), place = (m, p) => [...m, ...p], fract = x => x - Math.floor(x);
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const norm = a => { const l = Math.hypot(...a); return a.map(v => v / l) };
  function lampMatrix(l) { // the spot as a camera, for its shadow
    const w = l.dir, r = norm(cross(w, [0, 1, 0])), u = cross(r, w), t = 1 / Math.tan(Math.acos(l.coneCos)), n = 1, f = 7, p = l.pos;
    const view = [r[0], u[0], -w[0], 0, r[1], u[1], -w[1], 0, r[2], u[2], -w[2], 0, -dot(r, p), -dot(u, p), dot(w, p), 1];
    return mul([t, 0, 0, 0, 0, t, 0, 0, 0, 0, -(f + n) / (f - n), -1, 0, 0, -2 * f * n / (f - n), 0], view);
  }
  /* film point (X,Y) = 800+F*x/z, 450-F*y/z must land on CSS pixel (tx+k*X, ty+k*Y) */
  function filmMatrix([cx, cy, cz, yaw, pitch], { tx, ty, k }, W, H, h) {
    const s = Math.sin(yaw), c = Math.cos(yaw), sp = Math.sin(pitch), cp = Math.cos(pitch), r = [c, s, 0], u = [s * sp, -c * sp, cp], w = [-s * cp, c * cp, sp];
    const ax = 2 * k * FOCAL / W, bx = 2 * (tx + 800 * k) / W - 1, ay = 2 * k * FOCAL / H, by = 1 - 2 * (ty + 450 * k) / H, q = (FAR + NEAR) / (FAR - NEAR), e = -2 * FAR * NEAR / (FAR - NEAR);
    const m = new Float32Array(16), p = [cx, cy, cz], row = (i, v, t) => { m[i] = v[0]; m[4 + i] = v[1]; m[8 + i] = v[2]; m[12 + i] = t - dot(v, p) };
    if (h) { // X*z, Y*z and z as rows, bent by h, then to clip space
      const X = r.map((v, i) => FOCAL * v + 800 * w[i]), Y = u.map((v, i) => 450 * w[i] - FOCAL * v), bend = j => w.map((v, i) => h[0][j] * X[i] + h[1][j] * Y[i] + h[2][j] * v), x = bend(0), y = bend(1), z = bend(2);
      row(0, x.map((v, i) => 2 * (tx * z[i] + k * v) / W - z[i]), 0); row(1, y.map((v, i) => z[i] - 2 * (ty * z[i] + k * v) / H), 0); row(2, z.map(v => q * v), e); row(3, z, 0); return m; // depth from the bent w, so nothing slides past the far plane
    }
    row(0, r.map((v, i) => ax * v + bx * w[i]), 0); row(1, u.map((v, i) => ay * v + by * w[i]), 0); row(2, w.map(v => q * v), e); row(3, w, 0);
    return m;
  }

  /* ---------- motion: everything is in its Blender pose at time 0, spin 0 ---------- */
  const PULSE = 6.5;                                                  // seconds for one pulse through the tubes and back along the pipe
  const bump = x => x > 0 && x < .3 ? Math.sin(Math.PI * x / .3) ** 2 : 0;
  const beadAt = time => (fract(time / PULSE) - .66) / .26;             // 0..1 while the bead is on the pipe
  let hand = { sway: 0, tube: -9, force: 0 };                          // what the visitor is doing: extra swing of the pill, tube under the pointer
  function posePart(part, time, spin) { // returns {m: rotation, p: position, stretch, twist, gain}
    const [kind, a, b] = part.key, p = part.pivot;
    if (kind === 'relay' || kind === 'atoms' || kind === 'helix') return { m: turnZ(spin[part.piece]), p };
    if (kind === 'ring') { // it opens from an ellipse to a circle while the balls pass its narrow side, or they would cut through it
      const lean = .025 * Math.min(1, time / 4), turn = mul3(turnZ(-.3 * spin[1]), mul3(rot3([1, 0, 0], lean * Math.sin(time * .5)), rot3([0, 1, 0], lean * Math.sin(time * .37))));
      const open = .62 + .38 * Math.sin(.65 * spin[1]) ** 2, a = [0, Math.cos(.2), Math.sin(.2)], b = norm([.82, 0, .57]), g = dot(a, b), k = (open / .62 - 1) / (1 - g * g);
      const wide = [0, 1, 2].flatMap(c => [0, 1, 2].map(r => (r === c ? 1 : 0) + k * b[r] * (b[c] - g * a[c]))); // stretches along the narrow axis only
      return { m: mul3(turn, wide), p, turn, open };
    }
    if (kind === 'disc') { const w = bump(fract(time / PULSE - a * .11 - b * .018)), near = hand.force * Math.exp(-((a - hand.tube) ** 2) / .45); return { m: turnZ(0), p: [p[0], p[1], p[2] + Math.max(.085 * w, near * (.07 + .025 * b))], gain: 1 + Math.max(.55 * w, .8 * near) } }
    const sway = .28 * Math.sin(spin[4]) + hand.sway;
    if (kind === 'pill') return { m: turnZ(sway), p, twist: [sway, .57, 2.8] };        // the cables stay fixed to the ceiling
    if (kind === 'bar') {
      const o = part.home, c = Math.cos(sway), s = Math.sin(sway), dx = p[0] - o[0], dy = p[1] - o[1], h = part.high, on = 1 - Math.exp(-time * .7);
      return { m: turnZ(sway), p: [o[0] + c * dx - s * dy, o[1] + s * dx + c * dy, p[2]], stretch: on * (.045 + h * .22) * Math.sin(time * (1.7 + .23 * ((a * 5) % 6)) + a * 1.9) * .8 };
    }
    /* fruit: the first leads and the others trail behind it, all abreast again after every full turn */
    return { m: turnZ(spin[5] - .5 * a * Math.sin(spin[5] / 2) ** 2), p };
  }

  /* ---------- files ---------- */
  const get = (f, as) => fetch(base + f).then(r => { if (!r.ok) throw Error(f + ': HTTP ' + r.status); return r[as]() });
  const picture = f => get(f, 'blob').then(b => createImageBitmap(b, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }));
  const began = performance.now();

  const gl = canvas.getContext('webgl2', { alpha: true, premultipliedAlpha: true, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance' });
  if (!gl) return Promise.reject(Error('no WebGL2'));
  const info = gl.getExtension('WEBGL_debug_renderer_info'), name = String(gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER));
  const software = /swiftshader|llvmpipe|softpipe|software|basic render/i.test(name);
  const stats = { renderer: name, triangles: 0, drawCalls: 0, loadMs: 0 };

  /* the film is being decoded while this loads, so the main thread is handed back every few milliseconds */
  let mark = 0; const channel = new MessageChannel(), waiting = []; channel.port1.onmessage = () => { mark = performance.now(); waiting.shift()() };
  const rest = () => new Promise(r => { waiting.push(r); channel.port2.postMessage(0) }), breathe = () => performance.now() - mark > 5 ? rest() : null;

  const load = () => Promise.all([get('models.json', 'json'), get('models.bin', 'arrayBuffer'), picture('lut.png'), ...[0, 1, 2, 3, 4, 5].map(i => picture(`env-${i}.png`))]).then(async ([J, bin, lutImage, ...envImages]) => {
    await rest();
    let W = 1, H = 1, PW = 1, PH = 1, G = null;

    /* ---------- parts, pieces, culling spheres ---------- */
    const verts = new Int16Array(bin, 0, J.vertexBytes / 2), index = new Uint32Array(bin, J.vertexBytes, J.indexCount), first = {};
    for (const p of J.parts) first[p.id] = first[p.id] || p;
    /* glowing prims are not lit, so their normals are free to say which way the glare grows: outward, the same for every copy of a corner */
    for (const q of J.parts.flatMap(p => p.prims)) if (J.materials[q.mat].emit[0] > 0) {
      await breathe();
      const at = new Map(), sum = {}, bytes = new Int8Array(bin, 0, J.vertexBytes);
      for (let i = q.first; i < q.first + q.count; i++) at.set(index[i], verts.slice(index[i] * 6, index[i] * 6 + 3).join());
      for (const [v, k] of at) for (let c = 0; c < 3; c++) (sum[k] = sum[k] || [0, 0, 0])[c] += bytes[v * 12 + 8 + c];
      for (const [v, k] of at) { const l = Math.max(...sum[k].map(Math.abs), 1); for (let c = 0; c < 3; c++) bytes[v * 12 + 8 + c] = 127 * sum[k][c] / l }
    }
    const parts = []; for (const p of J.parts) {
      await breathe();
      const [kind, ...n] = p.id.split('-'), balls = ballsOf(kind); let reach = 0, high = 0;
      for (const q of p.prims) for (let i = q.first; i < q.first + q.count; i++) { const v = index[i] * 6; reach = Math.max(reach, Math.hypot(verts[v], verts[v + 1], verts[v + 2])); high = Math.max(high, verts[v + 2]) }
      parts.push({ ...p, key: [kind, ...n.map(Number)], home: first.pill && first.pill.pivot, reach: reach / 4096, high: high / 4096, ballN: balls.length, ballAt: new Float32Array(balls.flatMap(b => b.slice(0, 4))), ballTint: new Float32Array(balls.flatMap(b => b.slice(4))) });
    }
    const pieces = [0, 1, 2, 3, 4, 5].map(i => ({ parts: parts.filter(p => p.piece === i), lights: J.lights[i].map(l => ({ ...l, mat: lampMatrix(l) })), sh: J.sh[i].flat() }));
    const pipe = J.pipe || [], run = [0]; for (let i = 1; i < pipe.length; i++) run.push(run[i - 1] + Math.hypot(...pipe[i].map((v, k) => v - pipe[i - 1][k])));
    const onPipe = u => { const s = u * run[run.length - 1]; let i = 1; while (i < run.length - 1 && run[i] < s) i++; const f = (s - run[i - 1]) / (run[i] - run[i - 1]); return pipe[i].map((v, k) => pipe[i - 1][k] + (v - pipe[i - 1][k]) * f) };

    /* ---------- everything that lives on the graphics card; built again if the browser takes the context away ---------- */
    const parallel = gl.getExtension('KHR_parallel_shader_compile');
    function program(vs, fs) { // starts the compiler; ready() waits for it and looks the uniforms up
      const p = gl.createProgram(), shaders = [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]].map(([t, s]) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); gl.attachShader(p, o); return o });
      gl.linkProgram(p); return { p, shaders, u: {} };
    }
    async function ready({ p, shaders, u }) {
      while (parallel && !gl.isContextLost() && !gl.getProgramParameter(p, parallel.COMPLETION_STATUS_KHR)) await new Promise(r => setTimeout(r, 8));
      if (gl.isContextLost()) throw Error('context lost');
      if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(p) || shaders.map(o => gl.getShaderInfoLog(o)).join(' '));
      for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { const a = gl.getActiveUniform(p, i); u[a.name.replace('[0]', '')] = gl.getUniformLocation(p, a.name) }
      await breathe();
    }
    function texture(target, min, mag, wrapS, unit) {
      const t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(target, t);
      for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, min], [gl.TEXTURE_MAG_FILTER, mag], [gl.TEXTURE_WRAP_S, wrapS], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(target, k, v);
      return t;
    }
    const full = () => gl.drawArrays(gl.TRIANGLES, 0, 3);
    async function build() {
      if (!gl.getExtension('EXT_color_buffer_float') && !gl.getExtension('EXT_color_buffer_half_float')) throw Error('no float render targets');
      const N = { size: null }, decode = program(FULL_VS, DECODE_FS), blur = program(FULL_VS, BLUR_ENV_FS);
      N.model = program(MODEL_VS, MODEL_FS); N.depth = program(MODEL_VS, DEPTH_FS); N.bright = program(FULL_VS, BRIGHT_FS); N.gauss = program(FULL_VS, GAUSS_FS); N.final = program(FULL_VS, FINAL_FS);
      for (const x of [decode, blur, N.model, N.depth, N.bright, N.gauss, N.final]) await ready(x);
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
      N.none = gl.createVertexArray(); N.frame = gl.createFramebuffer();

      /* geometry: the sculptures, a ball for the bead, and the things that can stand in front */
      N.mesh = gl.createVertexArray(); gl.bindVertexArray(N.mesh);
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, verts, gl.STATIC_DRAW);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, index, gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.SHORT, false, 12, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.BYTE, true, 12, 8);
      const v = [], quad = (a, b, c, d) => v.push(...a, ...b, ...c, ...a, ...c, ...d);
      for (const [x0, x1, y0, y1, z0, z1] of J.occluders) {
        const p = i => [i & 1 ? x1 : x0, i & 2 ? y1 : y0, i & 4 ? z1 : z0];
        for (const [a, b, c, d] of [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]]) quad(p(a), p(b), p(c), p(d));
      }
      const drum = (x, y, r, z0, z1, n) => { for (let i = 0; i < n; i++) { const q = (j, z) => [x + r * Math.cos(j * TAU / n), y + r * Math.sin(j * TAU / n), z]; quad(q(i, z0), q(i + 1, z0), q(i + 1, z1), q(i, z1)); for (const z of [z0, z1]) v.push(...q(i, z), ...q(i + 1, z), x, y, z) } };
      for (const c of J.cylinders || []) if (c.r > .03) drum(c.x, c.y, c.r, c.z0, c.z1, c.r > .1 ? 32 : 14); // tube ends and the molecule's post; the thin rods are seen through glass, below
      const hoop = i => { const w = norm(pipe[Math.min(i + 1, pipe.length - 1)].map((c, k) => c - pipe[Math.max(i - 1, 0)][k])), t = cross(w, [1, 0, 0]); return j => pipe[i].map((c, k) => c + .045 * (Math.cos(j * TAU / 12) * (k ? 0 : 1) + Math.sin(j * TAU / 12) * t[k])) };
      for (let i = 1; i < pipe.length; i++) { const a = hoop(i - 1), b = hoop(i); for (let j = 0; j < 12; j++) quad(a(j), a(j + 1), b(j + 1), b(j)) }
      N.boxes = v.length / 3; // then one tube's copper core, and its glass
      drum(0, 0, .022, .7, 2.42, 10); N.rod = v.length / 3 - N.boxes; drum(0, 0, TUBE.r, .74, 2.41, 40); N.glass = v.length / 3 - N.boxes - N.rod;
      for (let i = 0; i < 10; i++) for (let j = 0; j < 16; j++) { const q = (a, b) => [Math.sin(a * Math.PI / 10) * Math.cos(b * TAU / 16), Math.sin(a * Math.PI / 10) * Math.sin(b * TAU / 16), Math.cos(a * Math.PI / 10)]; quad(q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1)) }
      N.ball = v.length / 3 - N.boxes - N.rod - N.glass;
      N.solid = gl.createVertexArray(); gl.bindVertexArray(N.solid); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(v), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
      gl.bindVertexArray(N.none); gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST);

      /* panoramas: decode to linear light, then blur one level per roughness step */
      const pano = () => { const t = texture(gl.TEXTURE_2D_ARRAY, gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR, gl.REPEAT, 1); gl.texStorage3D(gl.TEXTURE_2D_ARRAY, ENV_LEVELS, gl.RGBA16F, ENV_W, ENV_H, 6); return t };
      const target = (t, level, layer) => { gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, t, level, layer); gl.viewport(0, 0, ENV_W >> level, ENV_H >> level) };
      const src = pano(); N.env = pano(); gl.bindFramebuffer(gl.FRAMEBUFFER, N.frame); gl.useProgram(decode.p);
      const pic = texture(gl.TEXTURE_2D, gl.NEAREST, gl.NEAREST, gl.REPEAT, 0);
      for (const [i, im] of envImages.entries()) { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, im); for (const t of [src, N.env]) { target(t, 0, i); full() } await breathe() }
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D_ARRAY, src); gl.generateMipmap(gl.TEXTURE_2D_ARRAY);
      gl.useProgram(blur.p); gl.uniform1i(blur.u.uSrc, 1); gl.uniform1i(blur.u.uN, software ? 40 : 128);
      for (let l = 1; l < ENV_LEVELS; l++) for (let i = 0; i < 6; i++) { gl.uniform1f(blur.u.uLayer, i); gl.uniform1f(blur.u.uA, .0174 * 2 ** l); target(N.env, l, i); full(); if (i === 5) { gl.flush(); await rest() } }
      gl.deleteTexture(pic); gl.deleteTexture(src);
      N.lut = texture(gl.TEXTURE_2D, gl.LINEAR, gl.LINEAR, gl.CLAMP_TO_EDGE, 0); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, lutImage);

      N.shadow = texture(gl.TEXTURE_2D_ARRAY, gl.LINEAR, gl.LINEAR, gl.CLAMP_TO_EDGE, 2); gl.texStorage3D(gl.TEXTURE_2D_ARRAY, 1, gl.DEPTH_COMPONENT24, SHADOW, SHADOW, 12);
      gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE);
      N.shadowFrame = gl.createFramebuffer();
      if (gl.getError() && !gl.isContextLost()) throw Error('the graphics card refused the setup');
      G = N; if (W > 1) buffers();
    }
    /* picture buffers: a multisampled one to draw in, a plain copy of it, and three small pairs for the bloom */
    function buffers() {
      const old = G.size; if (old) { old.textures.forEach(t => gl.deleteTexture(t)); old.rb.forEach(r => gl.deleteRenderbuffer(r)); old.fb.forEach(f => gl.deleteFramebuffer(f)) }
      const S = G.size = { textures: [], rb: [], fb: [] }, samples = Math.min(4, gl.getParameter(gl.MAX_SAMPLES));
      const frame = () => { const f = gl.createFramebuffer(); S.fb.push(f); gl.bindFramebuffer(gl.FRAMEBUFFER, f); return f };
      const plain = (w, h) => { const t = texture(gl.TEXTURE_2D, gl.LINEAR, gl.LINEAR, gl.CLAMP_TO_EDGE, 4); S.textures.push(t); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, w, h); const f = frame(); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return { t, f, w, h } };
      S.multi = frame();
      for (const [format, at] of [[gl.RGBA8, gl.COLOR_ATTACHMENT0], [gl.DEPTH_COMPONENT24, gl.DEPTH_ATTACHMENT]]) { const r = gl.createRenderbuffer(); S.rb.push(r); gl.bindRenderbuffer(gl.RENDERBUFFER, r); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, samples, format, PW, PH); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, at, gl.RENDERBUFFER, r) }
      S.sharp = plain(PW, PH);
      S.glow = [4, 16, 32].map(d => ({ d, a: plain(Math.ceil(W / d), Math.ceil(H / d)), b: plain(Math.ceil(W / d), Math.ceil(H / d)) }));
    }

    /* ---------- drawing ---------- */
    let beat = 0;
    const count = n => { stats.drawCalls++; stats.triangles += n / 3 };
    function setPose(u, q) {
      gl.uniformMatrix4x3fv(u.uModel, false, place(q.m, q.p)); gl.uniform1f(u.uStretch, q.stretch || 0); gl.uniform3fv(u.uTwist, q.twist || [0, 0, 1]);
    }
    function shadows(piece, i, poses) {
      const { u } = G.depth;
      piece.lights.forEach((l, k) => {
        gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, G.shadow, 0, i * 2 + k); gl.clear(gl.DEPTH_BUFFER_BIT); gl.uniformMatrix4fv(u.uVP, false, l.mat);
        piece.parts.forEach((part, j) => { setPose(u, poses[j]); for (const q of part.prims) { gl.drawElements(gl.TRIANGLES, q.count, gl.UNSIGNED_INT, q.first * 4); count(q.count) } });
      });
    }
    const inView = (vp, p, r) => { // a sphere against the four sides of the picture
      for (let s = 0; s < 4; s++) { const a = s >> 1, g = s & 1 ? -1 : 1, q = [0, 4, 8, 12].map(c => vp[c + 3] + g * vp[c + a]); if (dot(q, p) + q[3] < -r * Math.hypot(q[0], q[1], q[2])) return false }
      return dot([vp[3], vp[7], vp[11]], p) + vp[15] > -r;
    };
    function tube(u, k) { gl.uniform1i(u.uGlass, k === undefined ? 0 : 1); if (k !== undefined) gl.uniform3f(u.uTube, TUBE.x, TUBE.y0 + k * TUBE.step, TUBE.r) }

    function draw({ cam, view, time = 0, spin = [0, 0, 0, 0, 0, 0], alpha = 1, hand: touch, frames, busy }) {
      if (!G || !G.size) return;
      hand = touch || { sway: 0, tube: -9, force: 0 };
      stats.triangles = stats.drawCalls = 0;
      const S = G.size, eye = cam.slice(0, 3); let vp = filmMatrix(cam, view, W, H);
      if (frames) vp = frames.map(f => filmMatrix(f.cam, view, W, H, f.h).map(v => v * f.weight)).reduce((a, b) => a.map((v, i) => v + b[i]));
      const seen = pieces.map((piece, i) => {
        const poses = piece.parts.map(p => posePart(p, time, spin)), show = piece.parts.map((p, j) => inView(vp, poses[j].p, p.reach + .1)); return { piece, i, poses, show };
      }).filter(s => s.show.some(Boolean));
      gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, PW, PH); gl.clearColor(0, 0, 0, 0);
      if (alpha <= 0 || !seen.length) { gl.clear(gl.COLOR_BUFFER_BIT); return }

      gl.enable(gl.DEPTH_TEST); gl.disable(gl.BLEND); gl.disable(gl.CULL_FACE);
      const D = G.depth.u, M = G.model.u, lit = seen.filter(s => s.i !== 2); // plates only glow, nothing falls on them
      gl.useProgram(G.depth.p); gl.uniform1f(D.uUnit, 1 / 4096); gl.uniform3fv(D.uCam, eye); tube(D);
      gl.bindFramebuffer(gl.FRAMEBUFFER, G.shadowFrame); gl.viewport(0, 0, SHADOW, SHADOW); gl.bindVertexArray(G.mesh); beat++;
      lit.forEach((s, n) => { if (!s.piece.shaded || !frames || (!busy && beat % lit.length === n)) { shadows(s.piece, s.i, s.poses); s.piece.shaded = true } });

      gl.bindFramebuffer(gl.FRAMEBUFFER, S.multi); gl.viewport(0, 0, PW, PH); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      const still = { m: turnZ(0), p: [0, 0, 0] };
      gl.colorMask(false, false, false, false); gl.bindVertexArray(G.solid); gl.uniformMatrix4fv(D.uVP, false, vp); gl.uniform1f(D.uUnit, 1);
      setPose(D, still); gl.drawArrays(gl.TRIANGLES, 0, G.boxes); count(G.boxes);
      if (seen.some(s => s.i === 2)) for (let k = 0; k < 5; k++) { tube(D, k); setPose(D, { m: still.m, p: [TUBE.x, TUBE.y0 + k * TUBE.step, 0] }); gl.drawArrays(gl.TRIANGLES, G.boxes, G.rod); count(G.rod) }
      gl.colorMask(true, true, true, true);

      gl.useProgram(G.model.p); gl.bindVertexArray(G.mesh);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, G.lut); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D_ARRAY, G.env); gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D_ARRAY, G.shadow);
      gl.uniform1i(M.uLut, 0); gl.uniform1i(M.uEnv, 1); gl.uniform1i(M.uShadow, 2);
      gl.uniformMatrix4fv(M.uVP, false, vp); gl.uniform3fv(M.uCam, eye); gl.uniform1f(M.uUnit, 1 / 4096); gl.uniform1f(M.uAlpha, 1); tube(M);
      /* Plates come last, nearest tube first, each followed by its glass: what lies behind a tube is lost in it, as in the film. */
      const near = k => Math.hypot(eye[0] - TUBE.x, eye[1] - TUBE.y0 - k * TUBE.step), tubes = [0, 1, 2, 3, 4].sort((a, b) => near(a) - near(b)), after = k => {
        gl.useProgram(G.depth.p); gl.bindVertexArray(G.solid); gl.colorMask(false, false, false, false); gl.uniform1f(D.uUnit, 1); tube(D); setPose(D, { m: still.m, p: [TUBE.x, TUBE.y0 + k * TUBE.step, 0] });
        gl.drawArrays(gl.TRIANGLES, G.boxes + G.rod, G.glass); count(G.glass); gl.colorMask(true, true, true, true); gl.useProgram(G.model.p); gl.bindVertexArray(G.mesh);
      };
      for (const { piece, i, poses, show } of [...seen.filter(s => s.i !== 2), ...seen.filter(s => s.i === 2)]) {
        gl.uniform1i(M.uPiece, i); gl.uniform3fv(M.uCentre, CENTRES[i]); gl.uniform3fv(M.uSh, piece.sh);
        gl.uniform3fv(M.uLPos, piece.lights.flatMap(l => l.pos)); gl.uniform3fv(M.uLDir, piece.lights.flatMap(l => l.dir));
        gl.uniform3fv(M.uLColor, piece.lights.flatMap(l => l.color.map(c => c * l.power / (4 * Math.PI)))); gl.uniform2fv(M.uLCone, piece.lights.flatMap(l => [l.coneCos, (1 - l.coneCos) * l.blend]));
        gl.uniformMatrix4fv(M.uLMat, false, piece.lights.flatMap(l => [...l.mat]));
        if (i === 1) piece.parts.forEach((p, j) => { if (p.id === 'ring') { gl.uniformMatrix3fv(M.uRing, false, poses[j].turn); gl.uniform1f(M.uOpen, poses[j].open) } });
        const paint = (part, j) => {
          if (!show[j]) return;
          const pose = poses[j]; setPose(M, pose); if (i === 2) tube(M, part.key[1]);
          gl.uniform1i(M.uBallN, part.ballN); if (part.ballN) { gl.uniform4fv(M.uBall, part.ballAt); gl.uniform4fv(M.uTint, part.ballTint) }
          for (const q of part.prims) {
            const m = J.materials[q.mat], g = pose.gain || 1;
            if (i === 4 && m.name === 'copper' && Math.hypot(...eye.map((v, c) => v - part.pivot[c])) > 24) continue; // cables thinner than half a pixel only flicker
            gl.uniform3fv(M.uColor, m.color); gl.uniform3fv(M.uEmit, m.emit.map(v => v * g)); gl.uniform1f(M.uRough, m.rough); gl.uniform1f(M.uMetal, m.metal);
            gl.uniform1f(M.uCoat, m.coat); gl.uniform1f(M.uCoatRough, m.coatRough === undefined ? .08 : m.coatRough); gl.uniform1f(M.uIor, m.ior || 1.45); gl.uniform1f(M.uGrow, m.emit[0] > 2.5 && part.key[0] !== 'ring' ? .7 / 853 : 0);
            gl.drawElements(gl.TRIANGLES, q.count, gl.UNSIGNED_INT, q.first * 4); count(q.count);
          }
        };
        if (i !== 2) piece.parts.forEach(paint);
        else {
          for (const k of tubes) { piece.parts.forEach((part, j) => part.key[1] === k && paint(part, j)); after(k) }
          tube(M); const u = beadAt(time);
          if (u > 0 && u < 1 && pipe.length > 1) {
            const e = u * u * (3 - 2 * u), r = .075 * Math.min(1, Math.min(u, 1 - u) * 9);
            gl.bindVertexArray(G.solid); gl.uniform1f(M.uUnit, 1); setPose(M, { m: [r, 0, 0, 0, r, 0, 0, 0, r], p: onPipe(e) }); gl.uniform3f(M.uEmit, 11, 3.02, .55);
            gl.drawArrays(gl.TRIANGLES, G.boxes + G.rod + G.glass, G.ball); count(G.ball); gl.bindVertexArray(G.mesh); gl.uniform1f(M.uUnit, 1 / 4096);
          }
        }
      }

      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, S.multi); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, S.sharp.f); gl.blitFramebuffer(0, 0, PW, PH, 0, 0, PW, PH, gl.COLOR_BUFFER_BIT, gl.NEAREST);
      gl.invalidateFramebuffer(gl.READ_FRAMEBUFFER, [gl.COLOR_ATTACHMENT0, gl.DEPTH_ATTACHMENT]);

      /* bloom, then onto the page */
      gl.disable(gl.DEPTH_TEST); gl.bindVertexArray(G.none); gl.activeTexture(gl.TEXTURE4);
      const pass = (prog, from, to, set) => { gl.useProgram(prog.p); gl.uniform1i(prog.u.uTex, 4); gl.bindTexture(gl.TEXTURE_2D, from.t); gl.bindFramebuffer(gl.FRAMEBUFFER, to.f); gl.viewport(0, 0, to.w, to.h); set(prog.u); full() };
      let from = S.sharp;
      S.glow.forEach(({ a }, i) => { const src = from; pass(G.bright, src, a, u => { gl.uniform2f(u.uStep, 1 / a.w, 1 / a.h); gl.uniform1i(u.uCut, i ? 0 : 1) }); from = a });
      S.glow.forEach(({ d, a, b }, i) => { const s = [3, 12, 34][i] * 5 * view.k / d; pass(G.gauss, a, b, u => { gl.uniform1f(u.uSigma, s); gl.uniform2f(u.uStep, 1 / a.w, 0) }); pass(G.gauss, b, a, u => { gl.uniform1f(u.uSigma, s); gl.uniform2f(u.uStep, 0, 1 / a.h) }) });
      [5, 6, 7].forEach((unit, i) => { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, S.glow[i].a.t) }); gl.activeTexture(gl.TEXTURE4);
      pass(G.final, S.sharp, { f: null, w: PW, h: PH }, u => { gl.uniform1i(u.uB0, 5); gl.uniform1i(u.uB1, 6); gl.uniform1i(u.uB2, 7); gl.uniform1f(u.uAlpha, alpha) });
    }

    function resize(w, h, dpr = 1) {
      const pw = Math.max(1, Math.round(w * dpr)), ph = Math.max(1, Math.round(h * dpr)); if (w === W && h === H && pw === PW && ph === PH) return;
      W = w; H = h; PW = pw; PH = ph; canvas.width = pw; canvas.height = ph; if (G) buffers();
    }
    canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); G = null });
    canvas.addEventListener('webglcontextrestored', () => build().catch(e => { stats.error = e.message }));
    await build(); stats.loadMs = Math.round(performance.now() - began);
    return { resize, draw, software, stats };
  });
  if (!software) return load();
  /* Without a graphics card, answer at once and fetch nothing until someone insists by giving it a size. */
  let inner = null, size, started; const shell = {
    software, stats, ready: null, draw(o) { if (inner) inner.draw(o) },
    resize(...a) { size = a; if (inner) inner.resize(...a); else if (!started) { started = true; shell.ready = load().then(o => { inner = o; o.resize(...size) }); shell.ready.catch(e => { stats.error = e.message }) } }
  };
  return Promise.resolve(shell);
}
