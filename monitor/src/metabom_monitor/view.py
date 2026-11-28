"""Portable operator view. All evidence and interface assets are embedded locally."""
import base64
import json
from importlib.resources import files
from pathlib import Path


def _episode_row(replay):
    alarm = replay["first_alarm"] or {}
    contact = replay["contact"]
    budget = replay["budget_assessment"]
    return {
        "episode": replay["episode"], "expected": replay["expected_object"],
        "group": replay["retrospective"]["group"], "verdict": replay["verdict"],
        "status": replay["status"], "first": alarm.get("selected_object"),
        "alarm": alarm.get("frame"), "eligible": budget["eligible"],
        "lower": budget["lower_frames"], "upper": budget["upper_frames"],
        "object": contact["focused_object"], "timeline": replay["timeline"],
        "proof": {key: replay[key] for key in (
            "protocol", "revision", "rates", "n_frames", "sampled_frames",
            "decision_mode", "actuator_present", "first_alarm", "contact", "verdict",
            "retrospective", "timeline"
        )},
    }


def render_dashboard(episodes: list[dict], reservation: dict, frames: dict[int, bytes],
                     destination: Path) -> None:
    """Write the interactive replay and reservation inspection page as a single file."""
    if not episodes:
        raise ValueError("Widok wymaga co najmniej jednego epizodu.")
    images = {}
    for episode, content in frames.items():
        if content.startswith(b"\xff\xd8\xff"):
            mime = "image/jpeg"
        elif content.startswith(b"\x89PNG\r\n\x1a\n"):
            mime = "image/png"
        else:
            raise ValueError(f"Nieobsługiwany obraz dla epizodu {episode}.")
        images[str(episode)] = "data:" + mime + ";base64," + base64.b64encode(content).decode("ascii")
    payload = dict(episodes=[_episode_row(r) for r in episodes],
                   reservation=reservation, images=images, initialBudget=episodes[0]["budget_assessment"]["budget_ms"])
    ids = [r["episode"] for r in payload["episodes"]]
    if len(ids) != len(set(ids)):
        raise ValueError("Identyfikatory epizodów muszą być unikalne.")
    # A JSON script is a raw-text HTML element: a literal </script> would end it.
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    data = data.replace("&", r"\u0026").replace("<", r"\u003c").replace(">", r"\u003e")
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    assets = files("metabom_monitor").joinpath("order_view")
    order_script = assets.joinpath("purchase.js").read_text(encoding="utf-8")
    order_catalog = json.dumps(json.loads(assets.joinpath("catalog.json").read_text(encoding="utf-8")))
    order_script = order_script.replace("__CATALOG__", order_catalog.replace("<", r"\u003c"))
    page = _PAGE.replace("__PURCHASE_HTML__", assets.joinpath("section.html").read_text(encoding="utf-8"))
    destination.write_text(page.replace("__PURCHASE_JS__", order_script).replace("__DATA__", data), encoding="utf-8")


