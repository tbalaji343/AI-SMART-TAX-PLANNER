import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api, getToken, setToken } from '../lib/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadSession = useCallback(async () => {
    const token = getToken();
    if (!token) {
      setUser(null);
      setProfile(null);
      setLoading(false);
      return;
    }
    try {
      const [meData, profData] = await Promise.all([api.me(), api.getProfile()]);
      setUser(meData);
      setProfile(profData);
    } catch {
      setToken('');
      setUser(null);
      setProfile(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSession();
    const onUnauthorized = () => {
      setToken('');
      setUser(null);
      setProfile(null);
    };
    window.addEventListener('smarttax:unauthorized', onUnauthorized);
    return () => window.removeEventListener('smarttax:unauthorized', onUnauthorized);
  }, [loadSession]);

  const login = async (email, password) => {
    const res = await api.login({ email, password });
    setToken(res.access_token);
    setUser(res.user);
    const prof = await api.getProfile();
    setProfile(prof);
    return res;
  };

  const register = async (payload) => {
    const res = await api.register(payload);
    setToken(res.access_token);
    setUser(res.user);
    const prof = await api.getProfile();
    setProfile(prof);
    return res;
  };

  const logout = () => {
    setToken('');
    setUser(null);
    setProfile(null);
  };

  const refreshProfile = async () => {
    if (!getToken()) return null;
    const prof = await api.getProfile();
    setProfile(prof);
    setUser((prev) => (prev ? { ...prev, full_name: prof.full_name } : prev));
    return prof;
  };

  return (
    <AuthContext.Provider
      value={{ user, profile, loading, login, register, logout, refreshProfile }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
