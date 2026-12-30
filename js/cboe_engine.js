// Combined Cboe checks engine (HIGH+LOW+BUY). Run in a built-in-browser tab on cboe.com.
// Load from the repo:  (0,eval)(await (await fetch('https://raw.githubusercontent.com/youktillc-admin/youkti-run-scripts/main/js/cboe_engine.js')).text())
// Then poll window.__CHK.done; then window.__cboeTxt() puts cboe.txt lines into a <pre id=o> (read with get_page_text).
window.__CHK = { done: false, res: (window.__CHK && window.__CHK.res) || {}, started: new Date().toISOString() };
window.__cboeTxt = () => { const b = x => [x.target, x.p90, x.d40, x.d50, x.lvl, x.under ? 1 : 0].join(',');
  const L = Object.entries(window.__CHK.res).map(([k, r]) => [k, r.S, r.qt, r.H, r.Hd, r.pbh, r.nh ? 1 : 0, r.hp30, r.hd40, r.hd50, r.hl, r.L, r.Ld, r.pal, r.nl ? 1 : 0, r.lp30, r.ld40, r.ld50, r.ll, r.lu ? 1 : 0, b(r.b25), b(r.b35), r.pc].join('|')).join('\n');
  const Lc = L.replace(/(^|[|,])beyond ~13 mo(?=[|,]|$)/gm, '$1b').replace(/(^|[|,])beyond ~13 mo(?=[|,]|$)/gm, '$1b'); document.body.innerHTML = ''; const p = document.createElement('pre'); p.id = 'o'; p.textContent = Lc; document.body.appendChild(p); return Lc.length; };
