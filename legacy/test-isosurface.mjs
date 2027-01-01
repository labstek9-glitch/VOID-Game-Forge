import assert from 'node:assert/strict';
import {performance} from 'node:perf_hooks';
import {createHash} from 'node:crypto';
import {extractIsosurface,densityHalo} from './isosurface.mjs';
let checks=0;const ok=(v,m)=>{checks++;assert.ok(v,m);},hash=a=>createHash('sha256').update(Buffer.from(a.buffer,a.byteOffset,a.byteLength)).digest('hex');
const vec=(a,i)=>Array.from(a.subarray(i*3,i*3+3));
const world=(m,i)=>vec(m.positions,i).map((x,j)=>x+m.origin[j]*m.cellSize);
const canon=(a,b)=>a<b?a+'~'+b:b+'~'+a;
function audit(m){
 ok(m.indices.length===m.stats.triangles*3&&m.positions.length===m.stats.vertices*3,'actual counts');
 ok(m.normals.length===m.positions.length&&m.uvw.length===m.positions.length&&m.uvs.length===m.stats.vertices*2,'attribute dimensions');
 ok(new Set(m.vertexKeys).size===m.stats.vertices,'canonical vertex keys unique');
 for(let i=0;i<m.stats.vertices;i++){
  let p=vec(m.positions,i),n=vec(m.normals,i);ok(p.every((x,j)=>Number.isFinite(x)&&x>=-1e-7&&x<=m.cells[j]*m.cellSize+1e-6),'bounds');
  ok(Math.abs(Math.hypot(...n)-1)<1e-6,'unit outward normal');
 }
 let tri=new Set();
 for(let i=0;i<m.indices.length;i+=3){let q=Array.from(m.indices.subarray(i,i+3));ok(new Set(q).size===3&&q.every(i=>i<m.stats.vertices),'valid triangle');
  let [a,b,c]=q.map(i=>vec(m.positions,i)),u=b.map((x,j)=>x-a[j]),v=c.map((x,j)=>x-a[j]);
  let N=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];
  ok(Math.hypot(...N)>1e-10*m.cellSize*m.cellSize,'nondegenerate triangle');
  let key=q.slice().sort((a,b)=>a-b).join(',');ok(!tri.has(key),'no duplicate triangle');tri.add(key);
 }
 return m;
}
function seam(a,b,axis,plane){
 const edgeSet=m=>{let map=new Map();for(let i=0;i<m.indices.length;i+=3){
  let q=Array.from(m.indices.subarray(i,i+3));for(let j=0;j<3;j++){let x=q[j],y=q[(j+1)%3],p=world(m,x),s=world(m,y);if(Math.abs(p[axis]-plane)<1e-7&&Math.abs(s[axis]-plane)<1e-7){let k=canon(m.vertexKeys[x],m.vertexKeys[y]);map.set(k,(map.get(k)??0)+1);}}
 }return map;};
 let A=edgeSet(a),B=edgeSet(b);
 ok(A.size===B.size,'seam edge count');for(const [k,v] of A){ok(B.get(k)===v,'same exact canonical seam edge');ok(v===1,'only one triangle at chunk boundary');}
 let map=m=>new Map(m.vertexKeys.map((k,i)=>[k,i])),K=map(b),shared=0,maxPos=0,maxNormal=0,maxUV=0;
 for(let i=0;i<a.vertexKeys.length;i++){
  let j=K.get(a.vertexKeys[i]);if(j===undefined)continue;shared++;
  let p=world(a,i),q=world(b,j),n=vec(a.normals,i),r=vec(b.normals,j),u=vec(a.uvw,i),v=vec(b.uvw,j);
  let d=Math.hypot(...p.map((x,k)=>x-q[k])),dn=Math.hypot(...n.map((x,k)=>x-r[k])),du=Math.max(...u.map((x,k)=>Math.abs((x-v[k])-Math.round(x-v[k]))));
  ok(d<2e-6&&dn<1e-7&&du<3e-5,'paired shared vertex position/normal/repeat phase');maxPos=Math.max(maxPos,d);maxNormal=Math.max(maxNormal,dn);maxUV=Math.max(maxUV,du);
 }
 return {edges:A.size,shared,maxPos,maxNormal,maxUV};
}
const center=[.23,.17,-.44],radius=5.6,sphere=(x,y,z)=>radius*radius-(x-center[0])**2-(y-center[1])**2-(z-center[2])**2;
const cv=[8,8,8],opts={cells:cv,cellSize:.28,iso:0,textureScale:.93,includeKeys:true},chunks=[];
let t0=performance.now();
for(let z of [-8,0])for(let y of [-8,0])for(let x of [-8,0])chunks.push(audit(extractIsosurface({...opts,origin:[x,y,z],sample:sphere})));
let sphereMs=performance.now()-t0,glue=new Map(),sphereSeams=[],maxRadialError=0,minNormalDot=1;
for(const m of chunks){
 for(let i=0;i<m.stats.vertices;i++){let p=world(m,i).map((x,j)=>x/.28-center[j]),len=Math.hypot(...p);maxRadialError=Math.max(maxRadialError,Math.abs(len-radius));let n=vec(m.normals,i),d=n.reduce((a,x,j)=>a+x*p[j]/len,0);minNormalDot=Math.min(minNormalDot,d);ok(d>.99999,'sphere analytic outward gradient');}
 for(let i=0;i<m.indices.length;i+=3){let q=Array.from(m.indices.subarray(i,i+3));for(let j=0;j<3;j++){let a=m.vertexKeys[q[j]],b=m.vertexKeys[q[(j+1)%3]],k=canon(a,b),old=glue.get(k)??[0,0];old[0]++;old[1]+=a<b?1:-1;glue.set(k,old);}}
 for(let axis=0;axis<3;axis++){let next=m.origin.slice();next[axis]+=8;let b=chunks.find(q=>q.origin.every((x,j)=>x===next[j]));if(b)sphereSeams.push(seam(m,b,axis,next[axis]*m.cellSize));}
}
for(let [n,w] of glue.values())ok(n===2&&w===0,'closed welded sphere manifold opposite edge winding');
const tunnel=(x,y,z)=>{let cy=1.15*Math.sin(x*.14),cz=.7*Math.cos(x*.17),r=3.1+.35*Math.sin(x*.19);return (y-cy)**2+(z-cz)**2-r*r;};
const tunnelChunks=[];
t0=performance.now();
for(let x of [-16,0,16])tunnelChunks.push(audit(extractIsosurface({origin:[x,-8,-8],cells:[16,16,16],cellSize:1,iso:0,sample:tunnel,includeKeys:true,textureScale:2})));
let tunnelMs=performance.now()-t0,tunnelSeams=[];
for(let i=1;i<tunnelChunks.length;i++)tunnelSeams.push(seam(tunnelChunks[i-1],tunnelChunks[i],0,tunnelChunks[i].origin[0]));
for(let m of tunnelChunks)for(let i=0;i<m.stats.vertices;i++){
 let [x,y,z]=world(m,i),cy=1.15*Math.sin(x*.14),cz=.7*Math.cos(x*.17),n=vec(m.normals,i);
 ok(n[1]*(cy-y)+n[2]*(cz-z)>0,'cave normal faces traversable interior');
}
let plane=extractIsosurface({origin:[-4,-4,-4],cells:[8,8,8],sample:(x,y,z)=>y,iso:0,includeKeys:true});
audit(plane);ok(plane.stats.vertices===81&&plane.stats.triangles===128,'exact lattice-plane no degenerate duplicates');
for(let i=0;i<plane.stats.vertices;i++)ok(world(plane,i)[1]===0&&vec(plane.normals,i).join(',')==='0,-1,0','exact iso-node normal');
let plane2=extractIsosurface({origin:[4,-4,-4],cells:[8,8,8],sample:(x,y,z)=>y,iso:0,includeKeys:true});seam(plane,plane2,0,4);
let empty=extractIsosurface({origin:[0,0,0],cells:[4,4,4],sample:()=>0,iso:.5});ok(empty.indices.length===0,'empty homogeneous field');
let isoEmpty=extractIsosurface({origin:[0,0,0],cells:[4,4,4],sample:()=>.5,iso:.5});ok(isoEmpty.indices.length===0,'equal-isovalue plateau classified void');
let other=extractIsosurface({...opts,origin:[0,0,0],sample:sphere});let m=chunks.find(x=>x.origin.join()==='0,0,0');for(let k of ['positions','normals','uvw','indices'])ok(hash(m[k])===hash(other[k]),'repeat byte exact');
for(let f of [()=>extractIsosurface({...opts,origin:[0,0,0],sample:sphere,maxTriangles:1}),()=>extractIsosurface({...opts,origin:[0,0,0],sample:sphere,maxVertices:1}),()=>extractIsosurface({...opts,origin:[0,0,0],sample:()=>NaN}),()=>extractIsosurface({...opts,origin:[0,0,0],cells:[49,1,1],sample:sphere}),()=>extractIsosurface({...opts,origin:[0,0,0],sample:sphere,halo:densityHalo([1,0,0],cv,sphere)})]){assert.throws(f);checks++;}
for(const bad of [{textureScale:Number.MIN_VALUE},{cellSize:Number.MIN_VALUE},{includeKeys:'yes'},{origin:[1e9-8,0,0],cellSize:1000,textureScale:1e-6}]){assert.throws(()=>extractIsosurface({...opts,origin:[0,0,0],sample:sphere,...bad}));checks++;}
const badHalo=densityHalo([0,0,0],cv,sphere);badHalo.values[0]=Infinity;assert.throws(()=>extractIsosurface({...opts,origin:[0,0,0],halo:badHalo}));checks++;
for(const mesh of [plane,...chunks,...tunnelChunks])for(const data of [mesh.positions,mesh.normals,mesh.uvs,mesh.uvw]){ok(data.every(Number.isFinite),'finite output attribute');}
console.log(JSON.stringify({checks,sphere:{chunks:chunks.length,triangles:chunks.reduce((a,b)=>a+b.stats.triangles,0),weldedEdges:glue.size,seams:sphereSeams,maxRadialErrorCells:maxRadialError,minNormalDot,ms:sphereMs},tunnel:{chunks:tunnelChunks.length,triangles:tunnelChunks.reduce((a,b)=>a+b.stats.triangles,0),seams:tunnelSeams,ms:tunnelMs},plane:plane.stats,hashes:{sphere:hash(m.positions),tunnel:hash(tunnelChunks[1].positions)}},null,2));
