// frontend/src/utils/storage.ts

import { STORAGE_KEYS } from './constants';

// Set item with expiry
export const setItem = <T>(key: string, value: T, expiryMinutes?: number): void => {
  const item = {
    value,
    expiry: expiryMinutes ? Date.now() + expiryMinutes * 60 * 1000 : null,
  };
  localStorage.setItem(key, JSON.stringify(item));
};

// Get item
export const getItem = <T>(key: string): T | null => {
  const itemStr = localStorage.getItem(key);
  if (!itemStr) return null;
  
  try {
    const item = JSON.parse(itemStr);
    if (item.expiry && Date.now() > item.expiry) {
      localStorage.removeItem(key);
      return null;
    }
    return item.value as T;
  } catch {
    return null;
  }
};

// Remove item
export const removeItem = (key: string): void => {
  localStorage.removeItem(key);
};

// Clear all app data
export const clearAppData = (): void => {
  Object.values(STORAGE_KEYS).forEach(key => {
    if (typeof key === 'string') {
      localStorage.removeItem(key);
    }
  });
};

// Store auth tokens
export const setAuthTokens = (accessToken: string, refreshToken: string): void => {
  setItem(STORAGE_KEYS.ACCESS_TOKEN, accessToken, 30); // 30 minutes
  setItem(STORAGE_KEYS.REFRESH_TOKEN, refreshToken, 7 * 24 * 60); // 7 days
};

// Get auth tokens
export const getAuthTokens = (): { accessToken: string | null; refreshToken: string | null } => {
  return {
    accessToken: getItem<string>(STORAGE_KEYS.ACCESS_TOKEN),
    refreshToken: getItem<string>(STORAGE_KEYS.REFRESH_TOKEN),
  };
};

// Clear auth tokens
export const clearAuthTokens = (): void => {
  removeItem(STORAGE_KEYS.ACCESS_TOKEN);
  removeItem(STORAGE_KEYS.REFRESH_TOKEN);
  removeItem(STORAGE_KEYS.USER);
};

// Store user
export const setUser = <T>(user: T): void => {
  setItem(STORAGE_KEYS.USER, user);
};

// Get user
export const getUser = <T>(): T | null => {
  return getItem<T>(STORAGE_KEYS.USER);
};

// Store theme preference
export const setTheme = (theme: string): void => {
  setItem(STORAGE_KEYS.THEME, theme);
};

// Get theme preference
export const getTheme = (): string | null => {
  return getItem<string>(STORAGE_KEYS.THEME);
};

// Store language preference
export const setLanguage = (language: string): void => {
  setItem(STORAGE_KEYS.LANGUAGE, language);
};

// Get language preference
export const getLanguage = (): string | null => {
  return getItem<string>(STORAGE_KEYS.LANGUAGE);
};

// Save code to localStorage
export const saveCode = (problemId: number, code: string): void => {
  setItem(`${STORAGE_KEYS.CODE_PREFIX}${problemId}`, code);
};

// Load saved code
export const loadCode = (problemId: number): string | null => {
  return getItem<string>(`${STORAGE_KEYS.CODE_PREFIX}${problemId}`);
};

// Clear saved code
export const clearCode = (problemId: number): void => {
  removeItem(`${STORAGE_KEYS.CODE_PREFIX}${problemId}`);
};