import { useCallback, useEffect, useMemo, useState } from 'react';
import type { ReactNode } from 'react';

type View = 'overview' | 'collection' | 'catalog' | 'scanner' | 'binders' | 'sets' | 'decks' | 'wishlist' | 'market';
type Dashboard = {
  card_quantity: number; unique_cards: number; unique_printings: number; locations: number;
  wishlist_items: number; decks: number; catalog_cards: number; market_value: number | null;
  market_value_status: string;
};
type Card = {
  card_id: string; canonical_name: string; card_type: string | null; attribute?: string | null; race: string | null;
  level: number | null; rank?: number | null; link_rating?: number | null; scale?: number | null;
  atk: number | null; def: number | null; external_passcode: string | null;
  printing_id: string | null; set_code: string | null; rarity: string | null; language_tag: string | null;
  region: string | null; edition: string | null; verification_status: string | null;
  set_name: string | null; source_name: string | null; market?: string | null;
  raw_rarity?: string | null; edition_code?: string | null; release_date?: string | null;
};
type CatalogStatus = {
  status: 'imported' | 'demo-only'; source: string; dataset_version: string | null; dataset_date: string | null;
  cards: number; sets: number; printings: number; languages: string[]; languages_by_market: Record<string, string[]>; markets: string[]; attribution: string;
};
type CatalogSearchResponse = {
  items: Card[]; total: number; limit: number; offset: number; language: string; market: string; catalog: CatalogStatus;
};
type CollectionItem = {
  collection_item_id: string; quantity: number; condition: string; acquisition_price: number | null;
  acquisition_currency: string; notes: string | null; card_id: string; canonical_name: string;
  external_passcode: string | null; printing_id: string; set_code: string | null; rarity: string | null;
  language_tag: string | null; edition: string | null; verification_status: string; set_name: string | null;
  location_name: string | null; storage_location_id: string | null; storage_slot_id: string | null;
  storage_page: number | null; storage_position: number | null;
};
type Location = {
  id: string; kind: string; name: string; description: string | null; capacity: number | null;
  item_count: number; layout_rows: number; layout_columns: number; slot_count: number;
  occupied_slot_count: number; page_count: number;
};
type StorageSlot = {
  id: string; slot_number: number; row: number; column: number; label: string;
  collection_item_id: string | null; card_name: string | null; set_code: string | null;
  quantity: number | null; condition: string | null;
};
type StoragePage = { page_number: number; rows: number; columns: number; slots: StorageSlot[] };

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
  const [catalogItems, setCatalogItems] = useState<Card[]>([]);
  const [catalogStatus, setCatalogStatus] = useState<CatalogStatus | null>(null);
  const [catalogTotal, setCatalogTotal] = useState(0);
  const [catalogOffset, setCatalogOffset] = useState(0);
  const [catalogLanguage, setCatalogLanguage] = useState('es');
  const [catalogMarket, setCatalogMarket] = useState('tcg');
  const [catalogLoading, setCatalogLoading] = useState(false);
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
  const [newLayoutRows, setNewLayoutRows] = useState(3);
  const [newLayoutColumns, setNewLayoutColumns] = useState(3);
  const [newInitialPages, setNewInitialPages] = useState(1);
  const [selectedBinderId, setSelectedBinderId] = useState('');
  const [binderPages, setBinderPages] = useState<StoragePage[]>([]);
  const [slotPages, setSlotPages] = useState<StoragePage[]>([]);
  const [slotId, setSlotId] = useState('');
  const [showPosition, setShowPosition] = useState(false);
  const [positionItem, setPositionItem] = useState<CollectionItem | null>(null);

  const refresh = useCallback(async () => {
    setError('');
    try {
      const [health, stats, cardRows, collectionRows, locationRows, catalogInfo] = await Promise.all([
        api<{ status: string; blackforge_registered: boolean }>('/api/health'),
        api<Dashboard>('/api/dashboard'),
        api<Card[]>('/api/cards'),
        api<CollectionItem[]>('/api/collection'),
        api<Location[]>('/api/locations'),
        api<CatalogStatus>('/api/catalog/status'),
      ]);
      setApiOnline(health.status === 'ok');
      setBlackforgeRegistered(health.blackforge_registered);
      setDashboard(stats);
      setCards(cardRows);
      setCatalogStatus(catalogInfo);
      setCollection(collectionRows);
      setLocations(locationRows);
      setSelectedBinderId((current) => locationRows.some((loc) => loc.id === current && loc.kind === 'binder')
        ? current : (locationRows.find((loc) => loc.kind === 'binder')?.id ?? ''));
    } catch (e) {
      setApiOnline(false);
      setError(e instanceof Error ? e.message : 'No se pudo conectar con CARDVAULT API.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { void refresh(); }, [refresh]);

  useEffect(() => {
    if (view !== 'binders' || !selectedBinderId) { setBinderPages([]); return; }
    let cancelled = false;
    api<StoragePage[]>(`/api/locations/${selectedBinderId}/pages`)
      .then((pages) => { if (!cancelled) setBinderPages(pages); })
      .catch((e) => { if (!cancelled) setError(e instanceof Error ? e.message : 'No se pudieron cargar las páginas.'); });
    return () => { cancelled = true; };
  }, [view, selectedBinderId]);

  useEffect(() => {
    if (view !== 'catalog' || !apiOnline) return;
    let cancelled = false;
    setCatalogLoading(true);
    const params = new URLSearchParams({
      q: search, language: catalogLanguage, market: catalogMarket,
      limit: '60', offset: String(catalogOffset),
    });
    api<CatalogSearchResponse>(`/api/catalog/search?${params.toString()}`)
      .then((payload) => {
        if (cancelled) return;
        setCatalogItems(payload.items);
        setCatalogTotal(payload.total);
        setCatalogStatus(payload.catalog);
      })
      .catch((e) => { if (!cancelled) setError(e instanceof Error ? e.message : 'No se pudo buscar en el catálogo.'); })
      .finally(() => { if (!cancelled) setCatalogLoading(false); });
    return () => { cancelled = true; };
  }, [view, apiOnline, search, catalogLanguage, catalogMarket, catalogOffset]);

  useEffect(() => {
    const available = catalogStatus?.languages_by_market?.[catalogMarket] ?? [];
    if (available.length && !available.includes(catalogLanguage)) {
      setCatalogLanguage(available.includes('es') ? 'es' : available[0]);
      setCatalogOffset(0);
    }
  }, [catalogStatus, catalogMarket, catalogLanguage]);

  useEffect(() => {
    if (!notice) return;
    const timer = window.setTimeout(() => setNotice(''), 3600);
    return () => window.clearTimeout(timer);
  }, [notice]);

  const filteredCollection = useMemo(() => {
    const needle = search.trim().toLowerCase();
    if (!needle) return collection;
    return collection.filter((item) => [item.canonical_name, item.set_code ?? '', item.location_name ?? ''].some((v) => v.toLowerCase().includes(needle)));
  }, [collection, search]);

  async function addSelectedCard() {
    if (!selectedCard?.printing_id) return;
    try {
      await api('/api/collection', { method: 'POST', body: JSON.stringify({
        printing_id: selectedCard.printing_id, quantity, condition,
        storage_location_id: locationId || null, storage_slot_id: slotId || null,
      }) });
      setShowAdd(false); setSelectedCard(null); setQuantity(1); setLocationId(''); setSlotId(''); setSlotPages([]);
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
      const created = await api<{ id: string }>('/api/locations', { method: 'POST', body: JSON.stringify({
        name: newBinder.trim(), kind: 'binder', layout_rows: newLayoutRows,
        layout_columns: newLayoutColumns, initial_pages: newInitialPages,
      }) });
      setSelectedBinderId(created.id);
      setNewBinder(''); setNewLayoutRows(3); setNewLayoutColumns(3); setNewInitialPages(1);
      setShowBinder(false); setNotice('Archivador creado con sus primeras páginas.');
      await refresh(); setView('binders');
    } catch (e) { setError(e instanceof Error ? e.message : 'No se pudo crear el archivador.'); }
  }

  async function loadSlotPages(nextLocationId: string) {
    setLocationId(nextLocationId);
    setSlotId('');
    if (!nextLocationId || locations.find((loc) => loc.id === nextLocationId)?.kind !== 'binder') {
      setSlotPages([]); return;
    }
    try { setSlotPages(await api<StoragePage[]>(`/api/locations/${nextLocationId}/pages`)); }
    catch (e) { setSlotPages([]); setError(e instanceof Error ? e.message : 'No se pudieron cargar los bolsillos.'); }
  }

  async function addBinderPage() {
    if (!selectedBinderId) return;
    try {
      await api(`/api/locations/${selectedBinderId}/pages`, { method: 'POST' });
      const pages = await api<StoragePage[]>(`/api/locations/${selectedBinderId}/pages`);
      setBinderPages(pages); setNotice(`Página ${pages.length} creada.`); await refresh();
    } catch (e) { setError(e instanceof Error ? e.message : 'No se pudo crear la página.'); }
  }

  function openAdd(card?: Card) {
    setSelectedCard(card ?? null); setLocationId(''); setSlotId(''); setSlotPages([]);
    setShowAdd(true);
  }

  async function openPosition(item: CollectionItem) {
    setPositionItem(item); setLocationId(item.storage_location_id ?? '');
    setSlotId(item.storage_slot_id ?? ''); setSlotPages([]); setShowPosition(true);
    if (item.storage_location_id && locations.find((loc) => loc.id === item.storage_location_id)?.kind === 'binder') {
      try { setSlotPages(await api<StoragePage[]>(`/api/locations/${item.storage_location_id}/pages`)); }
      catch (e) { setError(e instanceof Error ? e.message : 'No se pudieron cargar los bolsillos.'); }
    }
  }

  async function savePosition() {
    if (!positionItem) return;
    try {
      await api(`/api/collection/${positionItem.collection_item_id}`, { method: 'PUT', body: JSON.stringify({
        storage_location_id: locationId || null, storage_slot_id: slotId || null,
      }) });
      setShowPosition(false); setPositionItem(null); setSlotPages([]); setSlotId('');
      setNotice('Ubicación física actualizada.'); await refresh();
    } catch (e) { setError(e instanceof Error ? e.message : 'No se pudo actualizar la posición.'); }
  }

  const availableSlots = slotPages.flatMap((page) => page.slots
    .filter((slot) => !slot.collection_item_id || (showPosition && positionItem && slot.collection_item_id === positionItem.collection_item_id))
    .map((slot) => ({ ...slot, page_number: page.page_number })));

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
                {collection.length ? <CollectionTable items={collection.slice(0, 5)} onRemove={removeItem} onLocate={openPosition}/> : <div className="empty-compact"><div className="empty-symbol">▦</div><b>Your vault is waiting</b><span>Add your first card to start building your collection.</span><button className="button button-outline" onClick={() => setView('catalog')}>Browse catalogue</button></div>}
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
              <div className="panel-heading"><div><div className="eyebrow muted-eyebrow">START EXPLORING</div><h3>Catalogue preview</h3></div><button className="small-link" onClick={() => setView('catalog')}>Open full catalogue ↗</button></div>
              <div className="catalog-strip">{cards.slice(0, 4).map((card, i) => <MiniCard key={`${card.card_id}-${card.printing_id}`} card={card} variant={i} onAdd={() => openAdd(card)}/>)}</div>
              <div className="demo-note"><span>i</span> {catalogStatus?.status === 'imported' ? `Dataset ${catalogStatus.dataset_version} · ${catalogStatus.printings.toLocaleString('en-US')} source printings available.` : 'Sample records are synthetic demo entries. Their codes and rarities are not official Yu-Gi-Oh! printings.'}</div>
            </section>
          </>}

          {view === 'collection' && <>
            <PageIntro eyebrow="YOUR INVENTORY" title="My collection" description="Every card you own, with its printing, condition and physical location." action={<button className="button button-primary" onClick={() => openAdd()}>＋ Add card</button>}/>
            <div className="toolbar-row"><div className="inline-search"><span>⌕</span><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search name, set code or binder…"/></div><span className="result-count">{filteredCollection.length} RECORDS</span></div>
            <section className="panel table-panel">{filteredCollection.length ? <CollectionTable items={filteredCollection} onRemove={removeItem} onLocate={openPosition}/> : <div className="empty-large"><div className="empty-orbit">▦</div><h3>No cards found in your vault</h3><p>Add a card from the catalogue or create your first entry manually.</p><button className="button button-gold" onClick={() => setView('catalog')}>Browse catalogue</button></div>}</section>
          </>}

          {view === 'catalog' && <>
            <PageIntro eyebrow="CARD DATABASE" title="Card catalogue" description="Busca cartas e impresiones concretas por nombre, código, idioma, mercado, edición y rareza." action={<button className="button button-primary" onClick={() => openAdd()}>＋ Add card</button>}/>
            <div className="catalog-filter-row">
              <div className="inline-search"><span>⌕</span><input value={search} onChange={(e) => { setSearch(e.target.value); setCatalogOffset(0); }} placeholder="Nombre, passcode, código de expansión…"/></div>
              <label className="catalog-filter"><span>LANGUAGE</span><select value={catalogLanguage} onChange={(e) => { setCatalogLanguage(e.target.value); setCatalogOffset(0); }}>
                {(catalogStatus?.languages_by_market?.[catalogMarket]?.length ? catalogStatus.languages_by_market[catalogMarket] : (catalogStatus?.languages.length ? catalogStatus.languages : ['es', 'en'])).map((code) => <option key={code} value={code}>{languageLabel(code)}</option>)}
              </select></label>
              <label className="catalog-filter"><span>MARKET</span><select value={catalogMarket} onChange={(e) => { setCatalogMarket(e.target.value); setCatalogOffset(0); }}><option value="tcg">TCG</option><option value="ocg">OCG</option></select></label>
              <span className="result-count">{catalogTotal.toLocaleString('en-US')} PRINTINGS</span>
            </div>
            {catalogStatus?.status === 'imported' ? <div className="catalog-source-strip"><span className="source-led"/><div><b>YGJSON DATASET · {catalogStatus.dataset_version}</b><span>Datos: {catalogStatus.dataset_date} · {catalogStatus.cards.toLocaleString('en-US')} cartas · {catalogStatus.sets.toLocaleString('en-US')} expansiones · {catalogStatus.printings.toLocaleString('en-US')} impresiones · Data: ArthurG-data/ygjson</span></div><small>FUENTE EXTERNA · NO OFICIAL</small></div> : <div className="provenance-banner"><span>!</span><div><b>Solo está activo el catálogo de demostración.</b><p>Importa el dataset ygjson desde el panel de control de CARDVAULT, opción 5. La descarga se verifica mediante SHA-256 antes de modificar la base de datos.</p></div></div>}
            {catalogLoading ? <div className="empty-compact"><div className="spinner"/><span>Searching catalogue…</span></div> : catalogItems.length ? <div className="card-grid">{catalogItems.map((card, i) => <CatalogCard key={`${card.printing_id ?? card.card_id}-${i}`} card={card} variant={i} onAdd={() => openAdd(card)}/>)}</div> : <section className="panel empty-large"><div className="empty-orbit">⌕</div><h3>No matching printings</h3><p>Prueba otro nombre, passcode, código, idioma o mercado.</p></section>}
            <div className="catalog-pagination"><span>{catalogTotal === 0 ? '0' : `${catalogOffset + 1}–${Math.min(catalogOffset + 60, catalogTotal)}`} of {catalogTotal.toLocaleString('en-US')}</span><div><button className="button button-quiet" disabled={catalogOffset <= 0 || catalogLoading} onClick={() => setCatalogOffset((value) => Math.max(0, value - 60))}>← Previous</button><button className="button button-quiet" disabled={catalogOffset + 60 >= catalogTotal || catalogLoading} onClick={() => setCatalogOffset((value) => value + 60)}>Next →</button></div></div>
          </>}

          {view === 'scanner' && <>
            <PageIntro eyebrow="CAPTURE WORKSPACE" title="Smart scanner" description="The scanner workspace is reserved for the local recognition pipeline." action={<button className="button button-primary" onClick={() => openAdd()}>＋ Add manually</button>}/>
            <section className="scanner-workspace panel"><div className="scanner-frame"><div className="scan-corner tl"/><div className="scan-corner tr"/><div className="scan-corner bl"/><div className="scan-corner br"/><div className="scan-glyph">⌗</div><div className="scan-line"/><span>CAMERA ENGINE · NOT CONNECTED</span></div><div className="scanner-copy"><div className="eyebrow muted-eyebrow">PHASE 02 · RECOGNITION ENGINE</div><h3>Identify the exact printing.</h3><p>Camera capture, batch detection, image cropping and printing-level matching are planned. This build does not claim to recognize cards from photos yet.</p><div className="scanner-checks"><span>○ Image capture pipeline</span><span>○ Card boundary detection</span><span>○ Printing confidence & review</span></div><button className="button button-gold" onClick={() => setView('catalog')}>Explore available catalogue →</button></div></section>
            <div className="section-heading compact-heading"><div><div className="eyebrow muted-eyebrow">CURRENT WORKFLOW</div><h2>Manual intake is ready</h2></div></div><div className="steps-grid"><Step number="01" title="Find a card" text="Search the local catalogue by name or passcode."/><Step number="02" title="Choose a printing" text="Confirm code, language, edition and rarity."/><Step number="03" title="Store it" text="Add quantity, condition and binder location."/></div>
          </>}

          {view === 'binders' && <>
            <PageIntro eyebrow="PHYSICAL INVENTORY" title="Binders & storage" description="Organiza tu colección por archivador, página y bolsillo. Cada posición ocupada queda vinculada a una entrada de tu inventario." action={<button className="button button-primary" onClick={() => setShowBinder(true)}>＋ New binder</button>}/>
            <div className="storage-summary"><div><span className="storage-big">{locations.length.toString().padStart(2, '0')}</span><span>REGISTERED LOCATIONS</span></div><div><span className="storage-big">{locations.reduce((sum, loc) => sum + loc.occupied_slot_count, 0)}</span><span>OCCUPIED POCKETS</span></div><p>Selecciona un archivador para explorar sus páginas. Las cajas y otras ubicaciones también se registran, pero no utilizan bolsillos.</p></div>
            {locations.length ? <>
              <div className="storage-grid">{locations.map((loc) => <button type="button" className={`storage-card ${selectedBinderId === loc.id ? 'storage-card-active' : ''}`} key={loc.id} onClick={() => setSelectedBinderId(loc.kind === 'binder' ? loc.id : '')}>
                <div className="storage-icon">{loc.kind === 'binder' ? '▣' : '▤'}</div><div className="storage-kind">{loc.kind.toUpperCase()}</div><h3>{loc.name}</h3><p>{loc.description || (loc.kind === 'binder' ? `${loc.layout_rows} × ${loc.layout_columns} pockets per page` : 'Storage location')}</p>
                <div className="storage-meta"><span>{loc.item_count} ITEMS</span><span>{loc.kind === 'binder' ? `${loc.page_count} PAGES · ${loc.occupied_slot_count}/${loc.slot_count} POCKETS` : 'NO PAGE LAYOUT'}</span></div>
              </button>)}</div>
              {selectedBinderId && locations.find((loc) => loc.id === selectedBinderId) && <section className="panel storage-pages-panel">
                <div className="panel-heading"><div><div className="eyebrow muted-eyebrow">BINDER CONTENTS</div><h3>{locations.find((loc) => loc.id === selectedBinderId)?.name}</h3></div><button className="button button-primary" onClick={() => void addBinderPage()}>＋ Add page</button></div>
                {binderPages.length ? <div className="storage-pages-grid">{binderPages.map((page) => <section className="storage-page" key={page.page_number}><div className="storage-page-head"><b>PAGE {page.page_number.toString().padStart(2, '0')}</b><span>{page.slots.filter((slot) => slot.collection_item_id).length}/{page.slots.length} OCCUPIED</span></div><div className="storage-slots" style={{ gridTemplateColumns: `repeat(${page.columns}, minmax(0, 1fr))` }}>{page.slots.map((slot) => <div className={`storage-slot ${slot.collection_item_id ? 'storage-slot-occupied' : ''}`} key={slot.id} title={slot.card_name ? `${slot.card_name} · ${slot.set_code ?? ''}` : `Empty · ${slot.label}`}><span className="storage-slot-number">{slot.slot_number.toString().padStart(2, '0')}</span>{slot.card_name ? <><b>{slot.card_name}</b><small>{slot.set_code ?? 'PRINTING'}</small><em>×{slot.quantity}</em></> : <span className="storage-slot-empty">EMPTY</span>}</div>)}</div></section>)}</div> : <div className="storage-no-pages"><b>This binder has no pages yet.</b><span>Create its first page to generate {locations.find((loc) => loc.id === selectedBinderId)?.layout_rows ?? 3} × {locations.find((loc) => loc.id === selectedBinderId)?.layout_columns ?? 3} empty pockets.</span><button className="button button-gold" onClick={() => void addBinderPage()}>Create first page</button></div>}
              </section>}
            </> : <div className="empty-large panel"><div className="empty-orbit">▣</div><h3>No storage locations yet</h3><p>Create a binder to map your physical collection page by page.</p><button className="button button-gold" onClick={() => setShowBinder(true)}>Create first binder</button></div>}
          </>}

          {view === 'sets' && <ComingSoon title="Sets & completion" eyebrow="COLLECTION PROGRESS" text="The set registry will track released products, printings, variants, owned copies and missing cards. The current demo catalogue is not a complete set checklist."/>}
          {view === 'decks' && <ComingSoon title="Deck builder" eyebrow="PLAYER WORKSPACE" text="Decks, Main / Extra / Side sections, quantities, preferred printings and YDK import/export are included in the data model roadmap. The editor is not implemented in this build."/>}
          {view === 'wishlist' && <ComingSoon title="Wishlist" eyebrow="CARDS TO HUNT" text="A local wishlist with target price, priority, desired printing and acquisition status is planned. It will share the same printing identity model as your collection."/>}
          {view === 'market' && <ComingSoon title="Market intelligence" eyebrow="PRICE TRACKING" text="Price feeds are not connected in this first build. Market value and history will only appear once a permitted data source is configured and mapped to exact product/printing identifiers."/>}

          <footer className="page-footer"><span>CARDVAULT <b>0.3.1</b> · LOCAL-FIRST BUILD</span><span>BUILT TO WORK WITH <b>BLACKFORGE</b> <i>✦</i></span></footer>
        </div>
      </main>

      {showAdd && <div className="modal-backdrop" onMouseDown={(e) => { if (e.target === e.currentTarget) setShowAdd(false); }}><div className="modal-card"><div className="modal-heading"><div><div className="eyebrow muted-eyebrow">COLLECTION INTAKE</div><h2>Add a card</h2></div><button className="modal-close" onClick={() => setShowAdd(false)}>×</button></div>
        <label className="field-label">CARD / PRINTING</label><select className="field-control" value={selectedCard?.printing_id ?? ''} onChange={(e) => setSelectedCard(cards.find((card) => card.printing_id === e.target.value) ?? null)}><option value="">Choose a catalogue printing…</option>{cards.map((card) => <option value={card.printing_id ?? ''} key={card.printing_id}>{card.canonical_name} · {card.set_code}</option>)}</select>
        {selectedCard && <div className="selected-printing"><b>{selectedCard.canonical_name}</b><span>{selectedCard.set_code} · {selectedCard.rarity} · {selectedCard.language_tag?.toUpperCase()}</span><small>UNVERIFIED DEMO PRINTING</small></div>}
        <div className="field-row"><div><label className="field-label">QUANTITY</label><input className="field-control" type="number" min="1" max="9999" value={quantity} onChange={(e) => setQuantity(Math.max(1, Number(e.target.value)))}/></div><div><label className="field-label">CONDITION</label><select className="field-control" value={condition} onChange={(e) => setCondition(e.target.value)}><option value="mint">Mint</option><option value="near-mint">Near Mint</option><option value="excellent">Excellent</option><option value="good">Good</option><option value="light-played">Light Played</option><option value="played">Played</option><option value="poor">Poor</option><option value="damaged">Damaged</option><option value="unknown">Unknown</option></select></div></div>
        <label className="field-label">STORAGE LOCATION <span className="optional">OPTIONAL</span></label><select className="field-control" value={locationId} onChange={(e) => void loadSlotPages(e.target.value)}><option value="">Not assigned</option>{locations.map((loc) => <option key={loc.id} value={loc.id}>{loc.name}</option>)}</select>
        {locations.find((loc) => loc.id === locationId)?.kind === 'binder' && <><label className="field-label">BINDER POCKET <span className="optional">OPTIONAL</span></label><select className="field-control" value={slotId} onChange={(e) => setSlotId(e.target.value)}><option value="">No exact pocket</option>{availableSlots.map((slot) => <option key={slot.id} value={slot.id}>Page {slot.page_number} · Pocket {slot.slot_number} ({slot.label})</option>)}</select>{availableSlots.length === 0 && <div className="storage-inline-hint">No empty pockets. Add a page in Binders & storage first.</div>}</>}
        <div className="demo-warning">Demo entries use synthetic printing codes. Do not treat their rarity or code as authentic card metadata.</div>
        <div className="modal-actions"><button className="button button-quiet" onClick={() => setShowAdd(false)}>Cancel</button><button className="button button-primary" disabled={!selectedCard?.printing_id || !apiOnline} onClick={() => void addSelectedCard()}>Add to collection</button></div>
      </div></div>}

      {showBinder && <div className="modal-backdrop" onMouseDown={(e) => { if (e.target === e.currentTarget) setShowBinder(false); }}><div className="modal-card modal-small"><div className="modal-heading"><div><div className="eyebrow muted-eyebrow">STORAGE REGISTER</div><h2>New binder</h2></div><button className="modal-close" onClick={() => setShowBinder(false)}>×</button></div><label className="field-label">BINDER NAME</label><input className="field-control" autoFocus value={newBinder} onChange={(e) => setNewBinder(e.target.value)} placeholder="e.g. Yu-Gi-Oh! · Rarity Collection" onKeyDown={(e) => { if (e.key === 'Enter') void createBinder(); }}/><div className="field-row"><div><label className="field-label">ROWS</label><select className="field-control" value={newLayoutRows} onChange={(e) => setNewLayoutRows(Number(e.target.value))}>{[2,3,4,5].map((n) => <option key={n} value={n}>{n}</option>)}</select></div><div><label className="field-label">COLUMNS</label><select className="field-control" value={newLayoutColumns} onChange={(e) => setNewLayoutColumns(Number(e.target.value))}>{[2,3,4,5].map((n) => <option key={n} value={n}>{n}</option>)}</select></div></div><label className="field-label">INITIAL PAGES</label><input className="field-control" type="number" min="0" max="100" value={newInitialPages} onChange={(e) => setNewInitialPages(Math.max(0, Math.min(100, Number(e.target.value))))}/><div className="storage-inline-hint">Each page will create {newLayoutRows * newLayoutColumns} pockets.</div><div className="modal-actions"><button className="button button-quiet" onClick={() => setShowBinder(false)}>Cancel</button><button className="button button-primary" disabled={!newBinder.trim()} onClick={() => void createBinder()}>Create binder</button></div></div></div>}

      {showPosition && positionItem && <div className="modal-backdrop" onMouseDown={(e) => { if (e.target === e.currentTarget) setShowPosition(false); }}><div className="modal-card modal-small"><div className="modal-heading"><div><div className="eyebrow muted-eyebrow">PHYSICAL LOCATION</div><h2>Place card</h2></div><button className="modal-close" onClick={() => setShowPosition(false)}>×</button></div><div className="selected-printing"><b>{positionItem.canonical_name}</b><span>{positionItem.set_code ?? 'Unknown printing'} · Quantity {positionItem.quantity}</span></div><label className="field-label">STORAGE LOCATION</label><select className="field-control" value={locationId} onChange={(e) => void loadSlotPages(e.target.value)}><option value="">Not assigned</option>{locations.map((loc) => <option key={loc.id} value={loc.id}>{loc.name}</option>)}</select>{locations.find((loc) => loc.id === locationId)?.kind === 'binder' && <><label className="field-label">EMPTY POCKET</label><select className="field-control" value={slotId} onChange={(e) => setSlotId(e.target.value)}><option value="">No exact pocket</option>{availableSlots.map((slot) => <option key={slot.id} value={slot.id}>Page {slot.page_number} · Pocket {slot.slot_number} ({slot.label})</option>)}</select>{availableSlots.length === 0 && <div className="storage-inline-hint">No empty pockets are available in this binder.</div>}</>}<div className="modal-actions"><button className="button button-quiet" onClick={() => setShowPosition(false)}>Cancel</button><button className="button button-primary" onClick={() => void savePosition()}>Save position</button></div></div></div>}
    </div>
  );
}

function StatCard({ label, value, icon, detail, accent = false }: { label: string; value: string; icon: string; detail: string; accent?: boolean }) {
  return <div className={`stat-card ${accent ? 'stat-accent' : ''}`}><div className="stat-top"><span>{label}</span><i>{icon}</i></div><div className="stat-value">{value}</div><div className="stat-detail">{detail}</div><div className="stat-rule"/></div>;
}

function PageIntro({ eyebrow, title, description, action }: { eyebrow: string; title: string; description: string; action?: ReactNode }) {
  return <section className="page-intro"><div><div className="eyebrow muted-eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p></div>{action}</section>;
}

function CollectionTable({ items, onRemove, onLocate }: { items: CollectionItem[]; onRemove: (item: CollectionItem) => void; onLocate: (item: CollectionItem) => void }) {
  return <div className="table-scroll"><table className="data-table"><thead><tr><th>CARD</th><th>SET / CODE</th><th>RARITY</th><th>LANGUAGE</th><th>CONDITION</th><th>QTY</th><th>LOCATION</th><th/></tr></thead><tbody>{items.map((item) => <tr key={item.collection_item_id}><td><div className="table-card-name"><div className="tiny-card-art">✦</div><div><b>{item.canonical_name}</b><small>{item.external_passcode ?? 'No passcode'}</small></div></div></td><td><span className="code-pill">{item.set_code ?? '—'}</span><small className="sub-cell">{item.set_name ?? 'Unknown set'}</small></td><td><span className="rarity-text">{item.rarity ?? 'Unknown'}</span><small className="sub-cell">{item.verification_status}</small></td><td>{item.language_tag?.toUpperCase() ?? '—'}</td><td><span className="condition-tag">{item.condition.replace('-', ' ')}</span></td><td className="qty-cell">{item.quantity}</td><td>{item.location_name ? <><span>{item.location_name}</span>{item.storage_page && item.storage_position && <small className="sub-cell">Page {item.storage_page} · Pocket {item.storage_position}</small>}</> : <span className="muted">Unassigned</span>}</td><td><div className="row-actions"><button className="row-action" title="Set physical position" onClick={() => onLocate(item)}>⌖</button><button className="row-action" title="Remove from collection" onClick={() => onRemove(item)}>×</button></div></td></tr>)}</tbody></table></div>;
}

function CatalogCard({ card, variant, onAdd }: { card: Card; variant: number; onAdd: () => void }) {
  const demo = card.verification_status === 'unverified' || card.source_name === 'CARDVAULT Demo Fixtures';
  return <article className="catalog-card"><div className={`catalog-art art-${variant % 5}`}><span className="art-rune">{['✦', '◈', '♜', '⌬', '✧'][variant % 5]}</span><span className="art-label">CARDVAULT ARCHIVE</span><div className="art-frame"/></div><div className="catalog-card-body"><div className="card-card-title"><h3>{card.canonical_name}</h3><span className={`demo-chip ${demo ? '' : 'source-chip'}`}>{demo ? 'DEMO' : 'YGJSON'}</span></div><div className="catalog-card-code">{card.set_code ?? 'NO SET CODE'}</div>{card.set_name && <div className="catalog-card-set">{card.set_name}</div>}{(card.atk !== null || card.def !== null || card.level !== null || card.rank != null || card.link_rating != null || card.scale != null) && <div className="catalog-card-stats">{card.attribute && <span>{card.attribute.toUpperCase()}</span>}{card.level !== null && <span>LV {card.level}</span>}{card.rank != null && <span>RANK {card.rank}</span>}{card.link_rating != null && <span>LINK {card.link_rating}</span>}{card.scale != null && <span>SCALE {card.scale}</span>}{card.atk !== null && <span>ATK {card.atk.toLocaleString('en-US')}</span>}{card.def !== null && <span>DEF {card.def.toLocaleString('en-US')}</span>}</div>}<div className="catalog-card-meta"><span>{card.rarity ?? 'Unknown rarity'}</span><span>{card.language_tag?.toUpperCase() ?? '—'}</span><span>{card.edition ?? 'Unknown edition'}</span></div><div className="catalog-card-footer"><span className={demo ? 'unverified' : 'source-confirmed'}>{demo ? 'UNVERIFIED' : 'SOURCE-CONFIRMED'}</span><button className="add-mini" onClick={onAdd}>＋ Add</button></div></div></article>;
}

function languageLabel(code: string): string {
  const names: Record<string, string> = { es: 'Español', en: 'English', de: 'Deutsch', fr: 'Français', it: 'Italiano', pt: 'Português', ja: '日本語', ko: '한국어', zh: '中文' };
  return names[code] ?? code.toUpperCase();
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
