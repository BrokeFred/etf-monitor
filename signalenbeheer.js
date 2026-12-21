/* Market Monitor - Signalenbeheer v1. Werkt met bestaande index.html. */
(() => {
  'use strict';
  const KEY = 'market-monitor-regels-v1';
  const FUND_KEY = 'market-monitor-fondsen-v1';
  const PERIODS = [2, 5, 10, 20];
  const INDICATORS = {
    slope: 'Slope (% per waarneming)',
    momentum: 'Momentum (%)',
    slope_verandering: 'Slope-verandering (procentpunt)',
    momentum_verandering: 'Momentumverandering (procentpunt)',
    koersverandering_slotkoers: 'Koersverandering sinds slotkoers (%)'
  };
  const $ = id => document.getElementById(id);
  const nav = document.querySelector('nav.tabs');
  const main = document.querySelector('main.wrap');
  if (!nav || !main || !$('dashboard') || !$('fondsen')) return;

  const css = document.createElement('style');
  css.textContent = `
    #signalen .sb-line{display:grid;grid-template-columns:1.4fr 1.7fr .7fr .65fr 1fr auto;gap:9px;align-items:end;margin:10px 0}
    #signalen .sb-rule{border:1px solid #dbe3ee;border-radius:11px;padding:15px;margin:12px 0;background:#f8faff}
    #signalen .sb-head{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
    #signalen .sb-head h3{margin:0;font-size:1.05rem}
    #signalen .sb-result{margin-top:9px;font-weight:650}
    #signalen .sb-ok{color:#176339}#signalen .sb-no{color:#9b3333}#signalen .sb-unknown{color:#765c18}
    #signalen .sb-inline{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
    #signalen .sb-inline select{width:auto;min-width:100px}
    #signalen .sb-line button{white-space:nowrap}
    @media(max-width:900px){#signalen .sb-line{grid-template-columns:repeat(2,minmax(0,1fr))}#signalen .sb-line>div:first-child{grid-column:1/-1}}
    @media(max-width:450px){#signalen .sb-line{grid-template-columns:1fr}#signalen .sb-line>div:first-child{grid-column:auto}}
  `;
  document.head.append(css);

  const tab = document.createElement('button');
  tab.type = 'button'; tab.className = 'tab'; tab.dataset.tab = 'signalen'; tab.textContent = 'Signalenbeheer';
  nav.append(tab);
  const section = document.createElement('section');
  section.id = 'signalen'; section.className = 'hidden';
  section.innerHTML = `
    <div class="card">
      <h2>Signaalregels</h2>
      <p class="muted">Combineer voorwaarden van verschillende instrumenten. De uitkomst wordt berekend uit de laatst gepubliceerde dagkoersen.</p>
      <div id="sb-rules"></div>
      <button type="button" class="primary" id="sb-add-rule">+ Nieuwe regel</button>
    </div>
    <div class="card">
      <h2>Regels bewaren</h2>
      <p class="notice">Regels worden voorlopig alleen in deze browser opgeslagen. Er worden <strong>nog geen Telegram-berichten</strong> verzonden en GitHub Actions gebruikt deze regels nog niet.</p>
      <div class="actions">
        <button type="button" id="sb-export">Download regels.json</button>
        <button type="button" id="sb-import">Importeer regels.json</button>
        <input class="hidden" type="file" id="sb-file" accept=".json,application/json">
        <button type="button" id="sb-check">Controleer signalen</button>
      </div>
      <p id="sb-status" class="muted" role="status" aria-live="polite"></p>
    </div>`;
  main.append(section);

  let rules = [];
  let prices = null;
  let funds = [];
  let results = {};
  function status(text) { $('sb-status').textContent = text; }
  function readFunds() {
    let local = [];
    try { local = JSON.parse(localStorage.getItem(FUND_KEY) || '[]'); } catch (_) {}
    if (!Array.isArray(local)) local = [];
    const published = Array.isArray(prices?.fondsen) ? prices.fondsen : [];
    const merged = new Map();
    for (const f of [...published, ...local]) {
      if (f && typeof f.ticker === 'string' && typeof f.naam === 'string') merged.set(f.ticker, {naam:f.naam,ticker:f.ticker});
    }
    funds = [...merged.values()].slice(0,20);
  }
  function checkRules(data) {
    if (!Array.isArray(data) || data.length > 100) throw Error('Maximaal 100 regels toegestaan.');
    return data.map((r, i) => {
      if (!r || typeof r !== 'object' || !Array.isArray(r.conditions) || r.conditions.length < 1 || r.conditions.length > 10) throw Error('Regel ' + (i+1) + ' heeft 1 tot 10 voorwaarden nodig.');
      const name = String(r.name || '').trim().slice(0,100);
      if (!name) throw Error('Een regelnaam ontbreekt.');
      if (!['EN','OF'].includes(r.logic)) throw Error('Ongeldige EN/OF-keuze.');
      const conditions = r.conditions.map(c => {
        const ticker = String(c.ticker || '').trim();
        const indicator = String(c.indicator || '');
        const period = Number(c.period);
        const operator = String(c.operator || '');
        const threshold = Number(c.threshold);
        if (!ticker || !Object.hasOwn(INDICATORS, indicator) || !PERIODS.includes(period) || !['>','<','>=','<='].includes(operator) || !Number.isFinite(threshold) || c.threshold === '' || c.threshold === null) throw Error('Ongeldige voorwaarde in ' + name);
        return {ticker,indicator,period,operator,threshold};
      });
      return {id: String(r.id || ('regel-'+i)).slice(0,100), name, logic:r.logic, conditions};
    });
  }
  function save() { try { localStorage.setItem(KEY, JSON.stringify(rules)); status('Regels lokaal opgeslagen.'); } catch(e) { status('Lokaal opslaan mislukt: ' + e.message); } }
  function opt(select, value, label) { const o=document.createElement('option'); o.value=String(value); o.textContent=label; select.append(o); }
  function field(labelText, choices, current, onChange) {
    const wrap=document.createElement('div'), label=document.createElement('label'), sel=document.createElement('select');
    label.textContent=labelText;
    for (const [value,text] of choices) opt(sel,value,text);
    if (choices.some(([v]) => String(v) === String(current))) sel.value=String(current);
    sel.addEventListener('change',()=>onChange(sel.value));
    wrap.append(label,sel); return wrap;
  }
  function evaluate(rule) {
    const rows = rule.conditions.map(c => {
        const f = prices?.fondsen?.find(x => x.ticker === c.ticker);

        let v;

        if (c.indicator === 'koersverandering_slotkoers') {
            // Gebruik de laatste intraday-koers en de vorige dagkoers
            const intraday = f?.intraday;
            const dagkoersen = f?.koersen;
            const datums = f?.datums;

            if (intraday && Array.isArray(dagkoersen) &&
                Array.isArray(datums) && dagkoersen.length === datums.length) {

                const laatsteDatum = intraday.tijd.slice(0, 10);
                let vorigeSlotkoers = null;

                for (let i = datums.length - 1; i >= 0; i--) {
                    if (datums[i] < laatsteDatum) {
                        vorigeSlotkoers = dagkoersen[i];
                        break;
                    }
                }

                if (vorigeSlotkoers > 0) {
                    v = (intraday.koers / vorigeSlotkoers - 1) * 100;
                }
            }
        } else {
            // Bestaande indicatoren
            v = f?.indicatoren?.[String(c.period)]?.[c.indicator];
        }

        if (typeof v !== 'number' || !Number.isFinite(v)) {
            return {known: false};
        }

        const ok =
            c.operator === '>'  ? v > c.threshold :
            c.operator === '<'  ? v < c.threshold :
            c.operator === '>=' ? v >= c.threshold :
                                 v <= c.threshold;

        return {known: true, ok, value: v};
    });

    // Driewaardige logica
    const yes = rule.logic === 'EN'
        ? rows.every(r => r.known && r.ok)
        : rows.some(r => r.known && r.ok);

    const no = rule.logic === 'EN'
        ? rows.some(r => r.known && !r.ok)
        : rows.every(r => r.known && !r.ok);

    return {
        state: yes ? 'SIGNAAL' : no ? 'Geen signaal' : 'Onbekend',
        rows
    };
  }
  function render() {
    readFunds(); const box=$('sb-rules'); box.replaceChildren();
    if (!rules.length) {const p=document.createElement('p');p.className='muted';p.textContent='Nog geen regels. Klik op Nieuwe regel.';box.append(p);}
    rules.forEach((r,ri) => {
      const card=document.createElement('div');card.className='sb-rule';
      const head=document.createElement('div');head.className='sb-head';
      const title=document.createElement('input');title.setAttribute('aria-label','Naam van signaalregel');title.maxLength=100;title.value=r.name;
      title.style.maxWidth='420px';title.addEventListener('change',()=>{r.name=title.value.trim()||r.name;save();});
      const remove=document.createElement('button');remove.type='button';remove.className='danger';remove.textContent='Regel verwijderen';remove.addEventListener('click',()=>{if(confirm('Deze signaalregel verwijderen?')){rules.splice(ri,1);save();render();}});
      head.append(title,remove);card.append(head);
      const logic=field('Combineer voorwaarden', [['EN','EN: alles moet kloppen'],['OF','OF: één is genoeg']],r.logic,v=>{r.logic=v;save();render();});
      logic.style.marginTop='12px';card.append(logic);
      r.conditions.forEach((c,ci)=>{
        const line=document.createElement('div');line.className='sb-line';
        const available=funds.map(f=>[f.ticker,f.naam+' ('+f.ticker+')']);
        if (!available.some(x=>x[0]===c.ticker)) available.unshift([c.ticker,c.ticker+' (niet in fondsenlijst)']);
        line.append(
          field('Instrument',available,c.ticker,v=>{c.ticker=v;save();render();}),
          field('Indicator',Object.entries(INDICATORS),c.indicator,v=>{c.indicator=v;save();render();}),
          field('Periode',PERIODS.map(x=>[x,String(x)]),c.period,v=>{c.period=Number(v);save();render();}),
          field('Vergelijk',[['>','>'],['<','<'],['>=','≥'],['<=','≤']],c.operator,v=>{c.operator=v;save();render();})
        );
        const numWrap=document.createElement('div'),label=document.createElement('label'),num=document.createElement('input');
        label.textContent='Drempel';num.type='number';num.step='any';num.value=String(c.threshold);
        num.addEventListener('change',()=>{if(num.value.trim()===''||!Number.isFinite(Number(num.value))){status('Vul een geldige drempel in.');num.value=String(c.threshold);return;}c.threshold=Number(num.value);save();render();});
        numWrap.append(label,num);line.append(numWrap);
        const del=document.createElement('button');del.type='button';del.className='danger';del.textContent='×';del.setAttribute('aria-label','Voorwaarde verwijderen');del.disabled=r.conditions.length===1;
        del.addEventListener('click',()=>{r.conditions.splice(ci,1);save();render();});line.append(del);card.append(line);
      });
      const add=document.createElement('button');add.type='button';add.textContent='+ Voorwaarde';add.disabled=r.conditions.length>=10;
      add.addEventListener('click',()=>{r.conditions.push({ticker:funds[0]?.ticker||'GC=F',indicator:'momentum',period:5,operator:'>',threshold:0});save();render();});card.append(add);
      const result=evaluate(r);const p=document.createElement('p');p.className='sb-result '+(result.state==='SIGNAAL'?'sb-ok':result.state==='Geen signaal'?'sb-no':'sb-unknown');
      p.textContent='Huidige uitkomst: '+result.state;card.append(p);
      const details=document.createElement('p');details.className='muted small';
      details.textContent=result.rows.map((x,i)=>`${r.conditions[i].ticker}: ${x.known?x.value.toFixed(3):'geen data'} ${r.conditions[i].operator} ${r.conditions[i].threshold}`).join(' | ');
      card.append(details);box.append(card);
    });
  }
  async function refresh() {
    try {
      const response=await fetch('data.json',{cache:'no-store'});
      if(!response.ok)throw Error('data.json niet beschikbaar');
      const data=await response.json();
      if(!Array.isArray(data.fondsen))throw Error('Onverwacht dataformaat');
      prices=data;render();status('Signalen gecontroleerd met gepubliceerde koersgegevens.');
    } catch(e) {prices=null;render();status('Geen actuele signaalcontrole mogelijk: '+e.message);}
  }
  tab.addEventListener('click',()=>{
    document.querySelectorAll('nav.tabs .tab').forEach(x=>x.classList.toggle('active',x===tab));
    $('dashboard').classList.add('hidden');$('fondsen').classList.add('hidden');section.classList.remove('hidden');refresh();
  });
  nav.querySelectorAll('.tab:not([data-tab="signalen"])').forEach(b=>b.addEventListener('click',()=>{section.classList.add('hidden');tab.classList.remove('active');}));
  $('sb-add-rule').addEventListener('click',()=>{
    if(rules.length>=100){status('Maximaal 100 regels.');return;}
    rules.push({id:'regel-'+Date.now()+'-'+Math.random().toString(36).slice(2,7),name:'Nieuwe regel',logic:'EN',conditions:[{ticker:funds[0]?.ticker||'GC=F',indicator:'slope',period:5,operator:'>',threshold:0}]});save();render();
  });
  $('sb-export').addEventListener('click',()=>{
    const blob=new Blob([JSON.stringify(rules,null,2)+'\n'],{type:'application/json'});
    const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='regels.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
    status('regels.json gedownload.');
  });
  $('sb-import').addEventListener('click',()=>$('sb-file').click());
  $('sb-file').addEventListener('change',async e=>{
    const file=e.target.files?.[0];if(!file)return;
    try{const imported=checkRules(JSON.parse(await file.text()));rules=imported;save();render();status(imported.length+' regels geïmporteerd.');}
    catch(err){status('Import mislukt: '+err.message);}e.target.value='';
  });
  $('sb-check').addEventListener('click',refresh);
  try{rules=checkRules(JSON.parse(localStorage.getItem(KEY)||'[]'));}catch(e){rules=[];status('Opgeslagen regels ongeldig: '+e.message);}
  render();
})();
