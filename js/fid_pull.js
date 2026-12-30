// Fidelity pull v3 (run in ONE Fidelity tab; handles tags A and B in parallel). Defines window.__start(tag), __rows(tag,hl,opts), __stale(tag,hl), __txt(tag,key)
(()=>{
const B='/ftgw/digital/api-exp-options-research/api',sleep=ms=>new Promise(r=>setTimeout(r,ms));
const PORT='AAPL AMAT AMZN AVGO BA C COST GOOGL LHX META MSFT NFLX NKE NVDA ORCL SPY VOO'.split(' ');
const TK=PORT.concat('SNDK TSM ANT SPCX PLTR TSLA LLY MU QCOM INTC RTX LMT NOC GD CRWD GE F VRT MOD CEG ETN'.split(' '));
const Q={MSFT:.007,META:.003,NVDA:0,GOOGL:.003,AMAT:.008,AMZN:0,AAPL:.004,COST:.005,AVGO:.007,NFLX:0,ORCL:.012,LHX:.02,NKE:.03,BA:0,C:.03,SPY:.012,VOO:.012,SPCX:0,RTX:.02,LMT:.027,NOC:.015,GD:.02,GE:.005,CRWD:0,LLY:.007,PLTR:0,QCOM:.02,F:.05,TSLA:0,TSM:.012,VRT:.001,MOD:0,CEG:.005,ETN:.011,INTC:0,SNDK:0,MU:.003,ANT:0};
const EX=['2026-12-31','2027-01-08','2027-01-15','2027-01-22','2027-01-29','2027-02-19','2027-03-19','2027-04-16','2027-05-21','2027-06-17','2027-09-17','2027-12-17'];
const MON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const N=x=>{const t=1/(1+0.2316419*Math.abs(x)),d=0.3989423*Math.exp(-x*x/2),p=d*t*(0.3193815+t*(-0.3565638+t*(1.781478+t*(-1.821256+t*1.330274))));return x>0?1-p:p;};
const up=(S,H,s,T,r,q)=>{if(S>=H)return 1;if(!(s>0)||!(T>0))return 0;const b=Math.log(H/S),nu=r-q-s*s/2,sT=s*Math.sqrt(T);return N((-b+nu*T)/sT)+Math.exp(2*nu*b/(s*s))*N((-b-nu*T)/sT);};
const dn=(S,L,s,T,r,q)=>{if(S<=L)return 1;if(!(s>0)||!(T>0))return 0;const b=Math.log(L/S),nu=r-q-s*s/2,sT=s*Math.sqrt(T);return N((b-nu*T)/sT)+Math.exp(2*nu*b/(s*s))*N((b+nu*T)/sT);};
const r2=x=>Math.round(x*100)/100,pct=x=>Math.round(x*1000)/10;
async function getj(u){for(let i=0;i<3;i++){try{const t=await (await fetch(u,{credentials:'include'})).text();if(t.trim()[0]==='{')return JSON.parse(t);}catch(e){}await sleep(8000);}return null;}
async function chain(sym,iso){const [y,m,d]=iso.split('-');const lbl=MON[+m-1]+' '+d+' '+y;
 for(const t of ['W','','M']){const j=await getj(`${B}/slo-chain/v1?strikes=All&expirationDates=${encodeURIComponent(m+'/'+d+'/'+y)}&settlementTypes=${encodeURIComponent(lbl+'|'+t)}&symbol=${sym}&adjustedOptionsData=true`);
  const a=((j&&j.callsAndPuts)||[]).filter(r=>!r.adj&&r.expirationData.contractType==='NORMAL');if(a.length)return a;}return [];}
const mid=(b,a)=>(+b>0&&+a>0)?(+b+ +a)/2:null,F=x=>+x||0;
const pool=async(items,n,fn)=>{const q=items.slice();await Promise.all(Array.from({length:n},async()=>{while(q.length){const x=q.shift();try{await fn(x);}catch(e){R.err.push(String(e));}}}));};
let R=null;
async function quotes(){const o={};for(let i=0;i<TK.length;i+=20){const j=await getj(`${B}/quotes/v1?symbol=${TK.slice(i,i+20).join(',')}`);for(const q of j.quotes)o[q.quoteData.symbol]=q.quoteData;}return o;}
window.__start=async tag=>{
 const R_={q:{},grid:{},full:{},lean:'',y1:'',err:[],done:false,t0:new Date().toISOString()};window.__R=window.__R||{};window.__R[tag]=R_;R=R_;const err=R_.err;
 const Rl=R_;
 Rl.q=await quotes();const qq=Rl.q;
 // ---- lean
 const fri=[];for(let i=1;i<=50;i++){const x=new Date(Date.now()+i*864e5);if(x.getUTCDay()===5)fri.push(x.toISOString().slice(0,10));}
 const lines={};
 await pool(TK,3,async sym=>{const q=qq[sym],S=+q.lastPrice;let pv=0,cv=0,poi=0,coi=0;const legs=[];
  for(const [target,lo,hi] of [[14,9,22],[30,23,45]]){
   const cands=fri.map(e=>[e,Math.round((Date.parse(e)-Date.now())/864e5)]).filter(([,d])=>d>=lo&&d<=hi).sort((a,b)=>Math.abs(a[1]-target)-Math.abs(b[1]-target));
   let got=null;for(const [e] of cands){const rows=await chain(sym,e);if(rows.length){got={e,rows};break;}}
   if(!got){legs.push('null');continue;}
   const rows=got.rows,days=rows[0].expirationData.daysToExpiration;
   const nr=(f,k)=>rows.reduce((b,r)=>!b||Math.abs(+r.strike-k)<Math.abs(+b.strike-k)?r:b,null);
   const atm=nr(0,S),st=(mid(atm.callBid,atm.callAsk)||0)+(mid(atm.putBid,atm.putAsk)||0);
   for(const r of rows){pv+=F(r.putVolume);cv+=F(r.callVolume);poi+=F(r.putOpenInterest);coi+=F(r.callOpenInterest);}
   const cU=nr(0,S*1.1),pD=nr(0,S*.9),a=mid(cU.callBid,cU.callAsk),b=mid(pD.putBid,pD.putAsk);
   const pk=(side)=>{let best=null;for(const r of rows){const K=+r.strike;if(side==='P'&&!(K<S))continue;if(side==='C'&&!(K>S))continue;const bd=side==='P'?+r.putBid:+r.callBid,ad=side==='P'?+r.putAsk:+r.callAsk,d=Math.abs(+(side==='P'?r.putDelta:r.callDelta));if(!(bd>0&&ad>0)||!isFinite(d))continue;if(!best||Math.abs(d-.16)<Math.abs(best.d-.16))best={K,d};}return best?best.K:'';};
   const dnK=pk('P'),upK=pk('C'),f2=x=>String(+(+x).toFixed(2));
   legs.push(`${got.e.slice(5)},${days},${f2(st)},${(st/S*100).toFixed(1).replace(/\.0$/,'')},${dnK||0},${upK||0},${(a&&b)?f2(a/b):''},${dnK},${upK}`);}
  lines[sym]=`${sym} ${q.lastPrice} ${(+q.pctChgToday).toFixed(2)} ${q.lastTime} ${legs[0]} ${legs[1]} ${cv?(pv/cv).toFixed(2):'null'} ${coi?(poi/coi).toFixed(2):'0'} ${pv+cv}`;});
 Rl.lean=TK.map(s=>lines[s]).join('\n');
 // ---- y1 + grids + full rows (window 9-62 days)
 const hr={};for(const s of TK)hr[s]={hi:[],lo:[]};
 const ivn=v=>(+v>3?+v/100:+v);
 const ivAt=(g,X)=>{let lo=null,hi=null;for(const o of g){if(o.K<=X)lo=o;if(o.K>=X&&!hi)hi=o;}let iv;if(lo&&hi&&hi.K!==lo.K){const w=(X-lo.K)/(hi.K-lo.K);iv=lo.iv+w*(hi.iv-lo.iv);}else iv=(hi||lo).iv;return iv;};
 const today=new Date().toISOString().slice(0,10),jobs=[];for(const s of TK)for(const e of EX)if(e>today)jobs.push([s,e]);
 await pool(jobs,3,async([s,iso])=>{const rows=await chain(s,iso);await sleep(100);if(!rows.length)return;const days=rows[0].expirationData.daysToExpiration;
  const gc=rows.filter(r=>+r.callBid>0&&+r.callAsk>0&&+r.callImpliedVolatility>0).map(r=>({K:+r.strike,iv:ivn(r.callImpliedVolatility)})).sort((a,b)=>a.K-b.K);
  const gp=rows.filter(r=>+r.putBid>0&&+r.putAsk>0&&+r.putImpliedVolatility>0).map(r=>({K:+r.strike,iv:ivn(r.putImpliedVolatility)})).sort((a,b)=>a.K-b.K);
  (Rl.grid[s]=Rl.grid[s]||{})[iso]={days,gc,gp};
  if(days>=9&&days<=62)(Rl.full[s]=Rl.full[s]||{})[iso]={days,rows:rows.map(r=>({K:+r.strike,cb:+r.callBid,ca:+r.callAsk,cd:Math.abs(+r.callDelta),coi:F(r.callOpenInterest),pb:+r.putBid,pa:+r.putAsk,pd:Math.abs(+r.putDelta),poi:F(r.putOpenInterest)}))};
  const q=qq[s],S=+q.lastPrice,X1=+q.yearHighPrice,X2=+q.yearLowPrice,qd=Q[s]??0;
  if(gc.length&&X1>0)hr[s].hi.push({days,p:Math.round(up(S,X1,ivAt(gc,X1),days/365,0.04,qd)*1000)/10});
  if(gp.length&&X2>0)hr[s].lo.push({days,p:Math.round(dn(S,X2,ivAt(gp,X2),days/365,0.04,qd)*1000)/10});});
 Rl.y1=TK.map(s=>{const q=qq[s],c=(a,st)=>{if(!a.length)return '=-,-,-';a=a.slice().sort((x,y)=>x.days-y.days);const p30=a.reduce((m,o)=>Math.abs(o.days-30)<Math.abs(m.days-30)?o:m,a[0]).p;const cr=thr=>{let pd=0,pp0=st,rm=0;for(const o of a){const pp=Math.max(rm,o.p);rm=pp;if(pp>=thr){const w=(thr-pp0)/((pp-pp0)||1);return String(pd+Math.max(0,Math.min(1,w))*(o.days-pd));}pd=o.days;pp0=pp;}return 'b';};return '='+p30+','+cr(40)+','+cr(50);};return [s,q.lastPrice,q.yearHighPrice,q.yearHighDate,c(hr[s].hi,q.lastPrice>=q.yearHighPrice?100:0),q.yearLowPrice,q.yearLowDate,c(hr[s].lo,q.lastPrice<=q.yearLowPrice?100:0)].join('|');}).join('\n');
 Rl.done=true;Rl.t1=new Date().toISOString();return 'done';};
// ---- stale recompute (needs Cboe H,L): hl = "SYM:H:L;..."
const lvl=p=>p>=50?'ALERT-50':p>=40?'ALERT-40':'none';
const interp=(g,X)=>{let lo=null,hi=null;for(const o of g){if(o.K<=X)lo=o;if(o.K>=X&&!hi)hi=o;}if(lo&&hi&&hi.K!==lo.K){const w=(X-lo.K)/(hi.K-lo.K);return{iv:lo.iv+w*(hi.iv-lo.iv),under:false};}const o=hi||lo;return{iv:o.iv,under:!lo&&!!hi&&X<hi.K};};
window.__stale=(tag,hl)=>{const R_=window.__R[tag],out={},now=new Date();
 for(const it of hl.split(';').filter(Boolean)){const [s,H,L]=it.split(':'),Hn=+H,Ln=+L,q=R_.q[s],S=+q.lastPrice,qd=Q[s]??0,g=R_.grid[s]||{};
  const hi=[],lo=[],b25=[],b35=[],T25=r2(S*.75),T35=r2(S*.65);
  for(const e of Object.keys(g).sort()){const {days,gc,gp}=g[e],T=days/365;
   if(gc.length){const x=interp(gc,Hn);hi.push({days,p_touch:pct(up(S,Hn,x.iv,T,0.04,qd))});}
   if(gp.length){const x=interp(gp,Ln);lo.push({days,p_touch:pct(dn(S,Ln,x.iv,T,0.04,qd)),under:x.under});
    const a=interp(gp,T25),c=interp(gp,T35);b25.push({days,exp:e,p_touch:pct(dn(S,T25,a.iv,T,0.04,qd)),under:a.under});b35.push({days,exp:e,p_touch:pct(dn(S,T35,c.iv,T,0.04,qd)),under:c.under});}}
  for(const r of b35){const m=b25.find(x=>x.exp===r.exp);if(m&&r.p_touch>m.p_touch)r.p_touch=m.p_touch;}
  const near=(rs,h)=>rs.reduce((b,x)=>(!b||Math.abs(x.days-h)<Math.abs(b.days-h))?x:b,null);
  const cross=(rs,thr,start)=>{let pd=0,pp0=start,rm=0;for(const r of rs){const pp=Math.max(rm,r.p_touch);rm=pp;if(pp>=thr){const w=(thr-pp0)/((pp-pp0)||1);const x=pd+Math.max(0,Math.min(1,w))*(r.days-pd);return new Date(now.getTime()+x*864e5).toISOString().slice(0,10);}pd=r.days;pp0=pp;}return 'beyond ~13 mo';};
  const n30h=near(hi,30),n30l=near(lo,30),n90a=near(b25,90),n90b=near(b35,90);
  const bo=(rs,n,T)=>({target:T,p90:n?n.p_touch:null,d40:cross(rs,40,0),d50:cross(rs,50,0),lvl:n?lvl(n.p_touch):'n/a',under:rs.some(r=>r.under)});
  out[s]={S,t:q.lastTime+' ET',pbh:pct((Hn-S)/Hn),hp30:n30h?n30h.p_touch:null,hd40:cross(hi,40,S>=Hn?100:0),hd50:cross(hi,50,S>=Hn?100:0),hl:n30h?lvl(n30h.p_touch):'n/a',pal:pct((S-Ln)/Ln),lp30:n30l?n30l.p_touch:null,ld40:cross(lo,40,S<=Ln?100:0),ld50:cross(lo,50,S<=Ln?100:0),ll:n30l?lvl(n30l.p_touch):'n/a',b25:bo(b25,n90a,T25),b35:bo(b35,n90b,T35)};}
 R_.stale=JSON.stringify(out);const bb=v=>String(v).replace(/^beyond ~13 mo$/,'b'),bx=x=>[x.target,x.p90,bb(x.d40),bb(x.d50),x.lvl,x.under?1:0].join(',');R_.staleTxt=Object.entries(out).map(([s,d])=>[s,d.S,d.t,d.pbh,d.hp30,bb(d.hd40),bb(d.hd50),d.hl,d.pal,d.lp30,bb(d.ld40),bb(d.ld50),d.ll,bx(d.b25),bx(d.b35)].join('|')).join('\n');return Object.keys(out).length;};
// ---- picker v3 (verbatim logic from engine-picker-v3.js.md)
const pm=c=>(c.bid+c.ask)/2,liquid=c=>c.oi>=100&&c.bid>0&&c.ask>=c.bid&&(c.ask-c.bid)/pm(c)<=0.15,yr=(c,b)=>pm(c)/b*365/c.days*100;
const best=(a,f)=>a.reduce((x,y)=>(x==null||f(y)>f(x))?y:x,null),nearest=(a,f,t)=>a.reduce((x,y)=>(x==null||Math.abs(f(y)-t)<Math.abs(f(x)-t))?y:x,null);
const inWin=(c,nv)=>nv?(c.days>=21&&c.days<=60):(c.days>=15&&c.days<=50);
function pickCallExpiry(list,S,H){const u=list.filter(c=>c.K>S&&c.bid>=0);if(!u.length)return null;const tgt=nearest(u,c=>c.K,H);let rec;
 if(Math.abs(tgt.delta)>=0.15&&liquid(tgt))rec=tgt;else rec=nearest(u,c=>c.delta,0.30);
 if(rec.delta>0.30){const ok=u.filter(c=>c.delta<=0.30&&liquid(c)).sort((a,b)=>a.K-b.K)[0];if(ok)rec=ok;}return{c:rec};}
function pickPutExpiry(list,S,L,t25){const d=list.filter(c=>c.K<S&&c.bid>=0);if(!d.length)return null;const tK=Math.max(t25,L),tgt=nearest(d,c=>c.K,tK);let rec;
 if(yr(tgt,tgt.K)>=12&&liquid(tgt))rec=tgt;else rec=nearest(d,c=>c.delta,0.25);return{c:rec};}
function pickRow(side,byExp,S,ref){const out=[];for(const [exp,list] of Object.entries(byExp)){if(!list.length||!inWin(list[0],false))continue;const p=side==='C'?pickCallExpiry(list,S,ref):pickPutExpiry(list,S,ref.L,ref.t25);if(p)out.push({...p,exp,y:yr(p.c,side==='C'?S:p.c.K),liq:liquid(p.c)});}
 const liqs=out.filter(r=>r.liq),pool_=liqs.length?liqs:out;return best(pool_,r=>r.y);}
const pickInc=(byExp,S)=>{const all=[];for(const l of Object.values(byExp))for(const c of l)if(inWin(c,true)&&c.K>=1.15*S&&c.delta<=0.12&&c.K<230&&liquid(c))all.push(c);return best(all,c=>yr(c,S));};
const pickTrim=byExp=>{const all=[];for(const l of Object.values(byExp))for(const c of l)if(inWin(c,true)&&c.K>=230&&liquid(c))all.push(c);return best(all,c=>pm(c));};
const mkBy=(R_,s,side)=>{const o={};for(const [e,v] of Object.entries(R_.full[s]||{}))o[e]=v.rows.map(r=>side==='C'?{exp:e,days:v.days,K:r.K,bid:r.cb,ask:r.ca,delta:r.cd,oi:r.coi}:{exp:e,days:v.days,K:r.K,bid:r.pb,ask:r.pa,delta:r.pd,oi:r.poi}).filter(c=>isFinite(c.bid)&&isFinite(c.ask)&&isFinite(c.delta));return o;};
const lab=iso=>MON[+iso.slice(5,7)-1]+' '+(+iso.slice(8,10));
const rowTxt=(R_,s,c,side,exp)=>{const q=R_.q[s],S=+q.lastPrice,m=pm(c),tied=side==='C'?S:c.K,prem=m*100,cdr=tied*100*0.05*c.days/365,sp=side==='C'?(c.K+m):(c.K-m),spr=(c.ask-c.bid)/m*100;
 return [s,lab(exp),c.K,side,q.lastPrice,(+q.pctChgToday).toFixed(4),c.bid,c.ask,m,Math.round(prem),(c.delta*100).toFixed(3),(m/tied*100).toFixed(2),Math.round(cdr),Math.round(prem-cdr),sp.toFixed(2),((sp/S-1)*100).toFixed(1),c.days,c.oi,spr.toFixed(1),(m/tied*365/c.days*100).toFixed(1),(prem/cdr).toFixed(1)].join('|');};
window.__rows=(tag,hl)=>{const R_=window.__R[tag],H={};for(const it of hl.split(';').filter(Boolean)){const [s,h,l,t]=it.split(':');H[s]={H:+h,L:+l,t25:+t};}
 const out=[],push=(s,c,side)=>{if(c)out.push(rowTxt(R_,s,c.c||c,side,(c.c||c).exp));};
 const cc=s=>{const by=mkBy(R_,s,'C'),p=pickRow('C',by,+R_.q[s].lastPrice,H[s].H);if(p)out.push(rowTxt(R_,s,p.c,'C',p.exp));};
 const aw=(s,exp,K)=>{const v=(R_.full[s]||{})[exp];const r=v&&v.rows.find(x=>x.K===K);if(r)out.push(rowTxt(R_,s,{exp,days:v.days,K,bid:r.cb,ask:r.ca,delta:r.cd,oi:r.coi},'C',exp));};
 cc('GOOGL');cc('AMAT');
 {const by=mkBy(R_,'NVDA','C'),S=+R_.q.NVDA.lastPrice,a=pickInc(by,S),b=pickTrim(by);if(a)out.push(rowTxt(R_,'NVDA',a,'C',a.exp));if(b)out.push(rowTxt(R_,'NVDA',b,'C',b.exp));}
 cc('AAPL');cc('MSFT');cc('AMZN');cc('AVGO');cc('COST');cc('SPY');aw('AAPL','2027-01-15',370);aw('AAPL','2027-02-19',380);
 for(const s of 'SPCX TSLA PLTR SNDK NVDA VRT CRWD ORCL META INTC ANT TSM QCOM MU LLY F CEG ETN GE VOO MOD GD NOC LMT RTX LHX'.split(' ')){const by=mkBy(R_,s,'P'),p=pickRow('P',by,+R_.q[s].lastPrice,H[s]);if(p)out.push(rowTxt(R_,s,p.c,'P',p.exp));}
 R_.rows=out.join('\n');return out.length;};
// ---- rolls: opts = "SYM:T:exp:K:qty;..." (acct fixed 'Rollover IRA')
window.__rolls=async(tag,opts)=>{const R_=window.__R[tag],out=[],today=new Date().toISOString().slice(0,10);
 for(const it of opts.split(';').filter(Boolean)){const [s,t,exp,K,qty]=it.split(':'),Kn=+K,call=t==='C';
  const ch=async e=>{const rows=(await chain(s,e)).map(r=>({K:+r.strike,b:+(call?r.callBid:r.putBid),a:+(call?r.callAsk:r.putAsk),d:Math.abs(+(call?r.callDelta:r.putDelta)),oi:F(call?r.callOpenInterest:r.putOpenInterest),days:r.expirationData.daysToExpiration}));return rows;};
  const cur=(await ch(exp)).find(r=>r.K===Kn);if(!cur){out.push(`${s}|${t}|${exp}|${K}|${qty}|Rollover IRA|?|?|?|?|?|even none|deb none|near none`);continue;}
  const cm=(cur.b+cur.a)/2,later=[];
  for(const e of EX.concat(['2027-02-26','2027-03-12']).filter(e=>e>exp)){const rows=await ch(e);if(!rows.length)continue;const d=rows[0].days;if(d>60)continue;later.push({e,d,rows});}
  const net=n=>Math.round((n.b+n.a-cur.b-cur.a)*500)/1000;
  const cand=(e,minNet)=>{const L=later.find(x=>x.e===e);const ok=L.rows.filter(r=>(call?r.K>=Kn:r.K<=Kn)&&r.b>0&&r.oi>=100&&(r.a-r.b)/((r.a+r.b)/2)<=0.15&&net(r)>=minNet-1e-9);if(!ok.length)return null;const p=call?ok.reduce((x,y)=>y.K>x.K?y:x):ok.reduce((x,y)=>y.K<x.K?y:x);return {e,p,days:L.d};};
  const fmt=(lbl,c)=>c?`${lbl} ${c.e},${c.p.K},${c.p.b},${c.p.a},${c.p.d.toFixed(5)},${c.days},${net(c.p).toFixed(3)}`:`${lbl} none`;
  const pickAny=minNet=>{let best=null;for(const L of later){const c=cand(L.e,minNet);if(!c)continue;if(!best||(call?c.p.K>best.p.K:c.p.K<best.p.K)||(c.p.K===best.p.K&&c.days<best.days))best=c;}return best;};
  const near=()=>{for(const L of later.sort((x,y)=>x.d-y.d)){const c=cand(L.e,-0.5);if(c)return c;}return null;};
  out.push([s,t,exp,K,qty,'Rollover IRA',cur.b,cur.a,cur.d.toFixed(5),cur.oi,cur.days,fmt('even',pickAny(0)),fmt('deb',pickAny(-1)),fmt('near',near())].join('|'));}
 R_.rolls=out.join('\n');return out.length;};
window.__txt=(tag,key)=>{const t=window.__R[tag][key]||'';document.body.innerHTML='';const p=document.createElement('pre');p.textContent=t;document.body.appendChild(p);return key+' '+t.length;};
return 'loaded';})();
