import React from 'react';
import { Link, NavLink, Navigate, Outlet } from 'react-router-dom';
import { useAuth } from '../lib/auth';

export default function Shell() {
  const { status, user } = useAuth();
  if (status === 'loading') return <div className="wrap"><div className="skel" style={{ height: 60, marginTop: 12 }} /></div>;
  if (status === 'out') return <Navigate to="/login" replace />;
  return (
    <>
      <nav className="nav glass" aria-label="Main">
        <Link to="/" className="logo">wishd<i>.</i></Link>
        <NavLink to="/" end className={({ isActive }) => `navlink${isActive ? ' on' : ''}`}>Boards</NavLink>
        <NavLink to="/search" className={({ isActive }) => `navlink${isActive ? ' on' : ''}`}>Search</NavLink>
        <NavLink to="/settings" className={({ isActive }) => `navlink${isActive ? ' on' : ''}`}>{user?.name?.split(' ')[0] ?? 'Settings'}</NavLink>
        <Link to="/add" className="btn sm">+ Add</Link>
      </nav>
      <main className="wrap"><Outlet /></main>
    </>
  );
}
