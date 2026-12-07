import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { cdn } from '../lib/api';
import { useBoards, useCreateBoard, useMoney } from '../lib/hooks';
import type { Board } from '../types';
import { Empty, errMsg, Skeletons } from '../ui';

export function BoardCard({ b }: { b: Board }) {
  const { totals } = useMoney();
  return (
    <Link to={`/board/${b.id}`} className="glass card">
      {b.previews.length ? (
        <div className="mosaic">
          {b.previews.slice(0, 4).map((u) => <img key={u} src={cdn(u, 300, 300)} alt="" loading="lazy" />)}
        </div>
      ) : <div className="ph">{b.emoji ?? '✨'}</div>}
      <div className="body">
        <h3>{b.emoji ? `${b.emoji} ` : ''}{b.name}</h3>
        <p className="cap sub">{b.item_count} item{b.item_count === 1 ? '' : 's'}{b.item_count ? ` · ${totals(b.totals)}` : ''}</p>
        {b.public && <span className="badge">Shared</span>}
      </div>
    </Link>
  );
}

export default function Dashboard() {
  const nav = useNavigate();
  const boards = useBoards();
  const create = useCreateBoard();
  const [link, setLink] = useState('');
  const [name, setName] = useState('');
  const [adding, setAdding] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  return (
    <>
      <form className="glass paste" onSubmit={(e) => { e.preventDefault(); if (link.trim()) nav(`/add?url=${encodeURIComponent(link.trim())}`); }}>
        <input className="input grow" type="url" inputMode="url" placeholder="Paste a product link — we'll fetch the photo, name and price" aria-label="Product link" value={link} onChange={(e) => setLink(e.target.value)} />
        <button className="btn" disabled={!link.trim()}>Fetch</button>
      </form>

      <div className="pagehead" style={{ marginTop: 32 }}>
        <h1 className="grow">Your boards</h1>
        <button className="btn glassy" onClick={() => setAdding((v) => !v)}>{adding ? 'Cancel' : '+ New board'}</button>
      </div>

      {adding && (
        <form className="glass row wrapx" style={{ padding: 12, marginBottom: 20 }} onSubmit={async (e) => {
          e.preventDefault();
          if (!name.trim()) return;
          setErr(null);
          try {
            const b = await create.mutateAsync({ name: name.trim() });
            setName(''); setAdding(false); nav(`/board/${b.id}`);
          } catch (x) { setErr(errMsg(x)); }
        }}>
          <input className="input grow" autoFocus maxLength={60} placeholder="Board name — Birthday, Home, Tech…" aria-label="Board name" value={name} onChange={(e) => setName(e.target.value)} />
          <button className="btn" disabled={create.isPending || !name.trim()}>Create</button>
          {err && <p className="small danger" style={{ width: '100%' }}>{err}</p>}
        </form>
      )}

      {boards.isLoading ? <Skeletons /> : boards.isError ? (
        <Empty title="Couldn't load your boards" body={errMsg(boards.error)} action={<button className="btn" onClick={() => boards.refetch()}>Try again</button>} />
      ) : boards.data?.length ? (
        <div className="grid">{boards.data.map((b) => <BoardCard key={b.id} b={b} />)}</div>
      ) : (
        <Empty title="No boards yet" body="Make one for each thing you're saving up for." action={<button className="btn" onClick={() => setAdding(true)}>Create your first board</button>} />
      )}
    </>
  );
}
