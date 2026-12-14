import React, { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { cdn } from '../lib/api';
import { useBought, useDeleteItem, useItem, useMoney } from '../lib/hooks';
import { Empty, errMsg } from '../ui';

export default function ItemPage() {
  const { id = '' } = useParams();
  const nav = useNavigate();
  const q = useItem(id);
  const bought = useBought();
  const del = useDeleteItem();
  const { fmt } = useMoney();
  const [pic, setPic] = useState(0);
  const [err, setErr] = useState<string | null>(null);
  const it = q.data;
  if (q.isError) return <Empty title="Item not found" body={errMsg(q.error)} action={<Link className="btn" to="/">Back</Link>} />;
  if (!it) return <div className="skel" style={{ height: 420 }} />;
  const done = it.status === 'bought';
  return (
    <>
      <div className="pagehead"><Link to={`/board/${it.board_id}`} className="btn glassy sm" aria-label="Back to board">←</Link></div>
      <div className="detail">
        <div className="stack" style={{ gap: 12 }}>
          {it.images.length ? <img className="main" src={cdn(it.images[pic]?.url ?? it.images[0].url, 900, 900)} alt={it.title} /> : <div className="ph" style={{ borderRadius: 22 }}>🛍️</div>}
          {it.images.length > 1 && <div className="thumbs">{it.images.map((im, i) => (
            <button key={im.url} className="thumb" aria-label={`Photo ${i + 1}`} onClick={() => setPic(i)} style={{ outline: i === pic ? '2px solid var(--accent)' : 'none', borderRadius: 18 }}><img src={cdn(im.url, 160, 160)} alt="" /></button>
          ))}</div>}
        </div>
        <div className="stack">
          <div>
            {it.store && <span className="badge">{it.store}</span>}
            <h1 style={{ marginTop: 8 }}>{it.title}</h1>
            <p className="price" style={{ fontSize: 28, marginTop: 6 }}>{fmt(it.price)}</p>
          </div>
          {it.description && <p>{it.description}</p>}
          {it.notes && <div className="glass" style={{ padding: 16 }}><p className="cap sub">Notes</p><p style={{ whiteSpace: 'pre-wrap' }}>{it.notes}</p></div>}
          <p className="small sub">Priority: {it.priority === 'must' ? 'Must have' : it.priority === 'want' ? 'Want' : 'Maybe'}</p>
          <div className="row wrapx actions">
            {it.url && <a className="btn" href={it.url} target="_blank" rel="noopener noreferrer nofollow">Open in store ↗</a>}
            <button className="btn glassy" disabled={bought.isPending} onClick={() => bought.mutate({ id, bought: !done }, { onError: (e) => setErr(errMsg(e)) })}>{done ? 'Move back to wishlist' : 'Mark as bought'}</button>
            <Link className="btn glassy" to={`/add?item=${id}`}>Edit</Link>
            <button className="btn bad" disabled={del.isPending} onClick={async () => {
              if (!confirm('Delete this item?')) return;
              try { await del.mutateAsync(id); nav(`/board/${it.board_id}`, { replace: true }); } catch (e) { setErr(errMsg(e)); }
            }}>Delete</button>
          </div>
          {err && <p className="small danger" role="alert">{err}</p>}
        </div>
      </div>
    </>
  );
}
