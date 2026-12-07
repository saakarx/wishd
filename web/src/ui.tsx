import React, { useEffect, useState } from 'react';
import { cdn } from './lib/api';

export function Field({ label, hint, ...p }: { label: string; hint?: string } & React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <label className="field">
      <span>{label}{hint ? <em style={{ fontStyle: 'normal', fontWeight: 400 }}>{hint}</em> : null}</span>
      <input className="input" {...p} />
    </label>
  );
}
export function Area({ label, hint, ...p }: { label: string; hint?: string } & React.TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <label className="field">
      <span>{label}{hint ? <em style={{ fontStyle: 'normal', fontWeight: 400 }}>{hint}</em> : null}</span>
      <textarea className="input" {...p} />
    </label>
  );
}
export function Seg<T extends string>({ value, onChange, options }: { value: T; onChange: (v: T) => void; options: { value: T; label: string }[] }) {
  return (
    <div className="seg" role="radiogroup">
      {options.map((o) => (
        <button key={o.value} type="button" role="radio" aria-checked={value === o.value} className={value === o.value ? 'on' : ''} onClick={() => onChange(o.value)}>{o.label}</button>
      ))}
    </div>
  );
}
export function Chip({ on, children, onClick }: { on?: boolean; children: React.ReactNode; onClick?: () => void }) {
  return <button type="button" className={`chip${on ? ' on' : ''}`} aria-pressed={!!on} onClick={onClick}>{children}</button>;
}
export function Img({ url, w = 480, alt = '' }: { url?: string; w?: number; alt?: string }) {
  if (!url) return <div className="ph" aria-hidden>🛍️</div>;
  return <img className="img" src={cdn(url, w, w)} alt={alt} loading="lazy" />;
}
export function Skeletons({ n = 4, h = 280 }: { n?: number; h?: number }) {
  return <div className="grid">{Array.from({ length: n }, (_, i) => <div key={i} className="skel" style={{ height: h }} />)}</div>;
}
export function Empty({ title, body, action }: { title: string; body?: string; action?: React.ReactNode }) {
  return (
    <div className="empty">
      <h3>{title}</h3>
      {body && <p>{body}</p>}
      {action && <div style={{ marginTop: 16 }}>{action}</div>}
    </div>
  );
}
export function useToast() {
  const [msg, setMsg] = useState<string | null>(null);
  useEffect(() => {
    if (!msg) return;
    const t = setTimeout(() => setMsg(null), 2000);
    return () => clearTimeout(t);
  }, [msg]);
  return { show: setMsg, node: msg ? <div className="toast glass" role="status">{msg}</div> : null };
}
export const errMsg = (e: unknown) => (e instanceof Error ? e.message : 'Something went wrong');
