/* claude.ai 밖에서 앱이 돌도록 저장소·다운로드를 이 기기 브라우저로 바꿔 주는 부분 */
(function(){
  const P=window.MH_PREFIX||'mh:';
  const ls={get(k){try{return localStorage.getItem(k)}catch(e){return null}},set(k,v){try{localStorage.setItem(k,v);return true}catch(e){return false}},del(k){try{localStorage.removeItem(k)}catch(e){}}};
  const load=c=>{try{return JSON.parse(ls.get(P+'c:'+c)||'{}')||{}}catch(e){return {}}};
  const save=(c,o)=>{if(!ls.set(P+'c:'+c,JSON.stringify(o))){const e=new Error('저장 공간이 부족해요');e.code='quota';throw e}};
  const clone=o=>o==null?o:JSON.parse(JSON.stringify(o));
  const subs=new Map();
  const notify=c=>{(subs.get(c)||[]).forEach(f=>{try{f()}catch(e){console.error(e)}})};
  const listen=(c,f)=>{if(!subs.has(c))subs.set(c,[]);subs.get(c).push(f);setTimeout(f,0);return()=>{const a=subs.get(c);const i=a.indexOf(f);if(i>=0)a.splice(i,1)}};
  const docSnap=(id,v)=>({id,exists:v!==undefined,data:()=>clone(v),ref:null});
  const colSnap=(arr)=>({docs:arr.map(([id,v])=>docSnap(id,v)),empty:!arr.length,size:arr.length,metadata:{fromCache:false}});
  const mark=(c,id)=>ls.set(P+'m:'+c+'/'+id,'1');
  const newId=()=>Date.now().toString(36)+Math.random().toString(36).slice(2,8);
  function docRef(c,id){return{
    id,
    async set(v,opt){mark(c,id);const o=load(c);o[id]=opt&&opt.merge?{...(o[id]||{}),...clone(v)}:clone(v);save(c,o);notify(c)},
    async update(v){mark(c,id);const o=load(c);if(!o[id]){const e=new Error('없는 문서');e.code='not_found';throw e}o[id]={...o[id],...clone(v)};save(c,o);notify(c)},
    async delete(){mark(c,id);const o=load(c);delete o[id];save(c,o);notify(c)},
    async get(){return docSnap(id,load(c)[id])},
    onSnapshot(cb){return listen(c,()=>cb(docSnap(id,load(c)[id])))}
  }}
  function query(c,ord){
    const list=()=>{let a=Object.entries(load(c));if(ord){const[f,d]=ord;a.sort((x,y)=>{const p=x[1][f],q=y[1][f];return (p<q?-1:p>q?1:0)*(d==='desc'?-1:1)})}return a};
    return{
      orderBy(f,d){return query(c,[f,d||'asc'])},
      async get(){return colSnap(list())},
      onSnapshot(cb){return listen(c,()=>cb(colSnap(list())))},
      doc(id){return docRef(c,id)},
      async add(v){const id=newId();await docRef(c,id).set(v);return{id}}
    }
  }
  const db={collection:c=>query(c),doc:p=>{const i=p.lastIndexOf('/');return docRef(p.slice(0,i),p.slice(i+1))}};
  const downloads={async save({filename,data}){const u=URL.createObjectURL(data instanceof Blob?data:new Blob([data]));const a=document.createElement('a');a.href=u;a.download=filename||'download';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),4000);return{ok:true}}};
  const user={isOwner:async()=>true,can:async()=>true};
  window.claude={use:async n=>n==='db'?db:n==='downloads'?downloads:n==='user'?user:null};
  /* 기본 기록 넣기: 이 기기에서 고친 문서는 덮어쓰지 않음 */
  window.MH_seed=function(seed,ver){if(!seed||ls.get(P+'seedVer')===ver)return;
    for(const c of Object.keys(seed)){const o=load(c);for(const id of Object.keys(seed[c]))if(!ls.get(P+'m:'+c+'/'+id))o[id]=seed[c][id];save(c,o)}
    ls.set(P+'seedVer',ver)};
  /* 백업: 이 기기에 저장된 기록 전체를 파일로 */
  window.MH_backup=function(){const out={app:P,at:new Date().toISOString(),c:{}};
    for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);if(k&&k.startsWith(P+'c:'))out.c[k.slice((P+'c:').length)]=load(k.slice((P+'c:').length))}
    return out};
  window.MH_restore=function(obj){if(!obj||!obj.c)throw new Error('백업 파일 형식이 아니에요');let n=0;
    for(const c of Object.keys(obj.c)){const o=load(c);for(const id of Object.keys(obj.c[c])){o[id]=obj.c[c][id];n++}save(c,o);notify(c)}return n};
})();
