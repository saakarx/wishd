import { useQuery } from '@tanstack/react-query';
import React, { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { api, cdn } from '../lib/api';
import { detectCurrency, fmtMoney } from '../lib/currency';
import { useRates } from '../lib/hooks';
import type { Img as Image, Money } from '../types';
import { Empty, errMsg, Skeletons, useToast } from '../ui';

type PItem = { id: string; title: string; price: Money | null; url: string | null; store: string | null; description: string | null; images: Image[]; reserved: boolean | null };
type PBoard = { board: { name: string; emoji: string | null; gift_mode: boolean; owner_first_name: string | null; item_count: number }; items: PItem[] };

const tk = (id: string) => `wishd.res.${id}`;
const getTok = (id: string) => { try { return localStorage.getItem(tk(id)); } catch { return null; } };

export default function PublicBoard() {
  const { slug = '' } = useParams();
  const q = useQuery({ queryKey: ['public', slug], queryFn: () => api<PBoard>(`/public/boards/${slug}`, { auth: false }), retry: false });
  const rates = useRates();
  const cur = detectCurrency();
  const toast = useToast();
  const [busy, setBusy] = useState<string | null>(null);

  const act = async (it: PItem, mine: boolean) => {
    setBusy(it.id);
    try {
      if (mine) {
        await api(`/public/items/${it.id}/unreserve`, { method: 'POST', auth: false, body: { token: getTok(it.id) } });
        try { localStorage.removeItem(tk(it.id)); } catch { /* ignore */ }
        toast.show('Released');
      } else {
        const r = await api<{ token: string }>(`/public/items/${it.id}/reserve`, { method: 'POST', auth: false });
        try { localStorage.setItem(tk(it.id), r.token); } catch { /* ignore */ }
        toast.show("You're gifting this — it's marked for everyone else");
      }
      await q.refetch();
    } catch (e) {
      toast.show(errMsg(e));
      await q.refetch();
    } finally { setBusy(null); }
  };

  if (q.isLoading) return <div className="wrap"><Skeletons /></div>;
  if (q.isError || !q.data) return <div className="wrap"><Empty title="This wishlist isn't available" body={errMsg(q.error)} action={<Link className="btn" to="/">Go to wishd.</Link>} /></div>;
  const { board, items } = q.data;

  return (
    <div className="wrap" style={{ paddingTop: 32 }}>
      <div className="hero" style={{ paddingTop: 16 }}>
        <Link to="/" className="logo">wishd<i>.</i></Link>
        <h1 style={{ marginTop: 16 }}>{board.emoji ? `${board.emoji} ` : ''}{board.name}</h1>
        <p className="sub" style={{ marginTop: 8 }}>
          {board.owner_first_name ? `${board.owner_first_name}'s wishlist · ` : ''}{board.item_count} item{board.item_count === 1 ? '' : 's'}
          {board.gift_mode ? ' · Tap “I’ll gift this” so nobody doubles up' : ''}
        </p>
      </div>
      {items.length === 0 ? <Empty title="Nothing here yet" /> : (
        <div className="grid">
          {items.map((it) => {
            const mine = !!getTok(it.id) && !!it.reserved;
            const taken = !!it.reserved && !mine;
            return (
              <div key={it.id} className={`glass card${taken ? ' reserved' : ''}`}>
                {it.images[0] ? <img className="img" src={cdn(it.images[0].url, 480, 480)} alt={it.title} loading="lazy" /> : <div className="ph" aria-hidden>🛍️</div>}
                <div className="body stack" style={{ gap: 8 }}>
                  <h3 style={{ fontSize: 15 }}>{it.title}</h3>
                  <div className="row" style={{ justifyContent: 'space-between' }}>
                    <span className="price">{fmtMoney(it.price, cur, rates.data?.rates)}</span>
                    {it.url && <a className="cap sub" href={it.url} target="_blank" rel="noopener noreferrer nofollow">{it.store ?? 'View'} ↗</a>}
                  </div>
                  {board.gift_mode && (
                    taken ? <span className="badge" style={{ alignSelf: 'flex-start' }}>Someone's gifting this</span>
                      : <button className={`btn sm ${mine ? 'glassy' : ''}`} disabled={busy === it.id} onClick={() => act(it, mine)}>{mine ? 'You’re gifting this · Undo' : 'I’ll gift this'}</button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
      <p className="cap sub" style={{ textAlign: 'center', marginTop: 40 }}>Make your own wishlist at <Link to="/login" style={{ textDecoration: 'underline' }}>wishd.</Link></p>
      {toast.node}
    </div>
  );
}
