import { useCallback, useEffect, useMemo, useState } from 'react';
import type { ReactNode } from 'react';

type View = 'overview' | 'collection' | 'catalog' | 'scanner' | 'binders' | 'sets' | 'decks' | 'wishlist' | 'market';
type Dashboard = {
  card_quantity: number; unique_cards: number; unique_printings: number; locations: number;
  wishlist_items: number; decks: number; catalog_cards: number; market_value: number | null;
  market_value_status: string;
};
type Card = {
  card_id: string; canonical_name: string; card_type: string | null; race: string | null;
  level: number | null; atk: number | null; def: number | null; external_passcode: string | null;
  printing_id: string | null; set_code: string | null; rarity: string | null; language_tag: string | null;
  region: string | null; edition: string | null; verification_status: string | null;
  set_name: string | null; source_name: string | null;
};
type CollectionItem = {
  collection_item_id: string; quantity: number; condition: string; acquisition_price: number | null;
  acquisition_currency: string; notes: string | null; card_id: string; canonical_name: string;
  external_passcode: string | null; printing_id: string; set_code: string | null; rarity: string | null;
  language_tag: string | null; edition: string | null; verification_status: string; set_name: string | null;
  location_name: string | null;
};
type Location = { id: string; kind: string; name: string; description: string | null; capacity: number | null; item_count: number };

const navGroups = [
  { label: 'WORKSPACE', items: [{ id: 'overview', label: 'Overview', icon: '◈' }, { id: 'collection', label: 'My collection', icon: '▦' }, { id: 'catalog', label: 'Card catalogue', icon: '▤' }] },
  { label: 'COLLECTOR TOOLS', items: [{ id: 'scanner', label: 'Smart scanner', icon: '⌗' }, { id: 'binders', label: 'Binders & storage', icon: '▣' }, { id: 'sets', label: 'Sets & progress', icon: '◫' }] },
  { label: 'PLAYER TOOLS', items: [{ id: 'decks', label: 'Deck builder', icon: '♜' }, { id: 'wishlist', label: 'Wishlist', icon: '☆' }] },
  { label: 'INTELLIGENCE', items: [{ id: 'market', label: 'Market & prices', icon: '⌁' }] },
] as const;

const labels: Record<View, string> = {
  overview: 'Overview', collection: 'My collection', catalog: 'Card catalogue', scanner: 'Smart scanner',
  binders: 'Binders & storage', sets: 'Sets & progress', decks: 'Deck builder', wishlist: 'Wishlist', market: 'Market intelligence',
};

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...(init?.headers ?? {}) },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail ?? `Request failed (${response.status})`);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

function BrandMark() {
  return <div className="brand-mark" aria-hidden="true"><svg viewBox="0 0 42 42"><path d="M21 3 35 11v17L21 39 7 28V11L21 3Z"/><path d="M13 25c7-1 7-10 15-12-3 5-2 8 2 10-5 0-7 3-9 7-2-3-4-4-8-5Z"/><path d="M17 15c2 2 5 3 9 2"/></svg></div>;
}

function Icon({ children }: { children: string }) { return <span className="nav-icon" aria-hidden="true">{children}</span>; }

