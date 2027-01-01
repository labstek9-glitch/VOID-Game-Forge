// CPU triangle rasterizer V1. No WebGL, no DOM, no third-party runtime.
// World: metres, Y-up; yaw 0 faces -Z; pitch positive looks up.
// Mesh: indexed CCW triangles, positions/normals/UV/colors (linear RGB), optional material.
const finite=Number.isFinite;
const preparedMeshes=new WeakSet();
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
function unit(a) {const n=Math.hypot(...a);if(!finite(n)||n<=1e-15)throw Error('zero/nonfinite direction');return a.map(x=>x/n);}
const s2l=Float32Array.from({length:256},(_,i)=>{let x=i/255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4;});
const l2s=Uint8Array.from({length:4097},(_,i)=>{let x=i/4096;return Math.round(255*(x<=.0031308?12.92*x:1.055*x**(1/2.4)-.055));});
const toByte=x=>l2s[Math.round(clamp(x,0,1)*4096)];
function checkArray(a,n,label,maxMagnitude=1e12) {
 if(!a||a.length!==n)throw Error('invalid '+label+' length');
 for(let i=0;i<n;i++)if(!finite(a[i])||Math.abs(a[i])>maxMagnitude)throw Error('nonfinite or out-of-range '+label);
}
export function textureRGBA(width,height,data,options={}) {
 if(!data||!Number.isInteger(width)||!Number.isInteger(height)||Math.min(width,height)<1||Math.max(width,height)>4096||data.length!==width*height*4||!(data instanceof Uint8Array||data instanceof Uint8ClampedArray))throw Error('invalid RGBA texture');
 const wrap=options.wrap??'repeat',filter=options.filter??'linear';
 if(!['repeat','clamp'].includes(wrap)||!['nearest','linear'].includes(filter))throw Error('unsupported texture sampler');
 return {width,height,data,wrap,filter};
}
function getTex(tex,u,v,out) {
 const {width:w,height:h,data,wrap,filter}=tex;
 if(wrap==='repeat'){u-=Math.floor(u);v-=Math.floor(v);} else {u=clamp(u,0,1);v=clamp(v,0,1);}
 if(filter==='nearest') {
  let i=(Math.min(w-1,Math.floor(u*w))+Math.min(h-1,Math.floor(v*h))*w)*4;
  out[0]=s2l[data[i]];out[1]=s2l[data[i+1]];out[2]=s2l[data[i+2]];out[3]=data[i+3]/255;return;
 }
 let x=u*w-.5,y=v*h-.5,ix=Math.floor(x),iy=Math.floor(y),fx=x-ix,fy=y-iy;
 let x0=ix,x1=ix+1,y0=iy,y1=iy+1;
 if(wrap==='repeat'){x0=(x0+w)%w;x1=(x1+w)%w;y0=(y0+h)%h;y1=(y1+h)%h;}
 else {x0=clamp(x0,0,w-1);x1=clamp(x1,0,w-1);y0=clamp(y0,0,h-1);y1=clamp(y1,0,h-1);}
 let i00=(x0+y0*w)*4,i10=(x1+y0*w)*4,i01=(x0+y1*w)*4,i11=(x1+y1*w)*4;
 let a=(1-fx)*(1-fy),b=fx*(1-fy),c=(1-fx)*fy,d=fx*fy;
 for(let k=0;k<3;k++)out[k]=a*s2l[data[i00+k]]+b*s2l[data[i10+k]]+c*s2l[data[i01+k]]+d*s2l[data[i11+k]];
 out[3]=(a*data[i00+3]+b*data[i10+3]+c*data[i01+3]+d*data[i11+3])/255;
}
export function prepareMesh(mesh) {
 if(!mesh||typeof mesh!=='object')throw Error('invalid mesh');
 let p=mesh.positions,n=mesh.normals,uv=mesh.uvs,c=mesh.colors,i=mesh.indices;
 if(!p||p.length%3||!i||i.length%3||p.length===0||p.length>3e6||i.length>3e6)throw Error('invalid mesh size');
 checkArray(p,p.length,'positions');let nv=p.length/3;
 if(n){checkArray(n,p.length,'normals');for(let j=0;j<n.length;j+=3){let m=Math.hypot(n[j],n[j+1],n[j+2]);if(m<1e-10)throw Error('zero normal');}}
 if(uv)checkArray(uv,nv*2,'UV');if(c){checkArray(c,nv*3,'color');for(const v of c)if(v<0||v>1)throw Error('invalid linear color');}
 for(let j=0;j<i.length;j++)if(!Number.isInteger(i[j])||i[j]<0||i[j]>=nv)throw Error('invalid index');
 let base=mesh.material?.baseColor??[1,1,1];checkArray(base,3,'baseColor');if(base.some(v=>v<0||v>1))throw Error('invalid baseColor');
 let alpha=mesh.material?.alphaCutoff??0;if(!finite(alpha)||alpha<0||alpha>1)throw Error('invalid alphaCutoff');
 let tex=mesh.material?.texture??null;if(tex&&!uv)throw Error('texture needs UV');
 if(tex)tex=textureRGBA(tex.width,tex.height,tex.data,tex);
 const doubleSided=mesh.material?.doubleSided??true;if(typeof doubleSided!=='boolean')throw Error('invalid doubleSided');
 // Inputs are borrower-owned arrays; do not mutate between prepareMesh and finish.
 const prepared={positions:p,normals:n,uvs:uv,colors:c,indices:i,material:{baseColor:base,alphaCutoff:alpha,texture:tex,doubleSided},vertexCount:nv};preparedMeshes.add(prepared);return prepared;
}
function clip(poly,k,tanX,tanY,near,far) {
 const distance=v=>k===0?v[2]-near:k===1?far-v[2]:k===2?v[2]*tanX+v[0]:k===3?v[2]*tanX-v[0]:k===4?v[2]*tanY+v[1]:v[2]*tanY-v[1];
 let result=[],a=poly[poly.length-1],da=distance(a);
 for(const b of poly){let db=distance(b);
  if((da>=0)!==(db>=0)){let t=da/(da-db);let q=new Float64Array(8);for(let j=0;j<8;j++)q[j]=a[j]+t*(b[j]-a[j]);result.push(q);}
  if(db>=0)result.push(b);a=b;da=db;
 }
 return result;
}
const edge=(ax,ay,bx,by,x,y)=>(bx-ax)*(y-ay)-(by-ay)*(x-ax);
const topLeft=(ax,ay,bx,by)=>by<ay||(by===ay&&bx>ax);
export class SoftwareRenderer {
 constructor(width,height,options={}) {
  this.tileSize=options.tileSize??16;this.maxTriangles=options.maxTriangles??250000;this.maxBinEntries=options.maxBinEntries??2000000;
  if(!Number.isInteger(this.tileSize)||this.tileSize<8||this.tileSize>64||!Number.isInteger(this.maxTriangles)||this.maxTriangles<1||this.maxTriangles>500000||!Number.isInteger(this.maxBinEntries)||this.maxBinEntries<1||this.maxBinEntries>8000000)throw Error('invalid resource budgets');
  this.scratch=null;this.resize(width,height);
 }
 resize(w,h) {
  if(!Number.isInteger(w)||!Number.isInteger(h)||w<1||h<1||w*h>2073600)throw Error('invalid framebuffer size');
  this.width=w;this.height=h;this.rgba=new Uint8ClampedArray(w*h*4);this.depth=new Float32Array(w*h);this.owner=new Uint32Array(w*h);
  this.nx=Math.ceil(w/this.tileSize);this.ny=Math.ceil(h/this.tileSize);
  this.bins=Array.from({length:this.nx*this.ny},()=>[]);this.tris=[];this.active=false;
 }
 begin(camera,options={}) {
  this.active=false;
  const {x=0,y=0,z=0,yaw=0,pitch=0,fov=60,near=.05,far=200}=camera;
  if(![x,y,z,yaw,pitch,fov,near,far].every(finite)||fov<=1||fov>=175||near<1e-6||far<=near||far>1e12||[x,y,z].some(v=>Math.abs(v)>1e12)||Math.abs(pitch)>Math.PI/2)throw Error('invalid camera');
  const cp=Math.cos(pitch),sp=Math.sin(pitch),cy=Math.cos(yaw),sy=Math.sin(yaw);
  this.cam={x,y,z,r:[cy,0,sy],u:[-sy*sp,cp,cy*sp],f:[sy*cp,sp,-cy*cp],near,far,tanY:Math.tan(fov*Math.PI/360)};
  this.cam.tanX=this.cam.tanY*this.width/this.height;this.cam.focal=this.height/(2*this.cam.tanY);
  const sunlight=options.sun??[.5,.85,.3];checkArray(sunlight,3,'sunlight');this.sun=unit(sunlight);this.ambient=options.ambient??.45;this.diffuse=options.diffuse??.8;
  if(!finite(this.ambient)||!finite(this.diffuse)||this.ambient<0||this.diffuse<0||this.ambient>4||this.diffuse>4)throw Error('invalid light');
  this.fogColor=options.fogColor??[.3,.42,.55];checkArray(this.fogColor,3,'fog');if(this.fogColor.some(x=>x<0||x>1))throw Error('invalid fog color');
  this.fogStart=options.fogStart??far;this.fogEnd=options.fogEnd??far+1;
  if(!finite(this.fogStart)||!finite(this.fogEnd)||this.fogEnd<=this.fogStart)throw Error('invalid fog interval');
  let bg=options.background??[120,156,187];checkArray(bg,3,'background');if(bg.some(v=>v<0||v>255))throw Error('invalid background');
  let sky=(255<<24)|(Math.round(bg[2])<<16)|(Math.round(bg[1])<<8)|Math.round(bg[0]);
  // JS/wasm targets on current host are little endian, but explicit byte write ensures portability.
  if(new Uint8Array(Uint32Array.of(1).buffer)[0]===1)new Uint32Array(this.rgba.buffer).fill(sky>>>0);
  else for(let k=0;k<this.depth.length;k++)this.rgba.set([bg[0],bg[1],bg[2],255],k*4);
  this.depth.fill(0);this.owner.fill(0xffffffff);this.tris.length=0;for(const b of this.bins)b.length=0;
  this.stats={inputTriangles:0,clippedTriangles:0,screenTriangles:0,binEntries:0,coveredSamples:0,shadedSamples:0,alphaDiscarded:0,draws:0};
  this.active=true;return this;
 }
 addMesh(mesh,transform={}) {
  if(!this.active)throw Error('begin frame first');
  try {
  if(!mesh||!preparedMeshes.has(mesh)||!mesh.vertexCount)throw Error('prepareMesh first');
  let {translation=[0,0,0],scale=[1,1,1],yaw=0,id=this.stats.draws+1}=transform;
  if(typeof scale==='number')scale=[scale,scale,scale];
  checkArray(translation,3,'translation');checkArray(scale,3,'scale');
  if(scale.some(x=>x<1e-9)||!finite(yaw)||!Number.isInteger(id)||id<0||id>=0xffffffff)throw Error('invalid transform');
  const p=mesh.positions,n=mesh.normals,uv=mesh.uvs,col=mesh.colors,idx=mesh.indices,mat=mesh.material,cam=this.cam,r=cam.r,u=cam.u,f=cam.f,sin=Math.sin(yaw),cos=Math.cos(yaw),su=this.sun;
  let scratch=this.scratch;if(!scratch||scratch.codes.length<mesh.vertexCount){const capacity=Math.min(1000000,Math.max(mesh.vertexCount,scratch?scratch.codes.length*2:256));scratch={packed:new Float64Array(capacity*8),codes:new Uint8Array(capacity)};this.scratch=scratch;}let {packed,codes}=scratch;
  for(let i=0;i<mesh.vertexCount;i++){
   let j=3*i,k=8*i,q=2*i;
   let lx=p[j]*scale[0],ly=p[j+1]*scale[1],lz=p[j+2]*scale[2];
   let wx=cos*lx+sin*lz+translation[0]-cam.x,wy=ly+translation[1]-cam.y,wz=-sin*lx+cos*lz+translation[2]-cam.z;
   let X=wx*r[0]+wy*r[1]+wz*r[2],Y=wx*u[0]+wy*u[1]+wz*u[2],Z=wx*f[0]+wy*f[1]+wz*f[2];
   if(!finite(X)||!finite(Y)||!finite(Z))throw Error('nonfinite transformed vertex');
   packed[k]=X;packed[k+1]=Y;packed[k+2]=Z;packed[k+3]=uv?uv[q]:0;packed[k+4]=uv?uv[q+1]:0;
   let light=n?this.ambient:1;
   if(n){let nx=n[j]/scale[0],ny=n[j+1]/scale[1],nz=n[j+2]/scale[2],nn=Math.hypot(nx,ny,nz);light+=this.diffuse*Math.max(0,((cos*nx+sin*nz)*su[0]+ny*su[1]+(-sin*nx+cos*nz)*su[2])/nn);}
   for(let a=0;a<3;a++)packed[k+5+a]=mat.baseColor[a]*(col?col[j+a]:1)*light;
   let Xb=Z*cam.tanX,Yb=Z*cam.tanY;
   codes[i]=(Z<cam.near?1:0)|(Z>cam.far?2:0)|(X<-Xb?4:0)|(X>Xb?8:0)|(Y<-Yb?16:0)|(Y>Yb?32:0);
  }
  for(let k=0;k<idx.length;k+=3){
   this.stats.inputTriangles++;if(this.stats.inputTriangles>this.maxTriangles*4)throw Error('input triangle budget exceeded');
   let a=idx[k],b=idx[k+1],c=idx[k+2],or=codes[a]|codes[b]|codes[c];
   if(codes[a]&codes[b]&codes[c])continue;
   let A=packed.subarray(a*8,a*8+8),B=packed.subarray(b*8,b*8+8),C=packed.subarray(c*8,c*8+8);
   let poly=[A,B,C];
   if(!n){ // calculate flat directional lighting from camera-space face normal
    let ab=[B[0]-A[0],B[1]-A[1],B[2]-A[2]],ac=[C[0]-A[0],C[1]-A[1],C[2]-A[2]],N=cross(ab,ac),len=Math.hypot(...N);
    if(len<1e-15)continue;
    // Camera basis is left-handed (right,up,forward): reverse cross for world normal.
    let nx=-(N[0]*r[0]+N[1]*u[0]+N[2]*f[0])/len,ny=-(N[0]*r[1]+N[1]*u[1]+N[2]*f[1])/len,nz=-(N[0]*r[2]+N[1]*u[2]+N[2]*f[2])/len;
    let light=this.ambient+this.diffuse*Math.max(0,nx*su[0]+ny*su[1]+nz*su[2]);
    poly=poly.map(v=>{let q=v.slice();for(let j=0;j<3;j++)q[5+j]*=light;return q;});
   }
   if(or){this.stats.clippedTriangles++;for(let j=0;j<6&&poly.length>=3;j++)if(or&(1<<j))poly=clip(poly,j,cam.tanX,cam.tanY,cam.near,cam.far);}
   for(let j=1;j<poly.length-1;j++)this._bin(poly[0],poly[j],poly[j+1],mat,id);
  }
  this.stats.draws++;return this;
  } catch(err) {this.active=false;throw err;}
 }
 _bin(A,B,C,mat,id) {
  let {width:w,height:h,tileSize:ts,cam}=this;
  const project=v=>{let iz=1/v[2];return [w*.5+v[0]*cam.focal*iz,h*.5-v[1]*cam.focal*iz,iz,v[3]*iz,v[4]*iz,v[5]*iz,v[6]*iz,v[7]*iz];};
  let a=project(A),b=project(B),c=project(C),area=edge(a[0],a[1],b[0],b[1],c[0],c[1]);
  if(![...a,...b,...c,area].every(finite))throw Error('invalid projected vertex');
  if(Math.abs(area)<1e-10)return;
  // World CCW facing camera projects counterclockwise in y-down pixels (negative area).
  if(!mat.doubleSided&&area>=0)return;
  if(area<0){[b,c]=[c,b];area=-area;}
  let loX=clamp(Math.ceil(Math.min(a[0],b[0],c[0])-.5),0,w-1),hiX=clamp(Math.floor(Math.max(a[0],b[0],c[0])-.5),0,w-1),loY=clamp(Math.ceil(Math.min(a[1],b[1],c[1])-.5),0,h-1),hiY=clamp(Math.floor(Math.max(a[1],b[1],c[1])-.5),0,h-1);
  if(loX>hiX||loY>hiY)return;
  let tr={a,b,c,ia:1/area,loX,hiX,loY,hiY,mat,id,t0:topLeft(b[0],b[1],c[0],c[1]),t1:topLeft(c[0],c[1],a[0],a[1]),t2:topLeft(a[0],a[1],b[0],b[1])};
  if(this.tris.length>=this.maxTriangles)throw Error('screen triangle budget exceeded');
  this.tris.push(tr);this.stats.screenTriangles++;
  let index=this.tris.length-1;
  for(let ty=loY/ts|0;ty<=(hiY/ts|0);ty++)for(let tx=loX/ts|0;tx<=(hiX/ts|0);tx++){
   if(++this.stats.binEntries>this.maxBinEntries)throw Error('tile entry budget exceeded');
   this.bins[tx+ty*this.nx].push(index);
  }
 }
 finish() {
  if(!this.active)throw Error('begin frame first');this.active=false;
  let {width:w,height:h,tileSize:ts,depth,owner,rgba,stats}=this,texel=new Float64Array(4);
  let fogStart=this.fogStart,fogEnd=this.fogEnd,fc=this.fogColor;
  for(let ty=0;ty<this.ny;ty++)for(let tx=0;tx<this.nx;tx++){
   let lx=tx*ts,ly=ty*ts,hx=Math.min(w-1,lx+ts-1),hy=Math.min(h-1,ly+ts-1);
   for(const index of this.bins[tx+ty*this.nx]){
    let t=this.tris[index],{a,b,c,ia,mat,id}=t,x0=Math.max(lx,t.loX),x1=Math.min(hx,t.hiX),y0=Math.max(ly,t.loY),y1=Math.min(hy,t.hiY);
    const dx0=b[1]-c[1],dx1=c[1]-a[1],dx2=a[1]-b[1];
    for(let y=y0;y<=y1;y++){
     let xx=x0+.5,yy=y+.5;
     let e0=edge(b[0],b[1],c[0],c[1],xx,yy),e1=edge(c[0],c[1],a[0],a[1],xx,yy),e2=edge(a[0],a[1],b[0],b[1],xx,yy);
     for(let x=x0,i=y*w+x0;x<=x1;x++,i++,e0+=dx0,e1+=dx1,e2+=dx2){
      // Near-zero shared-edge roundoff gets consistent top-left tie; no double coverage.
      if(e0< -1e-9||e1< -1e-9||e2< -1e-9||(Math.abs(e0)<=1e-9&&!t.t0)||(Math.abs(e1)<=1e-9&&!t.t1)||(Math.abs(e2)<=1e-9&&!t.t2))continue;
      stats.coveredSamples++;
      let wa=e0*ia,wb=e1*ia,wc=e2*ia,iz=wa*a[2]+wb*b[2]+wc*c[2],dz=Math.fround(iz);
      if(dz<depth[i]||(dz===depth[i]&&id>=owner[i]))continue;
      let d=1/iz,rr=(wa*a[5]+wb*b[5]+wc*c[5])*d,gg=(wa*a[6]+wb*b[6]+wc*c[6])*d,bb=(wa*a[7]+wb*b[7]+wc*c[7])*d;
      if(mat.texture){
       getTex(mat.texture,(wa*a[3]+wb*b[3]+wc*c[3])*d,(wa*a[4]+wb*b[4]+wc*c[4])*d,texel);
       if(texel[3]<mat.alphaCutoff){stats.alphaDiscarded++;continue;}
       rr*=texel[0];gg*=texel[1];bb*=texel[2];
      }
      if(d>fogStart){let fog=clamp((d-fogStart)/(fogEnd-fogStart),0,1);rr+=(fc[0]-rr)*fog;gg+=(fc[1]-gg)*fog;bb+=(fc[2]-bb)*fog;}
      let j=i*4;rgba[j]=toByte(rr);rgba[j+1]=toByte(gg);rgba[j+2]=toByte(bb);rgba[j+3]=255;depth[i]=dz;owner[i]=id;stats.shadedSamples++;
     }
    }
   }
  }
  return {width:w,height:h,rgba,depth,owner,stats:{...stats}};
 }
}
