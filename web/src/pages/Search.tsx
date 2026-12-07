import React, { useEffect, useState } from 'react';
import { useSearch } from '../lib/hooks';
import { Empty, Skeletons } from '../ui';
import { ItemCard } from './BoardPage';

export default function Search() {
  const [q, setQ] = useState('');
  const [dq, setDq] = useState('');
  useEffect(() => { const t = setTimeout(() => setDq(q.trim()), 300); return () => clearTimeout(t); }, [q]);
  const res = useSearch(dq);
  return (
    <>
      <h1 style={{ marginBottom: 16 }}>Search</h1>
      <input className="input" type="search" autoFocus placeholder="Search your wishlist" aria-label="Search" value={q} onChange={(e) => setQ(e.target.value)} style={{ marginBottom: 24 }} />
      {!dq ? <Empty title="Find anything you saved" body="Search by name, notes or store." />
        : res.isLoading ? <Skeletons n={3} />
        : res.data?.length ? <div className="grid">{res.data.map((it) => <ItemCard key={it.id} it={it} />)}</div>
        : <Empty title="No matches" body={`Nothing in your boards matches “${dq}”.`} />}
    </>
  );
}