(async () => {
  const TK = window.__TK || 'AAPL AMAT AMZN AVGO BA C COST GOOGL LHX META MSFT NFLX NKE NVDA ORCL SPY VOO SNDK TSM ANT SPCX PLTR TSLA LLY MU QCOM INTC RTX LMT NOC GD CRWD GE F VRT MOD CEG ETN'.split(' ');
  const R = 0.04, MAXD = 400, LB = 730, API = 'https://cdn-api.cboe.com/api/global/delayed_quotes';
  const Q = { MSFT:.007, META:.003, NVDA:0, GOOGL:.003, AMAT:.008, AMZN:0, AAPL:.004, COST:.005, AVGO:.007, NFLX:0, ORCL:.012, LHX:.02, NKE:.03, DIS:.008, BA:0, C:.03, SPY:.012, VOO:.012, SPCX:0, RTX:.02, LMT:.027, NOC:.015, GD:.02, GE:.005, CRWD:0, LLY:.007, PLTR:0, QCOM:.02, F:.05, TSLA:0, TSM:.012, VRT:.001, MOD:0, CEG:.005, ETN:.011, INTC:0, SNDK:0, MU:.003, ANT:0 };
  const N = x => { const t = 1 / (1 + 0.2316419 * Math.abs(x)), d = 0.3989423 * Math.exp(-x * x / 2), p = d * t * (0.3193815 + t * (-0.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274)))); return x > 0 ? 1 - p : p; };
  const up = (S, H, s, T, r, q) => { if (S >= H) return 1; if (!(s > 0) || !(T > 0)) return 0; const b = Math.log(H / S), nu = r - q - s * s / 2, sT = s * Math.sqrt(T); return N((-b + nu * T) / sT) + Math.exp(2 * nu * b / (s * s)) * N((-b - nu * T) / sT); };
  const dn = (S, L, s, T, r, q) => { if (S <= L) return 1; if (!(s > 0) || !(T > 0)) return 0; const b = Math.log(L / S), nu = r - q - s * s / 2, sT = s * Math.sqrt(T); return N((b - nu * T) / sT) + Math.exp(2 * nu * b / (s * s)) * N((b + nu * T) / sT); };
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const getJson = async (url, tries = 4) => { for (let i = 1; ; i++) { try { const r = await fetch(url); if (!r.ok) throw new Error('HTTP ' + r.status); return await r.json(); } catch (e) { if (i >= tries) throw new Error(e.message + ' (' + url.split('/').slice(-2).join('/') + ')'); await sleep(4000 * i); } } };
  const r2 = x => Math.round(x * 100) / 100, pct = x => Math.round(x * 1000) / 10;
  const expD = s => new Date(Date.UTC(2000 + +s.slice(0, 2), +s.slice(2, 4) - 1, +s.slice(4, 6), 20));
  const near = (rs, h) => rs.reduce((b, x) => (!b || Math.abs(x.days - h) < Math.abs(b.days - h)) ? x : b, null);
  const lvl = p => p >= 50 ? 'ALERT-50' : p >= 40 ? 'ALERT-40' : 'none';
  const interp = (good, X) => { let lo = null, hi = null; for (const o of good) { if (o.K <= X) lo = o; if (o.K >= X && !hi) hi = o; } if (lo && hi && hi.K !== lo.K) { const w = (X - lo.K) / (hi.K - lo.K); return { iv: lo.iv + w * (hi.iv - lo.iv), under: false }; } const o = hi || lo; return { iv: o.iv, under: !lo && !!hi && X < hi.K }; };
  for (const tk of TK) {
    try {
      await sleep(1500);
      const oj = await getJson(`${API}/options/${tk}.json?_=${Date.now()}`), hj = await getJson(`${API}/charts/historical/${tk}.json`);
      const d = oj.data, S = d.current_price, now = new Date(), cutoff = new Date(now.getTime() - LB * 864e5).toISOString().slice(0, 10);
      let H = 0, Hd = null, L = Infinity, Ld = null; const all = hj.data, skipped = [];
      for (let i = 0; i < all.length; i++) { const b = all[i]; if (b.date < cutoff) continue; const p = all[i - 1], n = all[i + 1];
        const off = (v, x) => x && Math.abs(v / x.close - 1) > 0.35;
        if (off(b.high, p) && (off(b.high, n) || !n)) { skipped.push(b.date); continue; }
        if (b.high > H) { H = b.high; Hd = b.date; }
        if (!(off(b.low, p) && (off(b.low, n) || !n)) && b.low > 0 && b.low < L) { L = b.low; Ld = b.date; } }
      if (!d.options || !d.options.length) throw new Error('no listed options');
      const today = now.toLocaleDateString('en-CA', { timeZone: 'America/New_York' }) + ' (today)';
      if (d.high > H) { H = d.high; Hd = today; } if (d.low > 0 && d.low < L) { L = d.low; Ld = today; }
      const T25 = r2(S * .75), T35 = r2(S * .65);
      const byExp = {}; for (const o of d.options) { const m = o.option.match(/^([A-Z]+)(\d{6})([CP])(\d{8})$/); if (!m) continue; (byExp[m[2]] ||= { C: [], P: [] })[m[3]].push({ K: +m[4] / 1000, ...o }); }
      const hi = [], lo = [], b25 = [], b35 = []; let cv = 0, pv = 0; const q = Q[tk] ?? 0;
      for (const e of Object.keys(byExp).sort()) {
        const exp = expD(e), T = (exp - now) / (365 * 864e5), days = (exp - now) / 864e5; if (days <= 0.05 || days > MAXD) continue;
        const { C, P } = byExp[e], sum = (a, f) => a.reduce((s, o) => s + (o[f] || 0), 0);
        cv += sum(C, 'volume'); pv += sum(P, 'volume');
        const gc = C.filter(o => o.iv > 0 && o.bid > 0 && o.ask > 0).sort((a, b) => a.K - b.K), gp = P.filter(o => o.iv > 0 && o.bid > 0 && o.ask > 0).sort((a, b) => a.K - b.K);
        const dd = Math.round(days), ex = exp.toISOString().slice(0, 10);
        if (gc.length) { const x = interp(gc, H); hi.push({ days: dd, expiry: ex, p_touch: pct(up(S, H, x.iv, T, R, q)) }); }
        if (gp.length) { const x = interp(gp, L); lo.push({ days: dd, expiry: ex, p_touch: pct(dn(S, L, x.iv, T, R, q)), under: x.under });
          const a = interp(gp, T25), c = interp(gp, T35);
          b25.push({ days: dd, expiry: ex, p_touch: pct(dn(S, T25, a.iv, T, R, q)), under: a.under }); b35.push({ days: dd, expiry: ex, p_touch: pct(dn(S, T35, c.iv, T, R, q)), under: c.under }); }
      }
      for (const r of b35) { const m = b25.find(x => x.expiry === r.expiry); if (m && r.p_touch > m.p_touch) r.p_touch = m.p_touch; }
      const cross = (rs, thr, start) => { let pd = 0, pp0 = start, rm = 0; for (const r of rs) { const pp = Math.max(rm, r.p_touch); rm = pp; if (pp >= thr) { const w = (thr - pp0) / ((pp - pp0) || 1); const x = pd + Math.max(0, Math.min(1, w)) * (r.days - pd); return new Date(now.getTime() + x * 864e5).toISOString().slice(0, 10); } pd = r.days; pp0 = pp; } return 'beyond ~13 mo'; };
      const n30h = near(hi, 30), n30l = near(lo, 30), n90a = near(b25, 90), n90b = near(b35, 90);
      const bo = (rs, n90, T) => ({ target: T, p90: n90?.p_touch ?? null, d40: cross(rs, 40, 0), d50: cross(rs, 50, 0), lvl: n90 ? lvl(n90.p_touch) : 'n/a', under: rs.some(r => r.under) });
      window.__CHK.res[tk] = { S, qt: d.last_trade_time, H, Hd, pbh: pct((H - S) / H), nh: S >= H, hp30: n30h?.p_touch ?? null, hd40: cross(hi, 40, S >= H ? 100 : 0), hd50: cross(hi, 50, S >= H ? 100 : 0), hl: n30h ? lvl(n30h.p_touch) : 'n/a',
        L, Ld, pal: pct((S - L) / L), nl: S <= L, lp30: n30l?.p_touch ?? null, ld40: cross(lo, 40, S <= L ? 100 : 0), ld50: cross(lo, 50, S <= L ? 100 : 0), ll: n30l ? lvl(n30l.p_touch) : 'n/a', lu: lo.some(r => r.under),
        b25: bo(b25, n90a, T25), b35: bo(b35, n90b, T35), pc: cv ? r2(pv / cv) : null, skipped };
    } catch (err) { window.__CHK.res[tk] = { error: String(err) }; }
  }
  window.__CHK.done = true;
})();
'started';
