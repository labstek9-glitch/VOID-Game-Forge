// CPU-only bounded isosurface extraction for fictional game terrain.
// Freudenthal (marching-tetrahedra) cubes use the SAME face diagonal in every logical
// chunk. Global integer lattice coordinates, local output units, density > iso is solid.
// A one-node halo on each side makes shared edge normals independent of chunk residency.
// No renderer dependency, no timers, no hidden mutable state, no silent truncation.
const finite=Number.isFinite,integer=Number.isSafeInteger;
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,t)=>a.map(x=>x*t);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],norm=a=>Math.hypot(a[0],a[1],a[2]);
const lex=(a,b)=>a[0]-b[0]||a[1]-b[1]||a[2]-b[2];
const key=v=>v.join(',');
const vecInt=(v)=>Array.isArray(v)&&v.length===3&&v.every(integer);
const corners=[[0,0,0],[1,0,0],[0,1,0],[1,1,0],[0,0,1],[1,0,1],[0,1,1],[1,1,1]];
// Permutations of monotone path 000 -> 111. Every face uses its min->max diagonal.
const tets=[[0,1,3,7],[0,1,5,7],[0,2,3,7],[0,2,6,7],[0,4,5,7],[0,4,6,7]];
export function densityHalo(origin,cells,sample) {
 if(!vecInt(origin)||!vecInt(cells)||cells.some(n=>n<1||n>48)||cells.reduce((a,b)=>a*b,1)>110592||typeof sample!=='function')throw Error('invalid bounded density lattice');
 if(origin.some((n,i)=>Math.abs(n)>1e9||Math.abs(n+cells[i])>1e9))throw Error('logical lattice out of bounds');
 let [nx,ny,nz]=cells,dim=[nx+3,ny+3,nz+3],values=new Float64Array(dim[0]*dim[1]*dim[2]),at=0;
 for(let z=-1;z<=nz+1;z++)for(let y=-1;y<=ny+1;y++)for(let x=-1;x<=nx+1;x++){
  let d=sample(origin[0]+x,origin[1]+y,origin[2]+z);
  if(!finite(d)||Math.abs(d)>1e12)throw Error('nonfinite/out-of-range density sample');values[at++]=d;
 }
 return {origin:origin.slice(),cells:cells.slice(),dim,values};
}
export function extractIsosurface(options){
 if(!options||typeof options!=='object')throw Error('isosurface options required');
 const {origin,cells,cellSize=1,iso=.5,textureScale=1,texturePeriod=256,includeKeys=false,maxTriangles=100000,maxVertices=75000}=options;
 if(!vecInt(origin)||!vecInt(cells)||cells.some(x=>x<1||x>48)||cells.reduce((a,b)=>a*b,1)>110592||origin.some((x,i)=>Math.abs(x)>1e9||Math.abs(x+cells[i])>1e9))throw Error('invalid bounded lattice');
 if(!finite(cellSize)||cellSize<1e-6||cellSize>1000||!finite(iso)||Math.abs(iso)>1e12||!finite(textureScale)||textureScale<1e-6||textureScale>10000||typeof includeKeys!=='boolean'||!integer(texturePeriod)||texturePeriod<1||texturePeriod>65536||!integer(maxTriangles)||maxTriangles<1||maxTriangles>1000000||!integer(maxVertices)||maxVertices<1||maxVertices>750000)throw Error('invalid extraction budgets/scale');
 const halo=options.halo??densityHalo(origin,cells,options.sample);
 let [nx,ny,nz]=cells,dim=[nx+3,ny+3,nz+3];
 if(!vecInt(halo.origin)||!vecInt(halo.cells)||!vecInt(halo.dim)||halo.origin.some((x,i)=>x!==origin[i])||halo.cells.some((x,i)=>x!==cells[i])||halo.dim.some((x,i)=>x!==dim[i])||!(halo.values instanceof Float32Array||halo.values instanceof Float64Array)||halo.values.length!==dim.reduce((a,b)=>a*b,1))throw Error('halo origin/cells/dim mismatch');
 const D=halo.values;for(let d of D)if(!finite(d)||Math.abs(d)>1e12)throw Error('invalid density grid');
 const at=(x,y,z)=>((z+1)*dim[1]+y+1)*dim[0]+x+1;
 const gradient=(x,y,z)=>[D[at(x+1,y,z)]-D[at(x-1,y,z)],D[at(x,y+1,z)]-D[at(x,y-1,z)],D[at(x,y,z+1)]-D[at(x,y,z-1)]];
 const positions=[],normals=[],uvw=[],uv=[],indices=[],vertexKeys=[],maps=new Map(),triKeys=new Set();
 // UV phase is relative to an integer texture-period offset so repeating triplanar
 // coordinates remain small; neighboring chunks differ only by repeat-integer phase.
 const phase=origin.map(x=>{const v=x*cellSize/textureScale;if(!finite(v)||Math.abs(v)>Number.MAX_SAFE_INTEGER)throw Error('texture phase precision exceeded');return v-Math.floor(v/texturePeriod)*texturePeriod;});
 const stats={cells:nx*ny*nz,samples:D.length,activeCells:0,tetrahedra:0,degenerateSkipped:0,duplicatesSkipped:0,zeroGradient:0,vertices:0,triangles:0};
 function node(x,y,z){let l=[x,y,z];return {l,g:add(l,origin),d:D[at(x,y,z)]};}
 function vertex(A,B){
  if(lex(A.g,B.g)>0)[A,B]=[B,A];
  let den=B.d-A.d;if(!den)throw Error('internal same-density crossing');
  let T=(iso-A.d)/den;
  if(T< -1e-10||T>1+1e-10)throw Error('internal invalid crossing');
  T=Math.max(0,Math.min(1,T));let k;
  // Exact threshold endpoints are shared across any incident edge. No jitter,
  // and coincident point triangles are discarded below.
  if(A.d===iso){T=0;k='N:'+key(A.g);}
  else if(B.d===iso){T=1;k='N:'+key(B.g);}
  else k='E:'+key(A.g)+'|'+key(B.g);
  if(maps.has(k))return maps.get(k);
  if(vertexKeys.length>=maxVertices)throw Error('isosurface vertex budget exceeded');
  // Interpolate in local integer coordinates, never subtract large global floats.
  let l=A.l.map((x,i)=>x+(B.l[i]-x)*T),p=mul(l,cellSize);
  let na=gradient(...A.l),nb=gradient(...B.l),g=na.map((x,i)=>-(x+(nb[i]-x)*T)),len=norm(g);
  if(len<1e-15){stats.zeroGradient++;g=[0,1,0];}else g=mul(g,1/len);
  const tex=l.map((x,i)=>phase[i]+x*cellSize/textureScale);if(!tex.every(finite))throw Error('invalid texture coordinates');
  let id=vertexKeys.length;maps.set(k,id);vertexKeys.push(k);positions.push(...p);normals.push(...g);uvw.push(...tex);uv.push(tex[0],tex[2]);return id;
 }
 const getp=i=>positions.slice(i*3,i*3+3);
 function triangle(a,b,c,out){
  if(a===b||b===c||a===c){stats.degenerateSkipped++;return;}
  let pa=getp(a),pb=getp(b),pc=getp(c),n=cross(sub(pb,pa),sub(pc,pa)),area=norm(n);
  if(area<=cellSize*cellSize*1e-10){stats.degenerateSkipped++;return;}
  if(dot(n,out)<0)[b,c]=[c,b];
  const tk=[a,b,c].sort((x,y)=>x-y).join(':');if(triKeys.has(tk)){stats.duplicatesSkipped++;return;}triKeys.add(tk);
  if(indices.length/3>=maxTriangles)throw Error('isosurface triangle budget exceeded');indices.push(a,b,c);
 }
 function tetra(Q){
  const I=[],O=[];for(let q of Q)(q.d>iso?I:O).push(q);
  if(!I.length||!O.length)return;stats.tetrahedra++;
  const centroid=vs=>vs.reduce((s,v)=>add(s,v.l),[0,0,0]).map(x=>x/vs.length),out=sub(centroid(O),centroid(I));
  if(I.length===1||O.length===1){
   const lone=I.length===1?I[0]:O[0],rest=I.length===1?O:I;
   let v=rest.map(q=>vertex(lone,q));triangle(v[0],v[1],v[2],out);
  }else{
   const a=vertex(I[0],O[0]),b=vertex(I[0],O[1]),c=vertex(I[1],O[1]),d=vertex(I[1],O[0]);
   // Shorter diagonal reduces sliver geometry; deterministic index tie-break.
   const ac=dot(sub(getp(a),getp(c)),sub(getp(a),getp(c))),bd=dot(sub(getp(b),getp(d)),sub(getp(b),getp(d)));
   if(ac<=bd){triangle(a,b,c,out);triangle(a,c,d,out);}else{triangle(a,b,d,out);triangle(b,c,d,out);}
  }
 }
 for(let z=0;z<nz;z++)for(let y=0;y<ny;y++)for(let x=0;x<nx;x++){
  let cs=corners.map(q=>node(x+q[0],y+q[1],z+q[2])),inside=cs.filter(v=>v.d>iso).length;
  if(!inside||inside===8)continue;
  stats.activeCells++;for(let T of tets)tetra(T.map(i=>cs[i]));
 }
 // Remove any orphan crossing points from exact threshold degeneracies; preserve
 // stable first-use index order and canonical keys among actual triangles.
 const used=new Uint8Array(vertexKeys.length);for(let i of indices)used[i]=1;
 const remap=new Int32Array(vertexKeys.length).fill(-1),p=[],n=[],w=[],u=[],k=[];
 for(let i=0;i<used.length;i++)if(used[i]){remap[i]=k.length;k.push(vertexKeys[i]);p.push(...positions.slice(i*3,i*3+3));n.push(...normals.slice(i*3,i*3+3));w.push(...uvw.slice(i*3,i*3+3));u.push(...uv.slice(i*2,i*2+2));}
 const pp=new Float32Array(p),nn=new Float32Array(n),ww=new Float32Array(w),uu=new Float32Array(u),ii=new Uint32Array(indices.map(i=>remap[i]));
 for(const a of [pp,nn,ww,uu])for(const x of a)if(!finite(x))throw Error('nonfinite Float32 output');
 // Float32 positions are actual render data. Reject conversion-collapsed triangle
 // rather than returning a corrupt mesh or silently creating holes.
 for(let i=0;i<ii.length;i+=3){const v=[ii[i],ii[i+1],ii[i+2]].map(j=>[pp[j*3],pp[j*3+1],pp[j*3+2]]);if(norm(cross(sub(v[1],v[0]),sub(v[2],v[0])))<=cellSize*cellSize*1e-11)throw Error('isosurface Float32 triangle collapsed; refine density resolution or snap threshold');}
 stats.vertices=k.length;stats.triangles=ii.length/3;return {origin:origin.slice(),cells:cells.slice(),cellSize,iso,positions:pp,normals:nn,uvs:uu,uvw:ww,indices:ii,vertexKeys:includeKeys?k:undefined,stats};
}