function App() {
  const [view, setView] = useState<View>('overview');
  const [dashboard, setDashboard] = useState<Dashboard | null>(null);
  const [cards, setCards] = useState<Card[]>([]);
  const [collection, setCollection] = useState<CollectionItem[]>([]);
  const [locations, setLocations] = useState<Location[]>([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [apiOnline, setApiOnline] = useState(false);
  const [blackforgeRegistered, setBlackforgeRegistered] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [showAdd, setShowAdd] = useState(false);
  const [showBinder, setShowBinder] = useState(false);
  const [selectedCard, setSelectedCard] = useState<Card | null>(null);
  const [quantity, setQuantity] = useState(1);
  const [condition, setCondition] = useState('near-mint');
  const [locationId, setLocationId] = useState('');
  const [newBinder, setNewBinder] = useState('');

  const refresh = useCallback(async () => {
    setError('');
    try {
      const [health, stats, cardRows, collectionRows, locationRows] = await Promise.all([
        api<{ status: string; blackforge_registered: boolean }>('/api/health'),
        api<Dashboard>('/api/dashboard'),
        api<Card[]>('/api/cards'),
        api<CollectionItem[]>('/api/collection'),
        api<Location[]>('/api/locations'),
      ]);
      setApiOnline(health.status === 'ok');
      setBlackforgeRegistered(health.blackforge_registered);
      setDashboard(stats);
      setCards(cardRows);
      setCollection(collectionRows);
      setLocations(locationRows);
    } catch (e) {
      setApiOnline(false);
      setError(e instanceof Error ? e.message : 'No se pudo conectar con CARDVAULT API.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { void refresh(); }, [refresh]);

  useEffect(() => {
    if (!notice) return;
    const timer = window.setTimeout(() => setNotice(''), 3600);
    return () => window.clearTimeout(timer);
  }, [notice]);

  const filteredCards = useMemo(() => {
    const needle = search.trim().toLowerCase();
    if (!needle) return cards;
    return cards.filter((card) => [card.canonical_name, card.set_code ?? '', card.external_passcode ?? ''].some((v) => v.toLowerCase().includes(needle)));
  }, [cards, search]);

  const filteredCollection = useMemo(() => {
    const needle = search.trim().toLowerCase();
    if (!needle) return collection;
    return collection.filter((item) => [item.canonical_name, item.set_code ?? '', item.location_name ?? ''].some((v) => v.toLowerCase().includes(needle)));
  }, [collection, search]);

  async function addSelectedCard() {
    if (!selectedCard?.printing_id) return;
    try {
      await api('/api/collection', { method: 'POST', body: JSON.stringify({
        printing_id: selectedCard.printing_id, quantity, condition, storage_location_id: locationId || null,
      }) });
      setShowAdd(false); setSelectedCard(null); setQuantity(1); setLocationId('');
      setNotice(`${selectedCard.canonical_name} añadida a tu colección.`);
      await refresh();
    } catch (e) { setError(e instanceof Error ? e.message : 'No se pudo añadir la carta.'); }
  }

  async function removeItem(item: CollectionItem) {
    if (!window.confirm(`¿Eliminar ${item.canonical_name} de tu colección?`)) return;
    try {
      await api(`/api/collection/${item.collection_item_id}`, { method: 'DELETE' });
      setNotice('Carta eliminada de la colección.');
      await refresh();
    } catch (e) { setError(e instanceof Error ? e.message : 'No se pudo eliminar.'); }
  }

  async function createBinder() {
    if (!newBinder.trim()) return;
    try {
      await api('/api/locations', { method: 'POST', body: JSON.stringify({ name: newBinder.trim(), kind: 'binder' }) });
      setNewBinder(''); setShowBinder(false); setNotice('Archivador creado.'); await refresh();
    } catch (e) { setError(e instanceof Error ? e.message : 'No se pudo crear el archivador.'); }
  }

  function openAdd(card?: Card) {
    setSelectedCard(card ?? null);
    setShowAdd(true);
  }

  const currentLabel = labels[view];

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand-lockup"><BrandMark /><div><div className="brand-name">CARD<span>VAULT</span></div><div className="brand-subtitle">TCG COLLECTION SYSTEM</div></div></div>
        <div className="workspace-chip"><span className="pulse-dot"/> LOCAL VAULT <span className="chip-chevron">⌄</span></div>
        <nav className="main-nav">
          {navGroups.map((group) => <div className="nav-group" key={group.label}>
            <div className="nav-group-label">{group.label}</div>
            {group.items.map((item) => <button key={item.id} className={`nav-item ${view === item.id ? 'active' : ''}`} onClick={() => { setView(item.id); setSearch(''); }}>
              <Icon>{item.icon}</Icon><span>{item.label}</span>{item.id === 'scanner' && <span className="nav-soon">BETA</span>}
            </button>)}
          </div>)}
        </nav>
        <div className="sidebar-spacer" />
        <div className="blackforge-card">
          <div className="bf-topline"><span className="bf-emblem">B</span><span>BLACKFORGE PROJECT</span><span className={`link-dot ${blackforgeRegistered ? 'registered' : 'pending'}`}/></div>
          <div className="bf-title">{blackforgeRegistered ? 'Registered in registry' : 'Ready to register'}</div>
          <p>{blackforgeRegistered ? 'Project entry detected. BlackForge can discover this workspace through its project registry.' : 'Manifest and agent instructions included. Run the installer to register this project in BlackForge.'}</p>
          <div className="bf-footer">INDEPENDENT PROJECT · cardvault</div>
        </div>
        <div className="sidebar-bottom"><span className="avatar">P</span><div className="profile-copy"><b>Phantom's Vault</b><span>Local owner</span></div><span className="more-icon">···</span></div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumbs"><span>VAULT</span><i>/</i><b>{currentLabel}</b></div>
          <div className="top-actions">
            <div className="connection-state"><span className={apiOnline ? 'state-dot online' : 'state-dot offline'}/>{apiOnline ? 'LOCAL DATABASE CONNECTED' : 'API DISCONNECTED'}</div>
            <button className="icon-button" title="Refresh data" onClick={() => void refresh()}>↻</button>
            <button className="button button-quiet" onClick={() => window.location.assign('/api/export/collection.csv')}>↓ <span>Export</span></button>
            <button className="button button-primary" onClick={() => openAdd()}><span className="button-plus">＋</span> Add card</button>
          </div>
        </header>

        <div className="content-wrap">
          {error && <div className="alert alert-error"><span>!</span>{error}<button onClick={() => setError('')}>×</button></div>}
          {notice && <div className="toast"><span>✓</span>{notice}</div>}
          {loading ? <div className="loading-state"><div className="spinner"/><span>Opening your vault…</span></div> : null}

          {view === 'overview' && <>
            <section className="hero-panel">
              <div className="hero-text">
                <div className="eyebrow"><span/> YOUR COLLECTION. YOUR RULES.</div>
                <h1>Every card has<br/><em>a place.</em></h1>
                <p>One vault for every printing, every set and every piece of your TCG collection.</p>
                <div className="hero-actions"><button className="button button-gold" onClick={() => setView('collection')}>Explore collection <span>↗</span></button><button className="text-button" onClick={() => setView('scanner')}>Open smart scanner <span>→</span></button></div>
              </div>
              <div className="hero-art" aria-hidden="true">
                <div className="orbit orbit-one"/><div className="orbit orbit-two"/><div className="rune-circle">CV</div>
                <svg className="hero-dragon" viewBox="0 0 360 280"><path d="M57 213c31-23 42-49 37-77-4-22 8-46 31-57l-7-39 44 31c18-4 35-1 51 9l42-31-7 53c22 17 34 39 34 64 0 35-22 63-57 75l-2 27-32-14-26 21-7-28c-25-3-46-15-61-34l-45 0Z"/><path d="M121 135c22 4 41 0 54-13 12 13 30 18 53 15-13 15-17 31-12 49-18-8-32-7-43 5-11-12-26-16-43-11 6-16 3-31-9-45Z"/><path d="M150 123l-11-25 29 15M222 124l22-24-5 31M166 186l-15 26 32-13 23 14-2-30"/></svg>
                <div className="hero-caption"><span>01</span> THE COLLECTOR'S DOMAIN</div>
              </div>
              <div className="hero-watermark">CARDVAULT</div>
            </section>

            <div className="section-heading"><div><div className="eyebrow muted-eyebrow">VAULT OVERVIEW</div><h2>Your collection at a glance</h2></div><span className="period-tag">LOCAL SNAPSHOT <i>·</i> LIVE</span></div>
            <section className="stats-grid">
              <StatCard label="CARDS IN VAULT" value={dashboard?.card_quantity.toLocaleString('en-US') ?? '—'} icon="▦" detail={`${dashboard?.unique_cards ?? 0} unique cards`} />
              <StatCard label="UNIQUE PRINTINGS" value={dashboard?.unique_printings.toLocaleString('en-US') ?? '—'} icon="◈" detail="Language · rarity · edition" />
              <StatCard label="MARKET VALUE" value={dashboard?.market_value == null ? '—' : `€${dashboard.market_value.toFixed(2)}`} icon="⌁" detail={dashboard?.market_value_status ?? 'No price feed connected'} accent />
              <StatCard label="STORAGE LOCATIONS" value={dashboard?.locations.toLocaleString('en-US') ?? '—'} icon="▣" detail="Binders · boxes · shelves" />
            </section>

            <div className="dashboard-grid">
              <section className="panel collection-panel">
                <div className="panel-heading"><div><div className="eyebrow muted-eyebrow">RECENT INVENTORY</div><h3>Latest additions</h3></div><button className="small-link" onClick={() => setView('collection')}>View collection ↗</button></div>
                {collection.length ? <CollectionTable items={collection.slice(0, 5)} onRemove={removeItem}/> : <div className="empty-compact"><div className="empty-symbol">▦</div><b>Your vault is waiting</b><span>Add your first card to start building your collection.</span><button className="button button-outline" onClick={() => setView('catalog')}>Browse catalogue</button></div>}
              </section>
              <section className="panel quick-panel">
                <div className="panel-heading"><div><div className="eyebrow muted-eyebrow">QUICK ACCESS</div><h3>Vault shortcuts</h3></div><span className="mini-sigil">✦</span></div>
                <button className="shortcut-row" onClick={() => setView('scanner')}><span className="shortcut-icon">⌗</span><span><b>Scan new cards</b><small>Identify and add to your vault</small></span><i>→</i></button>
                <button className="shortcut-row" onClick={() => setView('binders')}><span className="shortcut-icon">▣</span><span><b>Organize storage</b><small>Binders, boxes and locations</small></span><i>→</i></button>
                <button className="shortcut-row" onClick={() => setView('wishlist')}><span className="shortcut-icon">☆</span><span><b>Wishlist</b><small>Keep track of cards to find</small></span><i>→</i></button>
                <div className="quick-foot"><span className="tiny-check">✓</span> Your data stays on this device.</div>
              </section>
            </div>

            <section className="panel catalog-preview">
              <div className="panel-heading"><div><div className="eyebrow muted-eyebrow">START EXPLORING</div><h3>Sample catalogue</h3></div><button className="small-link" onClick={() => setView('catalog')}>Open full catalogue ↗</button></div>
              <div className="catalog-strip">{cards.slice(0, 4).map((card, i) => <MiniCard key={card.card_id} card={card} variant={i} onAdd={() => openAdd(card)}/>)}</div>
              <div className="demo-note"><span>i</span> Sample records are synthetic demo entries. Their codes and rarities are not official Yu-Gi-Oh! printings.</div>
            </section>
          </>}

          {view === 'collection' && <>
            <PageIntro eyebrow="YOUR INVENTORY" title="My collection" description="Every card you own, with its printing, condition and physical location." action={<button className="button button-primary" onClick={() => openAdd()}>＋ Add card</button>}/>
            <div className="toolbar-row"><div className="inline-search"><span>⌕</span><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search name, set code or binder…"/></div><span className="result-count">{filteredCollection.length} RECORDS</span></div>
            <section className="panel table-panel">{filteredCollection.length ? <CollectionTable items={filteredCollection} onRemove={removeItem}/> : <div className="empty-large"><div className="empty-orbit">▦</div><h3>No cards found in your vault</h3><p>Add a card from the catalogue or create your first entry manually.</p><button className="button button-gold" onClick={() => setView('catalog')}>Browse catalogue</button></div>}</section>
          </>}

          {view === 'catalog' && <>
            <PageIntro eyebrow="CARD DATABASE" title="Card catalogue" description="Search the local card and printing catalogue. Unverified demo data is visibly labelled." action={<button className="button button-primary" onClick={() => openAdd()}>＋ Add card</button>}/>
            <div className="toolbar-row"><div className="inline-search"><span>⌕</span><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search by card name, passcode or set code…"/></div><span className="result-count">{filteredCards.length} PRINTINGS</span></div>
            <div className="card-grid">{filteredCards.map((card, i) => <CatalogCard key={`${card.card_id}-${card.printing_id}`} card={card} variant={i} onAdd={() => openAdd(card)}/>)}</div>
            <div className="provenance-banner"><span>!</span><div><b>Demo catalogue, not an official database dump.</b><p>These starter fixtures make the interface testable. Verified multi-language printings and set records will be imported through controlled source adapters.</p></div></div>
          </>}

          {view === 'scanner' && <>
            <PageIntro eyebrow="CAPTURE WORKSPACE" title="Smart scanner" description="The scanner workspace is reserved for the local recognition pipeline." action={<button className="button button-primary" onClick={() => openAdd()}>＋ Add manually</button>}/>
            <section className="scanner-workspace panel"><div className="scanner-frame"><div className="scan-corner tl"/><div className="scan-corner tr"/><div className="scan-corner bl"/><div className="scan-corner br"/><div className="scan-glyph">⌗</div><div className="scan-line"/><span>CAMERA ENGINE · NOT CONNECTED</span></div><div className="scanner-copy"><div className="eyebrow muted-eyebrow">PHASE 02 · RECOGNITION ENGINE</div><h3>Identify the exact printing.</h3><p>Camera capture, batch detection, image cropping and printing-level matching are planned. This build does not claim to recognize cards from photos yet.</p><div className="scanner-checks"><span>○ Image capture pipeline</span><span>○ Card boundary detection</span><span>○ Printing confidence & review</span></div><button className="button button-gold" onClick={() => setView('catalog')}>Explore available catalogue →</button></div></section>
            <div className="section-heading compact-heading"><div><div className="eyebrow muted-eyebrow">CURRENT WORKFLOW</div><h2>Manual intake is ready</h2></div></div><div className="steps-grid"><Step number="01" title="Find a card" text="Search the local catalogue by name or passcode."/><Step number="02" title="Choose a printing" text="Confirm code, language, edition and rarity."/><Step number="03" title="Store it" text="Add quantity, condition and binder location."/></div>
          </>}

          {view === 'binders' && <>
            <PageIntro eyebrow="PHYSICAL INVENTORY" title="Binders & storage" description="Mirror the places where your physical cards live: binders, boxes, drawers and shelves." action={<button className="button button-primary" onClick={() => setShowBinder(true)}>＋ New binder</button>}/>
            <div className="storage-summary"><div><span className="storage-big">{locations.length.toString().padStart(2, '0')}</span><span>REGISTERED LOCATIONS</span></div><p>Storage records are local. Create a location here, then select it when adding a card to your collection.</p></div>
            {locations.length ? <div className="storage-grid">{locations.map((loc) => <div className="storage-card" key={loc.id}><div className="storage-icon">▣</div><div className="storage-kind">{loc.kind.toUpperCase()}</div><h3>{loc.name}</h3><p>{loc.description || 'No description added.'}</p><div className="storage-meta"><span>{loc.item_count} ITEMS</span><span>{loc.capacity ? `${loc.capacity} CAPACITY` : 'CAPACITY NOT SET'}</span></div></div>)}</div> : <div className="empty-large panel"><div className="empty-orbit">▣</div><h3>No storage locations yet</h3><p>Create a binder or box to map your physical collection.</p><button className="button button-gold" onClick={() => setShowBinder(true)}>Create first binder</button></div>}
          </>}

          {view === 'sets' && <ComingSoon title="Sets & completion" eyebrow="COLLECTION PROGRESS" text="The set registry will track released products, printings, variants, owned copies and missing cards. The current demo catalogue is not a complete set checklist."/>}
          {view === 'decks' && <ComingSoon title="Deck builder" eyebrow="PLAYER WORKSPACE" text="Decks, Main / Extra / Side sections, quantities, preferred printings and YDK import/export are included in the data model roadmap. The editor is not implemented in this build."/>}
          {view === 'wishlist' && <ComingSoon title="Wishlist" eyebrow="CARDS TO HUNT" text="A local wishlist with target price, priority, desired printing and acquisition status is planned. It will share the same printing identity model as your collection."/>}
          {view === 'market' && <ComingSoon title="Market intelligence" eyebrow="PRICE TRACKING" text="Price feeds are not connected in this first build. Market value and history will only appear once a permitted data source is configured and mapped to exact product/printing identifiers."/>}

          <footer className="page-footer"><span>CARDVAULT <b>0.1.0</b> · LOCAL-FIRST BUILD</span><span>BUILT TO WORK WITH <b>BLACKFORGE</b> <i>✦</i></span></footer>
        </div>
      </main>

      {showAdd && <div className="modal-backdrop" onMouseDown={(e) => { if (e.target === e.currentTarget) setShowAdd(false); }}><div className="modal-card"><div className="modal-heading"><div><div className="eyebrow muted-eyebrow">COLLECTION INTAKE</div><h2>Add a card</h2></div><button className="modal-close" onClick={() => setShowAdd(false)}>×</button></div>
        <label className="field-label">CARD / PRINTING</label><select className="field-control" value={selectedCard?.printing_id ?? ''} onChange={(e) => setSelectedCard(cards.find((card) => card.printing_id === e.target.value) ?? null)}><option value="">Choose a catalogue printing…</option>{cards.map((card) => <option value={card.printing_id ?? ''} key={card.printing_id}>{card.canonical_name} · {card.set_code}</option>)}</select>
        {selectedCard && <div className="selected-printing"><b>{selectedCard.canonical_name}</b><span>{selectedCard.set_code} · {selectedCard.rarity} · {selectedCard.language_tag?.toUpperCase()}</span><small>UNVERIFIED DEMO PRINTING</small></div>}
        <div className="field-row"><div><label className="field-label">QUANTITY</label><input className="field-control" type="number" min="1" max="9999" value={quantity} onChange={(e) => setQuantity(Math.max(1, Number(e.target.value)))}/></div><div><label className="field-label">CONDITION</label><select className="field-control" value={condition} onChange={(e) => setCondition(e.target.value)}><option value="mint">Mint</option><option value="near-mint">Near Mint</option><option value="excellent">Excellent</option><option value="good">Good</option><option value="light-played">Light Played</option><option value="played">Played</option><option value="poor">Poor</option><option value="damaged">Damaged</option><option value="unknown">Unknown</option></select></div></div>
        <label className="field-label">STORAGE LOCATION <span className="optional">OPTIONAL</span></label><select className="field-control" value={locationId} onChange={(e) => setLocationId(e.target.value)}><option value="">Not assigned</option>{locations.map((loc) => <option key={loc.id} value={loc.id}>{loc.name}</option>)}</select>
        <div className="demo-warning">Demo entries use synthetic printing codes. Do not treat their rarity or code as authentic card metadata.</div>
        <div className="modal-actions"><button className="button button-quiet" onClick={() => setShowAdd(false)}>Cancel</button><button className="button button-primary" disabled={!selectedCard?.printing_id || !apiOnline} onClick={() => void addSelectedCard()}>Add to collection</button></div>
      </div></div>}

      {showBinder && <div className="modal-backdrop" onMouseDown={(e) => { if (e.target === e.currentTarget) setShowBinder(false); }}><div className="modal-card modal-small"><div className="modal-heading"><div><div className="eyebrow muted-eyebrow">STORAGE REGISTER</div><h2>New binder</h2></div><button className="modal-close" onClick={() => setShowBinder(false)}>×</button></div><label className="field-label">BINDER NAME</label><input className="field-control" autoFocus value={newBinder} onChange={(e) => setNewBinder(e.target.value)} placeholder="e.g. Yu-Gi-Oh! · Rarity Collection" onKeyDown={(e) => { if (e.key === 'Enter') void createBinder(); }}/><div className="modal-actions"><button className="button button-quiet" onClick={() => setShowBinder(false)}>Cancel</button><button className="button button-primary" disabled={!newBinder.trim()} onClick={() => void createBinder()}>Create binder</button></div></div></div>}
    </div>
  );
}

function StatCard({ label, value, icon, detail, accent = false }: { label: string; value: string; icon: string; detail: string; accent?: boolean }) {
  return <div className={`stat-card ${accent ? 'stat-accent' : ''}`}><div className="stat-top"><span>{label}</span><i>{icon}</i></div><div className="stat-value">{value}</div><div className="stat-detail">{detail}</div><div className="stat-rule"/></div>;
}

function PageIntro({ eyebrow, title, description, action }: { eyebrow: string; title: string; description: string; action?: ReactNode }) {
  return <section className="page-intro"><div><div className="eyebrow muted-eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p></div>{action}</section>;
}

function CollectionTable({ items, onRemove }: { items: CollectionItem[]; onRemove: (item: CollectionItem) => void }) {
  return <div className="table-scroll"><table className="data-table"><thead><tr><th>CARD</th><th>SET / CODE</th><th>RARITY</th><th>LANGUAGE</th><th>CONDITION</th><th>QTY</th><th>LOCATION</th><th/></tr></thead><tbody>{items.map((item) => <tr key={item.collection_item_id}><td><div className="table-card-name"><div className="tiny-card-art">✦</div><div><b>{item.canonical_name}</b><small>{item.external_passcode ?? 'No passcode'}</small></div></div></td><td><span className="code-pill">{item.set_code ?? '—'}</span><small className="sub-cell">{item.set_name ?? 'Unknown set'}</small></td><td><span className="rarity-text">{item.rarity ?? 'Unknown'}</span><small className="sub-cell">{item.verification_status}</small></td><td>{item.language_tag?.toUpperCase() ?? '—'}</td><td><span className="condition-tag">{item.condition.replace('-', ' ')}</span></td><td className="qty-cell">{item.quantity}</td><td>{item.location_name ?? <span className="muted">Unassigned</span>}</td><td><button className="row-action" title="Remove from collection" onClick={() => onRemove(item)}>×</button></td></tr>)}</tbody></table></div>;
}

function CatalogCard({ card, variant, onAdd }: { card: Card; variant: number; onAdd: () => void }) {
  return <article className="catalog-card"><div className={`catalog-art art-${variant % 5}`}><span className="art-rune">{['✦', '◈', '♜', '⌬', '✧'][variant % 5]}</span><span className="art-label">CARDVAULT ARCHIVE</span><div className="art-frame"/></div><div className="catalog-card-body"><div className="card-card-title"><h3>{card.canonical_name}</h3><span className="demo-chip">DEMO</span></div><div className="catalog-card-code">{card.set_code}</div><div className="catalog-card-meta"><span>{card.rarity}</span><span>{card.language_tag?.toUpperCase()}</span><span>{card.edition}</span></div><div className="catalog-card-footer"><span className="unverified">UNVERIFIED</span><button className="add-mini" onClick={onAdd}>＋ Add</button></div></div></article>;
}

function MiniCard({ card, variant, onAdd }: { card: Card; variant: number; onAdd: () => void }) {
  return <div className="mini-card"><div className={`mini-art art-${variant % 5}`}><span>{['✦', '◈', '♜', '⌬'][variant % 4]}</span></div><div className="mini-card-info"><b>{card.canonical_name}</b><small>{card.set_code}</small></div><button onClick={onAdd} title="Add to collection">＋</button></div>;
}

function Step({ number, title, text }: { number: string; title: string; text: string }) {
  return <div className="step-card"><span>{number}</span><b>{title}</b><p>{text}</p></div>;
}

function ComingSoon({ title, eyebrow, text }: { title: string; eyebrow: string; text: string }) {
  return <><PageIntro eyebrow={eyebrow} title={title} description={text}/><section className="coming-panel panel"><div className="coming-sigil">✧</div><div className="eyebrow muted-eyebrow">ROADMAP MODULE</div><h2>Designed. Not wired yet.</h2><p>This area is included in CARDVAULT's project architecture, but it is not represented as a working feature until its data flow, tests and UI are implemented.</p><span className="roadmap-tag">PLANNED FOR A FUTURE BUILD</span></section></>;
}

export default App;
