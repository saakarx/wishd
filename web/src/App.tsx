import { GoogleOAuthProvider } from '@react-oauth/google';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './lib/auth';
import { ThemeProvider } from './lib/theme';
import BoardPage from './pages/BoardPage';
import Dashboard from './pages/Dashboard';
import ItemForm from './pages/ItemForm';
import ItemPage from './pages/ItemPage';
import Login from './pages/Login';
import PublicBoard from './pages/PublicBoard';
import Search from './pages/Search';
import Settings from './pages/Settings';
import Shell from './pages/Shell';

const qc = new QueryClient({ defaultOptions: { queries: { staleTime: 30_000, retry: 1, refetchOnWindowFocus: false } } });

export default function App() {
  return (
    <GoogleOAuthProvider clientId={(import.meta.env.VITE_GOOGLE_CLIENT_ID as string) ?? ''}>
      <QueryClientProvider client={qc}>
        <ThemeProvider>
          <BrowserRouter>
            <AuthProvider>
              <Routes>
                <Route path="/login" element={<Login />} />
                <Route path="/b/:slug" element={<PublicBoard />} />
                <Route element={<Shell />}>
                  <Route index element={<Dashboard />} />
                  <Route path="board/:id" element={<BoardPage />} />
                  <Route path="item/:id" element={<ItemPage />} />
                  <Route path="add" element={<ItemForm />} />
                  <Route path="search" element={<Search />} />
                  <Route path="settings" element={<Settings />} />
                </Route>
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </AuthProvider>
          </BrowserRouter>
        </ThemeProvider>
      </QueryClientProvider>
    </GoogleOAuthProvider>
  );
}
