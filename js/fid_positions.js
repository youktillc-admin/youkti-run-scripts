// Fidelity Positions page -> compact positions JSON (own accounts only, account NAMES only, no account numbers).
// Run in the Chrome tab on https://digital.fidelity.com/ftgw/digital/portfolio/positions after it has loaded (~8 s).
// Result: window.__positions (object) and window.__posTxt (compact JSON, one lot per line). Call window.__posShow() to put it in a <pre> for get_page_text.
(()=>{
const OWN=['Joint WROS','Rollover IRA','ROTH IRA - Ajay','HSA - Ajay'];
const num=s=>{s=(s||'').replace(/[,$+]/g,'').trim();if(s===''||s==='--')return null;const v=parseFloat(s);return isNaN(v)?null:v};
const rows=[...document.querySelectorAll('[role=row]')];
const data=rows.filter(r=>r.children.length===12).slice(1); // drop the column-header row
const side=rows.filter(r=>r.children.length!==12).slice(1); // drop the "Symbol" header row; side[i] pairs with data[i]
const items=[];let acct=null,accts=[];
side.forEach((r,i)=>{
  const t=(r.innerText||'').trim();
  if(!t||/^Grand total/.test(t)&&items.stop)return;
  if(t.startsWith('Account:')){const nm=t.replace(/^Account:\s*/,'').split('\n')[0].replace(/\s*[XZ]?\d{8,}.*$/,'').replace(/(X|Z)?\d{8,}$/,'').trim();acct={name:nm,n:accts.length};accts.push(acct);return}
  if(/^Grand total/.test(t)){items.stop=1;return}
  if(items.stop||!data[i])return;
  items.push({acct,t,c:[...data[i].children].map(x=>(x.innerText||'').replace(/\s+/g,' ').trim())});
});
const tot={};
items.forEach(it=>{if(/^Account total/.test(it.t))tot[it.acct.n]=num(it.c[6])});
// name the two "Rollover IRA" accounts: larger value = main, smaller = (second)
const ri=accts.filter(a=>a.name==='Rollover IRA');
if(ri.length===2){const big=tot[ri[0].n]>=tot[ri[1].n]?ri[0]:ri[1];ri.forEach(a=>a.label=a===big?'Rollover IRA':'Rollover IRA (second)')}
accts.forEach(a=>{if(!a.label)a.label=OWN.find(o=>a.name.startsWith(o))||a.name});
const stocks=[],options=[],cash={};
for(const it of items){
  const a=it.acct;if(!a||!OWN.some(o=>a.name.startsWith(o)))continue;
  const L=it.t.split('\n').map(s=>s.trim()).filter(Boolean),c=it.c;
  if(/^Account total/.test(it.t))continue;
  if(/^Cash/.test(L[0])){const v=num(c[6]);if(v!==null)cash[a.label]=v;continue}
  const m=L[0].match(/^([A-Z.]+) (\d+(?:\.\d+)?) (Call|Put)$/);
  if(m){const d=new Date(L[1]+' 12:00');const e=isNaN(d)?L[1]:d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
    options.push({acct:a.label,sym:m[1],type:m[3][0],qty:Math.abs(num(c[8])),exp:e,strike:parseFloat(m[2])});continue}
  const sym=L[0];if(!/^[A-Z.]{1,6}$/.test(sym)||L.some(s=>/Not Priced Today/.test(s)))continue; // skip CUSIPs, funds, T-bills
  const sh=num(c[8]),avg=num(c[9]),cost=num(c[10]);if(sh===null)continue;
  const x={acct:a.label,sym,shares:sh,avg,cost};if(a.label==='Rollover IRA (second)')x.swing=true;stocks.push(x);
}
window.__positions={stocks,options,cash};
window.__posTxt='{"stocks":[\n'+stocks.map(x=>JSON.stringify(x)).join(',\n')+'],\n"options":[\n'+options.map(x=>JSON.stringify(x)).join(',\n')+'],\n"cash":'+JSON.stringify(cash)+'}';
window.__posShow=()=>{const p=document.createElement('pre');p.id='__pos';p.textContent=window.__posTxt;document.body.innerHTML='';document.body.appendChild(p);return window.__posTxt.length};
})();
