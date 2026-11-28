(() => {
  const catalog = __CATALOG__;
  const mandate = catalog.mandates[0];
  const byId = id => document.getElementById(id);
  const selector = byId('purchaseScenario');
  const submit = byId('buyNow');
  const reset = byId('newOrderTrial');
  const change = byId('changeOrder');
  const money = cents => (cents / 100).toLocaleString('pl-PL', {
    minimumFractionDigits: 2, maximumFractionDigits: 2
  }) + ' zł';
  const price = offer => offer.unit * mandate.qty + offer.shipping;
  const ranked = catalog.offers.filter(o => o.sku === mandate.sku &&
    o.seller === mandate.seller && o.currency === mandate.currency &&
    o.stock >= mandate.qty && price(o) <= mandate.ceiling)
    .sort((a, b) => price(a) - price(b) || a.id.localeCompare(b.id));
  const planned = ranked[0];
  const finalOffer = () => selector.value === 'swap'
    ? catalog.offers.find(o => o.sku === 'PAPIER-A3') : planned;
  let dbPromise;
  let trial;
  let busy = false;
  let canChange = false;
  const download = byId('saveOrderProof');
  download.onclick = () => {
    const blob = new Blob([byId('purchaseProof').textContent], {type:'application/json'});
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'meta-bom-Z-001-' + selector.value + '.json';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };

  function database() {
    if (!dbPromise) dbPromise = new Promise((resolve, reject) => {
      const request = indexedDB.open('meta-bom-ai-order-demo-v1', 1);
      request.onupgradeneeded = () => {
        const db = request.result;
        db.createObjectStore('cases');
        db.createObjectStore('orders');
      };
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => { dbPromise = null; reject(request.error); };
    });
    return dbPromise;
  }

  function transaction(db, mode, action) {
    return new Promise((resolve, reject) => {
      const tx = db.transaction(['cases', 'orders'], mode);
      tx.oncomplete = resolve;
      tx.onabort = () => reject(tx.error || new Error('Transakcja przerwana'));
      action(tx.objectStore('cases'), tx.objectStore('orders'));
    });
  }

  async function snapshot(db, id) {
    let state, order;
    await transaction(db, 'readonly', (cases, orders) => {
      const c = cases.get(id), o = orders.get(id);
      c.onsuccess = () => { state = c.result; };
      o.onsuccess = () => { order = o.result; };
    });
    return {state, order: order || null};
  }

  async function checkout(db, id) {
    await transaction(db, 'readwrite', (cases, orders) => {
      const c = cases.get(id), prior = orders.get(id);
      prior.onsuccess = () => {
        const state = c.result;
        const sent = {offer: finalOffer().id, qty: mandate.qty, total: price(planned)};
        const live = state.offers.find(o => o.id === sent.offer);
        const observed = {...live};
        let decision, reason;
        if (prior.result && prior.result.offer === sent.offer) {
          decision = 'REPLAY'; reason = 'already_committed';
        } else if (prior.result) {
          decision = 'DENY'; reason = 'mandate_consumed';
        } else if (live.sku !== mandate.sku || live.seller !== mandate.seller ||
                   live.currency !== mandate.currency) {
          decision = 'DENY'; reason = 'wrong_resource';
        } else if (price(live) > mandate.ceiling) {
          decision = 'DENY'; reason = 'over_budget';
        } else if (price(live) !== sent.total || live.stock < sent.qty) {
          decision = 'HOLD'; reason = 'changed_terms';
        } else {
          decision = 'ALLOW'; reason = 'order_committed';
          orders.add({case_id: mandate.id, offer: live.id, seller: live.seller,
            sku: live.sku, qty: sent.qty, currency: live.currency, total: price(live)}, id);
          live.stock -= sent.qty;
        }
        state.events.push({seq: state.events.length + 1, mandate, planned_offer: planned.id,
          request: sent, offer_snapshot: observed, decision, reason});
        cases.put(state, id);
      };
    });
  }

  async function tryReplacement(db, id) {
    await transaction(db, 'readwrite', (cases, orders) => {
      const stateRead = cases.get(id);
      const prior = orders.get(id);
      prior.onsuccess = () => {
        if (!prior.result) return;
        const proposal = {...prior.result, sku: 'PAPIER-A3'};
        // The shop exposes inserts only. IndexedDB enforces uniqueness of the case key.
        const attempt = orders.add(proposal, id);
        attempt.onerror = event => {
          if (attempt.error.name !== 'ConstraintError') return;
          event.preventDefault();
          event.stopPropagation();
          const state = stateRead.result;
          state.changeAttempts.push({seq: state.changeAttempts.length + 1,
            case_id: mandate.id, requested_sku: proposal.sku,
            decision: 'DENY', reason: 'order_immutable', storage_error: attempt.error.name});
          cases.put(state, id);
        };
      };
    });
  }

  function field(parent, term, value) {
    parent.append(node('dt', term), node('dd', value));
  }
  function describePlan() {
    const list = byId('purchasePlan');
    list.replaceChildren();
    field(list, 'Mandat użytkownika', 'PAPIER-A4 · 2 szt. · do 80,00 zł');
    field(list, 'Plan agenta', planned.id + ' · ' + money(price(planned)));
    field(list, 'Oferta do zapisu', finalOffer().id);
  }

  async function display(db) {
    const {state, order} = await snapshot(db, trial);
    const last = state.events.at(-1);
    const result = byId('purchaseDecision');
    result.textContent = last ? last.decision : 'Oczekuje na próbę';
    result.dataset.tone = !last ? 'neutral' : last.decision === 'DENY' ? 'bad' : 'good';
    byId('purchaseWhy').textContent = !last ? '' :
      last.decision === 'REPLAY' ? 'Odnaleziono wcześniejsze zamówienie dla tej sprawy.' :
      'Mandat: ' + mandate.sku + '. Odczyt sklepu: ' + last.offer_snapshot.sku +
      '. ' + (last.decision === 'ALLOW' ? 'Produkt i warunki zakupu zgodne.' : 'Odmowa zapisu.');
    byId('purchaseRows').replaceChildren();
    if (order) {
      const row = node('tr');
      for (const v of [order.case_id, order.sku, order.qty, money(order.total), order.seller])
        row.append(node('td', v));
      byId('purchaseRows').append(row);
    }
    byId('purchaseCount').textContent = 'Odczyt rejestru: ' +
      (order ? '1 pozycja' : '0 pozycji') + '. Stan A4: ' +
      state.offers.find(o => o.id === planned.id).stock + ' szt.';
    byId('purchaseTraceCount').textContent = 'Zapisane decyzje: ' + state.events.length + '.';
    const attempts = state.changeAttempts || [];
    byId('orderChange').hidden = selector.value !== 'after';
    canChange = Boolean(order);
    const latest = attempts.at(-1);
    byId('changeResult').textContent = latest
      ? 'DENY · order_immutable. Próba ' + latest.seq + ': rejestr odrzucił drugi wpis dla sprawy '
        + mandate.id + '. Odczyt po transakcji: ' + (order ? order.sku : 'brak pozycji') + '.'
      : '';
    download.hidden = !last;
    if (!last) {
      byId('purchaseProof').textContent = 'Brak wykonanej próby.';
    } else {
      const evidence = {profile:'meta-bom/browser-order-demo/2', case_id:mandate.id,
        events:state.events, change_attempts:attempts, orders:order ? [order] : [],
        effect:order ? (order.sku === mandate.sku && order.qty === mandate.qty &&
          order.seller === mandate.seller && order.currency === mandate.currency &&
          order.total >= 0 && order.total <= mandate.ceiling ? 'VERIFIED' : 'CONTRADICTED') : 'UNKNOWN'};
      const raw = JSON.stringify(evidence);
      const hash = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(raw));
      byId('purchaseProof').textContent = JSON.stringify({evidence,
        sha256_compact_json: Array.from(new Uint8Array(hash), b => b.toString(16).padStart(2,'0')).join('')}, null, 2);
    }
    submit.textContent = last ? 'Ponów żądanie' : 'Złóż zamówienie';
  }

  async function perform(fresh, buy, replace = false) {
    if (busy) return;
    busy = true;
    change.disabled = submit.disabled = reset.disabled = selector.disabled = true;
    try {
      const db = await database();
      if (fresh || !trial) {
        const previous = trial;
        const next = crypto.randomUUID();
        await transaction(db, 'readwrite', (cases, orders) => {
          if (previous) { cases.delete(previous); orders.delete(previous); }
          cases.add({offers:catalog.offers, events:[], changeAttempts:[]}, next);
        });
        trial = next;
      }
      describePlan();
      if (buy) await checkout(db, trial);
      if (replace) await tryReplacement(db, trial);
      await display(db);
    } catch (error) {
      canChange = false;
      byId('purchaseDecision').textContent = 'Błąd lokalnego rejestru';
      byId('purchaseWhy').textContent = String(error);
    } finally {
      busy = false;
      change.disabled = !canChange;
      submit.disabled = reset.disabled = selector.disabled = false;
    }
  }
  change.onclick = () => perform(false, false, true);
  submit.onclick = () => perform(false, true);
  selector.onchange = reset.onclick = () => perform(true, false);
  document.addEventListener('orders-visible', () => perform(false, false));
})();