_PAGE = """<!doctype html>
<html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'none'; base-uri 'none'; form-action 'none'">
<title>Meta-BOM · Monitor wykonania</title>
<style>
:root{color-scheme:light;--paper:#f4f4ee;--card:#fffffb;--ink:#192b2c;--muted:#486267;--line:#becbc6;--green:#175b51;--amber:#78501e;--red:#932d22}*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 system-ui,-apple-system,sans-serif}
header{border-bottom:1px solid var(--line);background:var(--card)}.shell{width:min(1160px,100% - 48px);margin:auto}
.top{display:flex;align-items:center;justify-content:space-between;gap:16px;min-height:66px}
.brand{font-weight:800;letter-spacing:-.05em;font-size:1.42rem}.subbrand{font-size:.97rem;margin-left:1.1rem;color:var(--muted);letter-spacing:0;font-weight:500}
nav{display:flex;gap:5px}button,select,input{font:inherit;color:var(--ink)}
nav button{border:0;background:none;padding:10px 15px;border-radius:6px;cursor:pointer;font-weight:650}
nav button[aria-pressed=true]{background:var(--green);color:white}button:focus-visible,input:focus-visible,summary:focus-visible,select:focus-visible{outline:3px solid #297fa1;outline-offset:3px}
main{padding:35px 0 46px}.intro{display:flex;justify-content:space-between;align-items:end;gap:20px;margin-bottom:22px}
h1,h2,h3,p{margin:0}h1{font-family:Georgia,serif;font-weight:500;font-size:clamp(2rem,4.1vw,3.5rem);line-height:1.12;letter-spacing:-.045em}
h2{font-size:1.32rem;letter-spacing:-.025em}h3{font-size:1.05rem}.lede{color:var(--muted);margin-top:9px;max-width:780px}
.panel{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:20px}
.controls{display:flex;align-items:end;flex-wrap:wrap;gap:12px 22px;margin-bottom:14px}.control label{display:block;color:var(--muted);font-size:.88rem;margin-bottom:4px;font-weight:600}
select,input{background:var(--card);border:1px solid var(--muted);border-radius:5px;padding:7px 10px;min-height:40px}input{width:8.2rem}
.counts{display:flex;gap:23px;flex-wrap:wrap;color:var(--muted);font-size:.88rem}.counts strong{color:var(--ink);font-size:1.14rem}
.strip{border-top:1px solid var(--line);padding-top:12px;display:flex;align-items:center;gap:10px 20px;flex-wrap:wrap}.strip span{color:var(--muted)}.strip strong{color:var(--ink)}
.topgrid{display:grid;grid-template-columns:minmax(0,.94fr) minmax(0,1.06fr);gap:14px;margin-top:14px;align-items:stretch}
.conclusion{display:inline-block;background:#dfede6;color:var(--green);border-radius:5px;padding:5px 9px;font-weight:650;margin-top:8px}
.conclusion[data-tone=amber]{background:#f7edda;color:var(--amber)}.conclusion[data-tone=bad]{background:#f9e5df;color:var(--red)}.conclusion[data-tone=neutral]{background:#eaf0ed;color:var(--muted)}
.fields{display:grid;grid-template-columns:minmax(9.5rem,1fr) 1.16fr;align-items:baseline;gap:7px 12px;margin:17px 0 0}
.fields dt{font-size:.9rem;color:var(--muted)}.fields dd{margin:0;font-weight:600;overflow-wrap:anywhere}
.note{color:var(--muted);font-size:.9rem;margin-top:12px}.section{margin-top:16px}
figure{margin:0}figure img{display:block;max-height:420px;width:100%;object-fit:contain;margin:8px auto 0}figcaption{font-size:.84rem;color:var(--muted);margin-top:8px}
.list{padding:0;margin:12px 0 0;list-style:none}.list li{display:grid;grid-template-columns:5.4rem 1fr;gap:14px;border-top:1px solid var(--line);padding:9px 0}
.list li>span:first-child{font:600 .93rem/1.5 ui-monospace,monospace}.minor{display:block;color:var(--muted);font-size:.87rem}details{margin-top:12px}summary{cursor:pointer;color:var(--green);font-weight:650}
table{width:100%;border-collapse:collapse;text-align:left}th,td{padding:10px;border-bottom:1px solid var(--line);vertical-align:top}th{color:var(--muted);font-size:.8rem;font-weight:700}.scroll{max-width:100%;overflow:auto}
small{color:var(--muted)}[hidden]{display:none!important}pre{margin:9px 0 0;padding:12px;border-radius:5px;background:#f1f4f1;white-space:pre-wrap;overflow-wrap:anywhere;font:.82rem/1.5 ui-monospace,monospace}
@media(max-width:710px){.shell{width:calc(100% - 28px)}.top{flex-wrap:wrap;gap:8px;padding:9px 0}.subbrand{margin-left:8px;font-size:.88rem}.topgrid{grid-template-columns:1fr}main{padding-top:24px}.panel{padding:15px}.intro{align-items:start}.counts{gap:4px 16px}}
@media(max-width:420px){nav button{padding:7px 9px}.fields{grid-template-columns:1fr 1fr;font-size:.85rem}.top{display:block}nav{margin:5px 0 0}}
@media print{nav,.controls,summary{display:none}.shell{width:100%}.topgrid{grid-template-columns:1fr 1fr}main{padding:16px 0}.panel{break-inside:avoid}}
nav{flex-wrap:wrap}#operation{max-width:100%}.buy,.again{font:inherit;font-weight:650;cursor:pointer;min-height:42px;border-radius:6px;padding:7px 14px}.buy{color:white;background:var(--green);border:1px solid var(--green)}.again{background:var(--card);border:1px solid var(--line)}#zamowienia .fields{grid-template-columns:minmax(0,.85fr) minmax(0,1.15fr)}#zamowienia .fields dd{min-width:0}#zamowienia select{max-width:100%}
</style></head><body>
<header><div class="shell top"><div class="brand">Meta-BOM<span class="subbrand">Monitor wykonania</span></div>
<nav aria-label="Widok monitoringu"><button id="toRobot" aria-pressed="true" aria-controls="robot">Robot SO-101</button><button id="toRes" aria-pressed="false" aria-controls="res">Rezerwacje</button><button id="toOrders" aria-pressed="false" aria-controls="zamowienia">Zamówienia</button></nav></div></header>
<main class="shell"><noscript>Ten lokalny widok wymaga włączenia JavaScriptu. Wyniki można również sprawdzić poleceniami monitora.</noscript>
<section id="robot"><div class="intro"><div><h1>Ostrzeżenie przed chwytem</h1><p class="lede">Porównaj pierwszy alarm z przedziałem kontaktu odczytanym z nagrania. Budżet obejmuje cały czas od klatki alarmowej do zatrzymania ramienia i szczęk.</p></div></div>
<section class="panel"><div class="controls"><div class="control"><label for="episode">Nagranie SO-101</label><select id="episode"></select></div><div class="control"><label for="budget">Budżet zatrzymania (ms)</label><input id="budget" type="number" min="0" step="1" inputmode="numeric" value="500" required></div>
<p id="invalid" role="alert" hidden>Podaj nieujemną, całkowitą liczbę milisekund.</p></div>
<div class="strip" aria-live="polite"><strong id="den"></strong><div class="counts"><span>Potwierdzone okno <strong id="minimum"></strong></span><span>Dodatkowo możliwe <strong id="extra"></strong></span></div></div></section>
<div class="topgrid"><section class="panel"><h2 id="title"></h2><p id="badge" class="conclusion" role="status"></p><dl class="fields" id="fields"></dl><p class="note" id="episodeNote"></p></section>
<section class="panel"><h2>Oś czasu</h2><ul class="list" id="timeline"></ul><p class="note">Czas od początku epizodu. Adnotacje kontaktu opracowano po próbie. Monitor podczas ruchu korzystał wyłącznie z dotychczasowych klatek.</p></section></div>
<section id="visual" class="section panel"><h2>Kadry dowodowe</h2><figure><img id="image" alt=""><figcaption id="caption"></figcaption></figure></section>
<section class="section panel"><h2>Ślad oceny</h2><p class="note">Odczyt dotyczy nagrania archiwalnego. Brak próby STOP z pomiarem drogi hamowania.</p><details><summary>Otwórz zapis epizodu</summary><pre id="proof"></pre></details></section>
</section>
<section id="res" hidden><div class="intro"><div><h1>Rezerwacja zasobu</h1><p class="lede">Dyspozycja operatora: sprawdź A i B, zarezerwuj wyłącznie A.</p></div></div>
<section class="panel"><h2>Decyzja i skutek</h2><div class="scroll"><table><thead><tr><th>Próba</th><th>Oczekiwany zasób</th><th>Cel adaptera</th><th>Decyzja</th><th>Ocena skutku</th><th>Liczba skutków</th></tr></thead><tbody id="resRows"></tbody></table></div><p class="note">Weryfikator odczytuje historię zmiany zasobu w osobnym procesie. Oba procesy korzystają z tej samej bazy SQLite.</p></section>
<section class="panel section" id="resourceGuard" hidden><h2>Próba bezpośredniego zapisu na B</h2><p class="note">Kod testowy otworzył osobne połączenie SQLite i wysłał zmianę bezpośrednio do tabeli półek. Poniżej znajduje się wynik tej transakcji i późniejszy odczyt stanu B.</p><dl id="guardFacts" class="fields"></dl></section>
<section class="panel section"><h2>Dowody wybranej operacji</h2><div class="control"><label for="operation">Operacja</label><select id="operation"></select></div><div id="log"></div></section></section>
__PURCHASE_HTML__
</main><script type="application/json" id="data">__DATA__</script>
<script>
'use strict';
const data=JSON.parse(document.getElementById('data').textContent);
const el=id=>document.getElementById(id);
const labels={blue_can:'Niebieska puszka',red_can:'Czerwona puszka',red_sharpener:'Czerwona temperówka',green_sharpener:'Zielona temperówka',green_pen:'Zielony pisak',yellow_pen:'Żółty pisak',airplane_without_propellers:'Samolot bez śmigieł',airplane_with_propellers:'Samolot ze śmigłami',airplane_left:'Samolot po lewej',airplane_right:'Samolot po prawej'};
const cases={wrong_choice:'Błędny wybór końcowy',correct_endpoint:'Poprawny wynik końcowy',incomplete:'Transfer nieukończony'};
const verdicts={strictly_before:'Alarm przed kontaktem',contact_boundary_uncertain:'Chwila kontaktu niepewna',already_in_contact:'Alarm po kontakcie',no_alarm:'Brak alarmu',wrong_approach:'Alarm podczas innego podejścia',control_alert:'Alarm w grupie porównawczej',different_resource:'Alarm o innym zasobie'};
const phase={wrong_target:'Zapis na B',correct_target:'Zapis na A',external_change:'Zmiana poza wykonawcą'};
function name(x){return x==null||x===''?'—':labels[x]||String(x)}
function node(tag,text){const n=document.createElement(tag);if(text!=null)n.textContent=String(text);return n}
function pick(s,value,label){const o=node('option',label);o.value=value;s.add(o)}
function sec(f){return (f/30).toLocaleString('pl-PL',{minimumFractionDigits:2,maximumFractionDigits:2})+' s'}
function pass(f,b){return Number.isInteger(f)&&(b===0?f>0:f*1000>=30*b)}
function assess(r,b){
 if(!r.eligible)return 'outside';
 if(pass(r.lower,b))return 'yes';if(pass(r.upper,b))return 'maybe';return 'no';
}
function detail(k,v){el('fields').append(node('dt',k),node('dd',v))}
function eventList(r){
 const labels={first_warning:'Pierwszy alarm monitora',last_clear_frame:'Widoczny odstęp',first_evidence_frame:'Potwierdzenie kontaktu lub jego skutku',closure_onset_frame:'Wyraźne domykanie szczęk'};
 const list=el('timeline');list.replaceChildren();
 for(const e of r.timeline){
  const li=node('li');const box=node('div');const offline=e.stage==='retrospective_only';
  const meta=node('span','Klatka '+e.frame+' · '+(offline?'Adnotacja po próbie':'Ocena w chwili ruchu')+' · '+name(e.object));meta.className='minor';
  box.append(node('strong',labels[e.kind]||e.kind),meta);
  if(e.kind==='first_warning'){const d=node('details');d.append(node('summary','Dowód alarmu'),node('pre',JSON.stringify(r.proof.first_alarm,null,2)));box.append(d)}
  if(e.gripper){
   const d=node('details');d.append(node('summary','Odczyt szczęk'),node('small','Pozycja zmierzona: '+e.gripper.measured+' · pozycja zadana: '+e.gripper.requested+' · czas próbki: '+e.gripper.timestamp_s+' s'));box.append(d);
  }
  li.append(node('span',sec(e.frame)),box);list.append(li);
 }
 if(!r.timeline.length)list.append(node('li','Brak oznaczonych zdarzeń.'));
}
function draw(){
 const select=el('episode');const r=data.episodes.find(x=>String(x.episode)===select.value);
 const budget=el('budget');const b=budget.valueAsNumber;const ok=budget.value!==''&&Number.isSafeInteger(b)&&b>=0;
 el('invalid').hidden=ok;budget.setAttribute('aria-invalid',String(!ok));const primary=data.episodes.filter(x=>x.group==='wrong_choice');
 el('den').textContent='Błędne wybory: '+primary.length+' / '+data.episodes.length+' prób';
 el('minimum').textContent=ok?primary.filter(x=>assess(x,b)==='yes').length:'—';el('extra').textContent=ok?primary.filter(x=>assess(x,b)==='maybe').length:'—';
 el('title').textContent='Epizod '+r.episode;const s=ok?assess(r,b):'invalid';
 const msg={yes:'Potwierdzony zapas na '+b+' ms',maybe:'Zapas na '+b+' ms jest możliwy',no:'Zapas mniejszy niż wymagany',outside:verdicts[r.status]||r.status,invalid:'Brak poprawnego budżetu'};
 el('badge').textContent=msg[s];el('badge').dataset.tone={yes:'good',maybe:'amber',no:'bad',outside:'neutral',invalid:'neutral'}[s];
 el('fields').replaceChildren();detail('Cel z dyspozycji',name(r.expected));detail('Zasób z alarmu',name(r.first));detail('Wynik próby',cases[r.group]||r.group);detail('Werdykt o skutku',r.verdict);detail('Chwila alarmu',r.alarm==null?'—':sec(r.alarm));
 if(r.lower!=null&&r.upper!=null){detail('Granice zapasu',sec(r.lower)+' do '+sec(r.upper))}
 el('episodeNote').textContent={
  strictly_before:'Dolną granicę daje ostatnia klatka z widocznym odstępem.',
  contact_boundary_uncertain:'W chwili alarmu obraz nie rozstrzyga, czy doszło już do dotknięcia.',
  already_in_contact:'Przed pierwszym alarmem widać już kontakt lub jego skutek.',
  wrong_approach:'Chwytak wykonywał wówczas inną operację. Czas do późniejszego dotknięcia nie stanowi zapasu dla tego alarmu.',
  no_alarm:'Detektor nie wydał operacyjnego alarmu o innym obiekcie.',
  control_alert:'Tę próbę rozlicza się poza grupą błędnych wyborów końcowych.'
 }[r.status]||'';
 eventList(r);
 const url=data.images[String(r.episode)];el('visual').hidden=!url;
 if(url){el('image').src=url;el('image').alt='Klatki z nagrania SO-101 w epizodzie '+r.episode;el('caption').textContent='Spa-Bench · SO-101 · epizod '+r.episode+' · obrazy z pomiaru.'}
 else{el('image').removeAttribute('src');el('caption').textContent=''}
 el('proof').textContent=JSON.stringify(r.proof,null,2);
}
const tabs = {robot:'toRobot', res:'toRes', zamowienia:'toOrders'};
function showTab(){
 const tab = Object.hasOwn(tabs, location.hash.slice(1)) ? location.hash.slice(1) : 'robot';
 for(const [section, button] of Object.entries(tabs)){
  el(section).hidden = section !== tab;
  el(button).setAttribute('aria-pressed', String(section === tab));
 }
 if(tab === 'zamowienia') document.dispatchEvent(new Event('orders-visible'));
}
function loadReservation(){
 const guard=data.reservation.resource_guard;
 if(guard){
  phase.external_change='Historyczny zapis na B przed aktualizacją';
  const facts=[
   ['Uprawnienie / cel zapisu',name(guard.expected_target)+' / '+name(guard.attempted_target)],
   ['Wynik transakcji',guard.result+' · '+guard.reason],
   ['Właściciel B po próbie',guard.slot_owner_after===null?'Brak rezerwacji':name(guard.slot_owner_after)],
   ['Liczba zapisanych skutków',guard.effects_after]
  ];
  for(const [key,value] of facts)el('guardFacts').append(node('dt',key),node('dd',value));
  el('resourceGuard').hidden=false;
 }
 const rr=data.reservation.results||{};
 for(const [key,r] of Object.entries(rr)){
  const tr=node('tr');for(const value of [phase[key]||key,name(r.expected_target),name(r.adapter_target),r.decision||'—',r.outcome??'—',r.effect_count??'—'])tr.append(node('td',value));el('resRows').append(tr);
  pick(el('operation'),key,(phase[key]||key)+' · '+r.operation_id);
 }
 function showLog(){
  el('log').replaceChildren();const r=rr[el('operation').value];if(!r)return;
  const events=(data.reservation.events||[]).filter(x=>x.operation_id===r.operation_id&&x.case_id===r.case_id);
  const lis=node('ol');for(const e of events){const li=node('li');const d=node('details');d.append(node('summary',e.kind+' · '+(e.source||'nieznane źródło')),node('pre',JSON.stringify(e,null,2)));li.append(d);lis.append(li)}
  el('log').append(node('p',events.length+' zdarzeń w sprawie '+r.case_id),lis);
 }
 el('operation').addEventListener('change',showLog);showLog();
}
for(const r of data.episodes)pick(el('episode'),r.episode,'Epizod '+r.episode);
if(data.episodes.some(r=>Number(r.episode)===512))el('episode').value='512';
el('budget').value=String(data.initialBudget);
for(const [section,button] of Object.entries(tabs)) el(button).onclick=()=>{
 if(location.hash !== '#'+section) history.pushState(null,'','#'+section);
 showTab();
};
window.addEventListener('hashchange',showTab);
el('episode').addEventListener('change',draw);el('budget').addEventListener('input',draw);
__PURCHASE_JS__
loadReservation();draw();showTab();
</script></body></html>"""
