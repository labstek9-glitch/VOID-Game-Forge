/**
 * Forge geometry integrity gates. Pure ESM: usable in Node and the browser.
 * These gates do not measure appearance, texture fidelity, image similarity,
 * anatomical plausibility, or photorealism.
 */
export const MESH_QA_VERSION = '3.0.0-forge.1';
const isArrayLike = a => Array.isArray(a) || (ArrayBuffer.isView(a) && !(a instanceof DataView) && !(a instanceof BigInt64Array) && !(a instanceof BigUint64Array));
const result = (status, detail, evidence = {}) => ({ status, detail, ...evidence });

export function inspectMesh(mesh, { requireClosed = false, maxTriangles = 250_000 } = {}) {
  const positions = mesh?.positions, indices = mesh?.indices;
  const checks = {};
  const issues = [];
  if (!isArrayLike(positions) || positions.length < 9 || positions.length % 3 ||
      !isArrayLike(indices) || indices.length < 3 || indices.length % 3) {
    return { status: 'FAIL', vertexCount: 0, triangleCount: 0,
      checks: { buffers: result('FAIL', 'Position and index buffers must be nonempty, aligned VEC3 and triangle SCALAR arrays.') },
      issues: ['INVALID_BUFFERS'], scope: 'geometry integrity, not visual fidelity' };
  }
  const vertices = positions.length / 3, tris = indices.length / 3;
  if (!Number.isSafeInteger(maxTriangles) || maxTriangles < 1 || maxTriangles > 250_000 || vertices > 250_000 || tris > maxTriangles) return {status:'FAIL',vertexCount:vertices,triangleCount:tris,checks:{triangleBudget:result('FAIL','Mesh exceeds the bounded audit input')},issues:['triangleBudget'],scope:'geometry integrity, not visual fidelity'};
  let nonfinite = 0, badIndices = 0, degenerate = 0, zeroArea = 0, duplicateFaces=0;
  for (const v of positions) if (!Number.isFinite(v)) nonfinite++;
  if(nonfinite) return {status:'FAIL',vertexCount:vertices,triangleCount:tris,checks:{buffers:result('FAIL','Coordinates must be finite numbers',{nonfinite,badIndices:0})},issues:['buffers'],scope:'geometry integrity, not visual fidelity'};
  const faces=new Set();
  const edges = new Map(), adjacency = Array.from({length:vertices},()=>[]);
  const addEdge = (a, b) => {
    const key = `${Math.min(a,b)}:${Math.max(a,b)}`;
    const item = edges.get(key) || {count:0, orientation:0};
    item.count++;
    item.orientation += a < b ? 1 : -1;
    edges.set(key,item);
    adjacency[a].push(b); adjacency[b].push(a);
  };
  for(let i=0;i<indices.length;i+=3){
    const a=indices[i],b=indices[i+1],c=indices[i+2];
    if (![a,b,c].every(x => Number.isSafeInteger(x) && x>=0 && x<vertices)) {badIndices++;continue;}
    if(a===b||b===c||c===a){degenerate++;continue;}
    const face=[a,b,c].sort((x,y)=>x-y).join(':'); if(faces.has(face))duplicateFaces++; else faces.add(face);
    const j=a*3,k=b*3,l=c*3;
    const ax=positions[j],ay=positions[j+1],az=positions[j+2];
    const ux=positions[k]-ax,uy=positions[k+1]-ay,uz=positions[k+2]-az;
    const vx=positions[l]-ax,vy=positions[l+1]-ay,vz=positions[l+2]-az;
    const area2=Math.hypot(uy*vz-uz*vy,uz*vx-ux*vz,ux*vy-uy*vx);
    if(!Number.isFinite(area2)||area2 < 1e-10)zeroArea++;
    addEdge(a,b); addEdge(b,c);addEdge(c,a);
  }
  let boundaries=0,nonManifold=0,badWinding=0;
  for (const item of edges.values()) {
    if(item.count===1) boundaries++;
    if(item.count>2) nonManifold++;
    if(item.count===2&&item.orientation!==0) badWinding++;
  }
  const seen=new Uint8Array(vertices);let components=0,usedVertices=0;
  for (let i=0;i<vertices;i++){
    if(seen[i]||!adjacency[i].length)continue;
    components++;
    const queue=[i];seen[i]=1;usedVertices++;
    for(let p=0;p<queue.length;p++)for(const j of adjacency[queue[p]])if(!seen[j]){seen[j]=1;usedVertices++;queue.push(j);}
  }
  checks.buffers=result(badIndices===0&&nonfinite===0?'PASS':'FAIL','All coordinates finite and indices in range',{nonfinite,badIndices});
  checks.degeneracy=result(degenerate===0&&zeroArea===0?'PASS':'FAIL','No duplicate-index or near-zero-area triangles',{degenerate,zeroArea});
  checks.topology=result(nonManifold||badWinding||duplicateFaces?'FAIL':boundaries?requireClosed?'FAIL':'WARN':'PASS',
    'Indexed edges, duplicate faces and orientation; not vertex manifold or self-intersection proof',{boundaries,nonManifold,badWinding,duplicateFaces,connectedComponents:components,unusedVertices:vertices-usedVertices});
  checks.triangleBudget=result(tris<=maxTriangles?'PASS':'FAIL',`Authored triangle budget ${maxTriangles}`,{triangleCount:tris});
  if(mesh.normals==null)checks.normals=result('UNKNOWN','Normal attribute absent');
  else if(!isArrayLike(mesh.normals))checks.normals=result('FAIL','Invalid normal buffer');
  else {
    let bad=0; if(mesh.normals.length!==positions.length)bad=vertices;
    else for(let i=0;i<mesh.normals.length;i+=3){const values=[mesh.normals[i],mesh.normals[i+1],mesh.normals[i+2]];if(!values.every(Number.isFinite)){bad++;continue;}const n=Math.hypot(...values);if(!Number.isFinite(n)||Math.abs(n-1)>0.025)bad++;}
    checks.normals=result(bad?'FAIL':'PASS','Unit normals',{invalidNormals:bad});
  }
  if(mesh.uvs==null)checks.uvs=result('UNKNOWN','UV attribute absent');
  else if(!isArrayLike(mesh.uvs))checks.uvs=result('FAIL','Invalid UV buffer');
  else {
    let nonfiniteUV=0;if(mesh.uvs.length===vertices*2)for(const v of mesh.uvs)if(!Number.isFinite(v))nonfiniteUV++;
    checks.uvs=result(mesh.uvs.length!==vertices*2||nonfiniteUV?'FAIL':'PASS',
      'UV finiteness; UV tiling outside 0..1 is allowed',{nonfiniteUV,uvPairs:mesh.uvs.length/2});
  }
  if(mesh.joints != null || mesh.weights != null){
    const j=mesh.joints,w=mesh.weights;let badWeights=0,badJoints=0;
    if(mesh.jointCount!==undefined&&(!Number.isSafeInteger(mesh.jointCount)||mesh.jointCount<1)) badJoints++;
    if(!isArrayLike(j)||!isArrayLike(w)||j.length!==vertices*4||w.length!==vertices*4){badWeights=vertices;}
    else for(let i=0;i<vertices;i++){
      let sum=0;for(let k=0;k<4;k++){
        const n=w[i*4+k],joint=j[i*4+k];if(!Number.isFinite(n)||n < 0||n > 1)badWeights++; else sum+=n;
        if(!Number.isInteger(joint)||joint<0||(mesh.jointCount!==undefined&&joint>=mesh.jointCount))badJoints++;
      }
      if(Math.abs(sum-1)>0.0005)badWeights++;
    }
    checks.skin=result(badWeights||badJoints?'FAIL':'PASS','Normalized 4-component bone weights with valid joint indices',{badWeights,badJoints});
  }else checks.skin=result('UNKNOWN','Not a skinned mesh');
  const statuses=Object.values(checks).map(x=>x.status);
  const status=statuses.includes('FAIL')?'FAIL':statuses.includes('WARN')?'WARN':statuses.includes('UNKNOWN')?'INCOMPLETE':'PASS';
  for(const [k,v] of Object.entries(checks))if(v.status==='FAIL')issues.push(k);
  return {schema:'forge.mesh-qa/3',status,vertexCount:vertices,triangleCount:tris,checks,issues,
    scope:'mesh buffers, topology, skin attributes; not photorealism or perceptual quality'};
}

