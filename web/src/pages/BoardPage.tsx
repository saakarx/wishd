import React, { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useBoard, useBoardItems, useDeleteBoard, useMoney, usePatchBoard } from '../lib/hooks';
import { Empty, errMsg, Img, Seg, Skeletons, useToast } from '../ui';
import type { Item } from '../types';

export function ItemCard({ it }: { it: Item }) {
  const { fmt } = useMoney();
  return (
    <Link to={`/item/${it.id}`} className="glass card">
      <Img url={it.images[0]?.url} alt={it.title} />
      <div className="body">
        <h3 style={{ fontSize: 15 }}>{it.title}</h3>
        <div className="row" style={{ justifyContent: 'space-between' }}>
          <span className="price">{fmt(it.price)}</span>
          <span className="cap sub">{it.store ?? ''}</span>
        </div>
      </div>
    </Link>
  );
}

export default function BoardPage() {
  const { id = '' } = useParams();
  const nav = useNavigate();
  const board = useBoard(id);
  const [tab, setTab] = useState<'wishlist' | 'bought'>('wishlist');
  const items = useBoardItems(id, tab);
  const patch = usePatchBoard(id);
  const del = useDeleteBoard();
  const { totals } = useMoney();
  const [share, setShare] = useState(false);
  const toast = useToast();
  const b = board.data;

  if (board.isError) return <Empty title="Board not found" body={errMsg(board.error)} action={<Link className="btn" to="/">Back to boards</Link>} />;

  const copy = async () => {
    if (!b?.share_url) return;
    try { await navigator.clipboard.writeText(b.share_url); toast.show('Link copied'); } catch { toast.show('Copy failed — select the link instead'); }
  };

  return (
    <>
      <div className="pagehead">
        <Link to="/" className="btn glassy sm back" aria-label="Back to boards">←</Link>
        <div className="grow titlebox">
          <h1>{b ? `${b.emoji ? b.emoji + ' ' : ''}${b.name}` : '…'}</h1>
          {b && <p className="small sub">{b.item_count} items · {totals(b.totals)}</p>}
        </div>
        <div className="acts"><button className="btn glassy sm" onClick={() => setShare((v) => !v)}>Share</button>
        <Link className="btn sm" to={`/add?board=${id}`}>+ Add item</Link></div>
      </div>

      {share && b && (
        <div className="glass stack" style={{ padding: 20, marginBottom: 24 }}>
          <label className="row"><div className="grow"><b>Public link</b><p className="small sub">Anyone with the link can view this board.</p></div>
            <input type="checkbox" role="switch" checked={b.public} disabled={patch.isPending} onChange={(e) => patch.mutate({ public: e.target.checked })} style={{ width: 22, height: 22, accentColor: 'var(--accent)' }} /></label>
          <div className="divider" />
          <label className="row" style={{ opacity: b.public ? 1 : .5 }}><div className="grow"><b>Gift mode</b><p className="small sub">Friends can mark “I'll gift this” so nobody doubles up. You won't see who picked what.</p></div>
            <input type="checkbox" role="switch" checked={b.gift_mode} disabled={!b.public || patch.isPending} onChange={(e) => patch.mutate({ gift_mode: e.target.checked })} style={{ width: 22, height: 22, accentColor: 'var(--accent)' }} /></label>
          {b.public && b.share_url && (
            <div className="row wrapx">
              <input className="input grow" readOnly value={b.share_url} aria-label="Share link" onFocus={(e) => e.target.select()} />
              <button className="btn" onClick={copy}>Copy link</button>
            </div>
          )}
          {patch.isError && <p className="small danger">{errMsg(patch.error)}</p>}
          <div className="divider" />
          <button className="btn bad sm" style={{ alignSelf: 'flex-start' }} disabled={del.isPending} onClick={async () => {
            if (confirm(`Delete “${b.name}” and all ${b.item_count} items in it? This can't be undone.`)) {
              try { await del.mutateAsync(id); nav('/', { replace: true }); } catch (e) { toast.show(errMsg(e)); }
            }
          }}>Delete board</button>
        </div>
      )}

      <div style={{ marginBottom: 20 }}>
        <Seg value={tab} onChange={setTab} options={[{ value: 'wishlist', label: 'Wishlist' }, { value: 'bought', label: 'Bought' }]} />
      </div>
      {items.isLoading ? <Skeletons /> : items.data?.length ? (
        <div className="grid">{items.data.map((it) => <ItemCard key={it.id} it={it} />)}</div>
      ) : (
        <Empty title={tab === 'wishlist' ? 'Nothing here yet' : 'Nothing bought yet'} body={tab === 'wishlist' ? 'Paste a link or add something by hand.' : 'Items you mark as bought show up here.'} action={tab === 'wishlist' ? <Link className="btn" to={`/add?board=${id}`}>+ Add item</Link> : undefined} />
      )}
      {toast.node}
    </>
  );
}
