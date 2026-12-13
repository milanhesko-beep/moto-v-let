window.__CDB_MOCK=(()=>{const store={};let user=null;const subs=[];let n=0;
 const col=c=>store[c]=store[c]||{};const emit=()=>subs.forEach(s=>s.fire());
 const run=(c,o={})=>{let l=Object.entries(col(c)).map(([id,d])=>({id,...JSON.parse(JSON.stringify(d))}));if(o.where){const w=o.where;if(w.length===3){const[f,op,v]=w;l=l.filter(x=>op==='>'?x[f]>v:op==='<'?x[f]<v:op==='>='?x[f]>=v:op==='<='?x[f]<=v:x[f]===v)}else l=l.filter(x=>x[w[0]]===w[1])}if(o.orderBy){const[f,dir]=o.orderBy;l.sort((a,b)=>(a[f]>b[f]?1:-1)*(dir==='desc'?-1:1))}if(o.limit)l=l.slice(0,o.limit);return l};
 return {async init(){return true},me(){return user},async signIn(){user={uid:'u_milan',name:'Milan'};onCommunityAuth()},async signOut(){user=null;onCommunityAuth()},
  _as(u){user=u;onCommunityAuth()},_store:store,
  async list(c,o){return run(c,o)},async get(c,id){const d=col(c)[id];return d?{id,...JSON.parse(JSON.stringify(d))}:null},
  async add(c,d){const id='id'+(++n);col(c)[id]={...d,created:Date.now()+n};emit();return id},
  async set(c,id,d){col(c)[id]={...(col(c)[id]||{}),...d};emit()},
  async update(c,id,p){const d=col(c)[id];if(!d)throw new Error('no doc');for(const[k,v]of Object.entries(p)){const ks=k.split('.');let o=d;for(let i=0;i<ks.length-1;i++){o[ks[i]]=o[ks[i]]||{};o=o[ks[i]]}if(v===null)delete o[ks[ks.length-1]];else o[ks[ks.length-1]]=v}emit()},
  async del(c,id){delete col(c)[id];emit()},
  listen(c,o,cb){const s={fire:()=>cb(run(c,o))};subs.push(s);setTimeout(s.fire,0);return()=>{const i=subs.indexOf(s);if(i>=0)subs.splice(i,1)}},
  async createRoute(meta,geo){const id='r'+(++n);col('routes')[id]={...meta,created:Date.now()+n};col('routeGeo')[id]=geo;emit();return id}}})();
