import React, { useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { cdn, uploadImage } from '../lib/api';
import { useAuth } from '../lib/auth';
import { CURRENCIES } from '../lib/currency';
import { fetchPreview, useBoards, useCreateItem, useItem, usePatchItem } from '../lib/hooks';
import type { Img, LinkPreview, Priority } from '../types';
import { Area, Chip, errMsg, Field } from '../ui';

const MAX = 8;

export default function ItemForm() {
  const [sp] = useSearchParams();
  const nav = useNavigate();
  const { user } = useAuth();
  const itemId = sp.get('item') ?? '';
  const boards = useBoards();
  const existing = useItem(itemId);
  const create = useCreateItem();
  const patch = usePatchItem(itemId);

  const [link, setLink] = useState(sp.get('url') ?? '');
  const [fetching, setFetching] = useState(false);
  const [note, setNote] = useState<string | null>(null);
  const [title, setTitle] = useState('');
  const [price, setPrice] = useState('');
  const [currency, setCurrency] = useState(user?.currency ?? 'USD');
  const [desc, setDesc] = useState('');
  const [notes, setNotes] = useState('');
  const [priority, setPriority] = useState<Priority>('want');
  const [images, setImages] = useState<Img[]>([]);
  const [board, setBoard] = useState(sp.get('board') ?? '');
  const [uploading, setUploading] = useState(0);
  const [err, setErr] = useState<string | null>(null);
  const loaded = useRef(false);
  const auto = useRef(false);
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const it = existing.data;
    if (!itemId || !it || loaded.current) return;
    loaded.current = true;
    setTitle(it.title); setPrice(it.price ? String(it.price.amount) : ''); setCurrency(it.price?.currency ?? user?.currency ?? 'USD');
    setLink(it.url ?? ''); setDesc(it.description ?? ''); setNotes(it.notes ?? ''); setPriority(it.priority); setImages(it.images); setBoard(it.board_id);
  }, [existing.data, itemId, user?.currency]);

  useEffect(() => {
    if (!board && !itemId && boards.data?.length) setBoard(boards.data[0].id);
  }, [board, itemId, boards.data]);

  const apply = (p: LinkPreview) => {
    if (p.title) setTitle(p.title);
    if (p.description) setDesc(p.description.slice(0, 100));
    if (p.price) { setPrice(String(p.price.amount)); if (p.price.currency) setCurrency(p.price.currency); }
    if (p.image) setImages((cur) => (cur.length ? cur : [{ url: p.image! }]));
  };

  const doFetch = async (url: string) => {
    setNote(null); setErr(null); setFetching(true);
    try {
      const p = await fetchPreview(url);
      if (!p.supported) setNote(p.reason === 'amazon_disabled' ? 'Amazon auto-fill is coming soon — add the details by hand for now.' : "We couldn't read that store. Add the details by hand.");
      else if (!p.title && !p.image) setNote("We couldn't find details on that page. Add them by hand.");
      else { apply(p); setNote(`Fetched from ${p.store ?? 'the store'} — edit anything below.`); }
    } catch (e) {
      setNote(`${errMsg(e)} You can still add it by hand.`);
    } finally {
      setFetching(false);
    }
  };

  // arriving from the dashboard paste bar: fetch once
  useEffect(() => {
    if (auto.current || itemId) return;
    const u = sp.get('url');
    if (u) { auto.current = true; void doFetch(u); }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const addFiles = async (files: FileList | null) => {
    if (!files?.length) return;
    const room = MAX - images.length;
    if (room <= 0) return setErr(`You can add up to ${MAX} photos.`);
    setErr(null);
    const list = Array.from(files).slice(0, room);
    setUploading((n) => n + list.length);
    await Promise.all(list.map(async (f) => {
      try {
        if (!f.type.startsWith('image/')) throw new Error('That file is not an image.');
        const up = await uploadImage(f);
        setImages((p) => [...p, up]);
      } catch (e) { setErr(errMsg(e)); } finally { setUploading((n) => n - 1); }
    }));
    if (fileRef.current) fileRef.current.value = '';
  };

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    const t = title.trim();
    if (!t) return setErr('Give it a name');
    if (!board) return setErr('Pick a board');
    const raw = price.replace(/,/g, '').trim();
    const amount = raw ? Number(raw) : null;
    if (amount !== null && (!isFinite(amount) || amount < 0)) return setErr('Enter a valid price');
    setErr(null);
    const body = { board_id: board, title: t, price: amount !== null ? { amount, currency } : null, url: link.trim() || null, description: desc.trim() || null, images, priority, notes: notes.trim() || null };
    try {
      if (itemId) { await patch.mutateAsync(body); nav(`/item/${itemId}`); }
      else { await create.mutateAsync(body); nav(`/board/${board}`); }
    } catch (x) { setErr(errMsg(x)); }
  };

  return (
    <form className="stack" style={{ maxWidth: 640, margin: '0 auto' }} onSubmit={save}>
      <div className="pagehead" style={{ marginBottom: 0 }}>
        <button type="button" className="btn glassy sm" aria-label="Back" onClick={() => nav(-1)}>←</button>
        <h1>{itemId ? 'Edit item' : 'New item'}</h1>
      </div>

      <div className="glass stack" style={{ padding: 18, gap: 10 }}>
        <div className="row">
          <input className="input grow" type="url" inputMode="url" placeholder="Paste a product link (optional)" aria-label="Product link" value={link} onChange={(e) => setLink(e.target.value)} />
          <button type="button" className="btn" disabled={fetching || !link.trim()} onClick={() => doFetch(link.trim())}>{fetching ? 'Fetching…' : 'Fetch'}</button>
        </div>
        {note && <p className="small sub" role="status">{note}</p>}
      </div>

      <div className="stack" style={{ gap: 8 }}>
        <span className="small sub" style={{ fontWeight: 600 }}>Photos · {images.length} of {MAX}</span>
        <div className="thumbs">
          <label className="drop" tabIndex={0} onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fileRef.current?.click(); } }}>
            + Photo
            <input ref={fileRef} type="file" accept="image/*" multiple hidden onChange={(e) => addFiles(e.target.files)} />
          </label>
          {images.map((im, i) => (
            <div className="thumb" key={im.url}>
              <img src={cdn(im.url, 200, 200)} alt={i === 0 ? 'Cover photo' : `Photo ${i + 1}`} />
              <button type="button" aria-label="Remove photo" onClick={() => setImages((p) => p.filter((x) => x.url !== im.url))}>×</button>
            </div>
          ))}
          {uploading > 0 && <div className="skel" style={{ width: 92, height: 92, borderRadius: 18 }} />}
        </div>
      </div>

      <Field label="Name" value={title} maxLength={200} placeholder="What do you want?" onChange={(e) => setTitle(e.target.value)} />
      <div className="stack" style={{ gap: 8 }}>
        <Field label="Price" value={price} inputMode="decimal" placeholder="0" onChange={(e) => setPrice(e.target.value.replace(/[^0-9.,]/g, ''))} />
        <div className="chips">{CURRENCIES.map((c) => <Chip key={c.code} on={currency === c.code} onClick={() => setCurrency(c.code)}>{c.code}</Chip>)}</div>
      </div>
      <Area label="Short description" hint={`${desc.length}/100`} maxLength={100} rows={2} value={desc} placeholder="A line to remember it by" onChange={(e) => setDesc(e.target.value)} />
      <Area label="Notes" maxLength={1000} value={notes} placeholder="Size, colour, why you want it…" onChange={(e) => setNotes(e.target.value)} />

      <div className="stack" style={{ gap: 8 }}>
        <span className="small sub" style={{ fontWeight: 600 }}>Priority</span>
        <div className="chips">{(['must', 'want', 'maybe'] as const).map((p) => <Chip key={p} on={priority === p} onClick={() => setPriority(p)}>{p === 'must' ? 'Must have' : p === 'want' ? 'Want' : 'Maybe'}</Chip>)}</div>
      </div>
      <div className="stack" style={{ gap: 8 }}>
        <span className="small sub" style={{ fontWeight: 600 }}>Save to board</span>
        <div className="chips">
          {boards.data?.map((b) => <Chip key={b.id} on={board === b.id} onClick={() => setBoard(b.id)}>{b.emoji ? `${b.emoji} ` : ''}{b.name}</Chip>)}
          <Link to="/" className="chip">+ New board</Link>
        </div>
      </div>

      {err && <p className="small danger" role="alert">{err}</p>}
      <div className="savebar"><button className="btn" style={{ width: '100%' }} disabled={create.isPending || patch.isPending || uploading > 0}>{itemId ? 'Save changes' : 'Save to wishlist'}</button></div>
    </form>
  );
}
