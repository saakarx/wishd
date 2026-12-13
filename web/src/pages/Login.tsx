import { GoogleLogin } from '@react-oauth/google';
import React, { useState } from 'react';
import { Navigate } from 'react-router-dom';
import { useAuth } from '../lib/auth';
import { errMsg } from '../ui';

const APPLE_ID = import.meta.env.VITE_APPLE_SERVICES_ID as string | undefined;
const APPLE_REDIRECT = import.meta.env.VITE_APPLE_REDIRECT_URI as string | undefined;

declare global {
  interface Window {
    AppleID?: { auth: { init: (c: any) => void; signIn: () => Promise<any> } };
  }
}

function loadApple(): Promise<void> {
  return new Promise((res, rej) => {
    if (window.AppleID) return res();
    const s = document.createElement('script');
    s.src = 'https://appleid.cdn-apple.com/appleauth/static/jsapi/appleid/1/en_US/appleid.auth.js';
    s.onload = () => res();
    s.onerror = () => rej(new Error("Couldn't load Apple sign-in"));
    document.head.appendChild(s);
  });
}

export default function Login() {
  const { status, signInWithGoogle, signInWithApple } = useAuth();
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  if (status === 'in') return <Navigate to="/" replace />;

  const apple = async () => {
    setErr(null);
    setBusy(true);
    try {
      await loadApple();
      const nonce = crypto.randomUUID().replace(/-/g, '');
      window.AppleID!.auth.init({ clientId: APPLE_ID, scope: 'name email', redirectURI: APPLE_REDIRECT, usePopup: true, nonce });
      const r = await window.AppleID!.auth.signIn();
      const n = r.user?.name;
      await signInWithApple(r.authorization.id_token, n ? `${n.firstName ?? ''} ${n.lastName ?? ''}`.trim() : null, nonce);
    } catch (e: any) {
      if (e?.error !== 'popup_closed_by_user' && e?.error !== 'user_cancelled_authorize') setErr(errMsg(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="wrap narrow" style={{ minHeight: '100vh', display: 'grid', alignContent: 'center' }}>
      <div className="hero" style={{ paddingTop: 0 }}>
        <div className="logo" style={{ fontSize: 28, marginBottom: 18 }}>wishd<i>.</i></div>
        <h1>Everything you want,<br /><b>one place.</b></h1>
        <p className="sub" style={{ margin: '14px auto 0', maxWidth: 420 }}>Save products from any store into boards, with photos, prices and links.</p>
      </div>
      <div className="glass stack" style={{ padding: 24, alignItems: 'center', marginTop: 16 }}>
        {/* color-scheme:light makes Google's iframe transparent (otherwise it paints a white box on our dark page) */}
        <div className="gbtn">
          <GoogleLogin
            theme="outline"
            shape="pill"
            size="large"
            text="continue_with"
            width="300"
            onSuccess={(c) => {
              setErr(null);
              if (!c.credential) return setErr("Google didn't return a sign-in token.");
              signInWithGoogle(c.credential).catch((e) => setErr(errMsg(e)));
            }}
            onError={() => setErr('Google sign-in failed. Allow pop-ups for this site and try again.')}
          />
        </div>
        {APPLE_ID && APPLE_REDIRECT && (
          <button className="btn glassy" style={{ width: 300 }} disabled={busy} onClick={apple}> Continue with Apple</button>
        )}
        {err && <p className="small danger" role="alert">{err}</p>}
        <p className="cap sub" style={{ textAlign: 'center' }}>We only use Google or Apple to know it's you. No passwords.</p>
      </div>
    </div>
  );
}
