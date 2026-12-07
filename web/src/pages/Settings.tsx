import React, { useState } from 'react';
import { useAuth } from '../lib/auth';
import { COUNTRIES, CURRENCIES, detectCountry, detectCurrency } from '../lib/currency';
import { useBoards } from '../lib/hooks';
import { ACCENT_PRESETS, isHex, useTheme } from '../lib/theme';
import { Chip, errMsg, Field, Seg } from '../ui';
import type { ThemeMode } from '../types';

export default function Settings() {
  const { user, updateUser, signOut, deleteAccount } = useAuth();
  const { mode, setMode, accent, setAccent } = useTheme();
  const boards = useBoards();
  const [hex, setHex] = useState(accent);
  const [err, setErr] = useState<string | null>(null);
  const run = (p: Promise<unknown>) => { setErr(null); p.catch((e) => setErr(errMsg(e))); };
  const devCur = detectCurrency();
  const devCountry = detectCountry();

  return (
    <div className="stack" style={{ maxWidth: 640, margin: '0 auto', gap: 28 }}>
      <div className="row">
        <div style={{ width: 64, height: 64, borderRadius: '50%', background: 'var(--accent)', color: 'var(--on-accent)', display: 'grid', placeItems: 'center', font: '700 26px var(--display)' }} aria-hidden>{(user?.name ?? user?.email ?? 'W')[0].toUpperCase()}</div>
        <div className="grow"><h2>{user?.name ?? 'Your profile'}</h2><p className="small sub">{user?.email}</p></div>
      </div>
      <div className="glass row" style={{ padding: 16, justifyContent: 'space-around', textAlign: 'center' }}>
        {[['Boards', boards.data?.length ?? 0], ['Items', boards.data?.reduce((n, b) => n + b.item_count, 0) ?? 0], ['Bought', boards.data?.reduce((n, b) => n + b.bought_count, 0) ?? 0]].map(([l, v]) => (
          <div key={l as string}><h2>{v}</h2><p className="cap sub">{l}</p></div>
        ))}
      </div>

      <section className="stack" style={{ gap: 10 }}>
        <h3>Theme</h3>
        <Seg<ThemeMode> value={mode} onChange={(m) => { setMode(m); run(updateUser({ theme: m })); }} options={[{ value: 'light', label: 'Light' }, { value: 'dark', label: 'Dark' }, { value: 'system', label: 'System' }]} />
      </section>

      <section className="stack" style={{ gap: 10 }}>
        <h3>Accent colour</h3>
        <div className="row wrapx" style={{ gap: 14 }}>
          {ACCENT_PRESETS.map((p) => (
            <button key={p.value} className={`swatch${p.value.toLowerCase() === accent.toLowerCase() ? ' on' : ''}`} style={{ background: p.value, color: p.value }} aria-label={p.name} aria-pressed={p.value.toLowerCase() === accent.toLowerCase()} onClick={() => { setAccent(p.value); setHex(p.value); run(updateUser({ accent: p.value })); }} />
          ))}
        </div>
        <Field label="Custom colour" value={hex} maxLength={7} placeholder="#C6F432" onChange={(e) => {
          const v = e.target.value; setHex(v);
          if (isHex(v)) { setAccent(v); run(updateUser({ accent: v })); }
        }} />
      </section>

      <section className="stack" style={{ gap: 10 }}>
        <h3>Currency</h3>
        <p className="small sub">Prices are shown in this currency. Items saved in another currency are converted with daily exchange rates.</p>
        {devCur !== user?.currency && (
          <button className="btn glassy" style={{ alignSelf: 'flex-start' }} onClick={() => run(updateUser({ currency: devCur, ...(devCountry ? { country: devCountry } : {}) }))}>
            Use my region: {devCountry ? `${COUNTRIES[devCountry]?.name} · ` : ''}{devCur}
          </button>
        )}
        <div className="chips">{CURRENCIES.map((c) => <Chip key={c.code} on={user?.currency === c.code} onClick={() => run(updateUser({ currency: c.code }))}>{c.symbol} {c.code}</Chip>)}</div>
      </section>

      {err && <p className="small danger" role="alert">{err}</p>}
      <div className="divider" />
      <div className="row wrapx">
        <button className="btn glassy" onClick={signOut}>Sign out</button>
        <button className="btn bad" onClick={() => { if (confirm('Delete your account? This permanently deletes your boards, items and photos.')) run(deleteAccount()); }}>Delete account</button>
      </div>
    </div>
  );
}
