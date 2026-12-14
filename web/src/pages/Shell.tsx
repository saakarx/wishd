import React from 'react';
import { Link, NavLink, Navigate, Outlet } from 'react-router-dom';
import { useAuth } from '../lib/auth';

const I = ({ d }: { d: string }) => (
  <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={d} /></svg>
);
const ICON = {
  home: 'M3 11.5 12 4l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z',
  search: 'M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zm9 16-4-4',
  plus: 'M12 5v14M5 12h14',
  user: 'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zm-7 9a7 7 0 0 1 14 0',
};

export default function Shell() {
  const { status, user } = useAuth();
  if (status === 'loading') return <div className="wrap"><div className="skel" style={{ height: 60, marginTop: 12 }} /></div>;
  if (status === 'out') return <Navigate to="/login" replace />;
  const cls = ({ isActive }: { isActive: boolean }) => `navlink${isActive ? ' on' : ''}`;
  const tab = ({ isActive }: { isActive: boolean }) => `tab${isActive ? ' on' : ''}`;
  return (
    <>
      <nav className="nav glass" aria-label="Main">
        <Link to="/" className="logo">wishd<i>.</i></Link>
        <NavLink to="/" end className={cls}>Boards</NavLink>
        <NavLink to="/search" className={cls}>Search</NavLink>
        <NavLink to="/settings" className={cls}>{user?.name?.split(' ')[0] ?? 'Settings'}</NavLink>
        <Link to="/add" className="btn sm">+ Add</Link>
      </nav>
      <header className="mbar">
        <Link to="/" className="logo">wishd<i>.</i></Link>
      </header>
      <main className="wrap"><Outlet /></main>
      <nav className="tabbar glass" aria-label="Main">
        <NavLink to="/" end className={tab}><I d={ICON.home} /><span>Boards</span></NavLink>
        <NavLink to="/search" className={tab}><I d={ICON.search} /><span>Search</span></NavLink>
        <Link to="/add" className="tab fab" aria-label="Add item"><I d={ICON.plus} /></Link>
        <NavLink to="/settings" className={tab}><I d={ICON.user} /><span>Profile</span></NavLink>
      </nav>
    </>
  );
}
