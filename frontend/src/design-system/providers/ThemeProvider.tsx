import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';

type Theme = 'light' | 'dark';
type Density = 'comfortable' | 'compact';
type Brand = 'default' | 'emerald' | 'sunset';

interface ThemeContextValue {
  theme: Theme;
  density: Density;
  brand: Brand;
  setTheme: (theme: Theme) => void;
  toggleTheme: () => void;
  setDensity: (density: Density) => void;
  toggleDensity: () => void;
  setBrand: (brand: Brand) => void;
}

const ThemeContext = createContext<ThemeContextValue | undefined>(undefined);

const STORAGE_KEYS = {
  theme: 'ds.theme',
  density: 'ds.density',
  brand: 'ds.brand',
} as const;

interface ThemeProviderProps {
  children: ReactNode;
  defaultTheme?: Theme;
  defaultDensity?: Density;
  defaultBrand?: Brand;
}

export function ThemeProvider({
  children,
  defaultTheme = 'dark',
  defaultDensity = 'comfortable',
  defaultBrand = 'default',
}: ThemeProviderProps) {
  const [theme, setThemeState] = useState<Theme>(defaultTheme);
  const [density, setDensityState] = useState<Density>(defaultDensity);
  const [brand, setBrandState] = useState<Brand>(defaultBrand);
  const [hydrated, setHydrated] = useState(false);

  // Hydrate from localStorage on mount (client-only).
  useEffect(() => {
    if (typeof window === 'undefined') return;
    const stored = {
      theme: (window.localStorage.getItem(STORAGE_KEYS.theme) as Theme | null) ?? defaultTheme,
      density:
        (window.localStorage.getItem(STORAGE_KEYS.density) as Density | null) ?? defaultDensity,
      brand: (window.localStorage.getItem(STORAGE_KEYS.brand) as Brand | null) ?? defaultBrand,
    };
    setThemeState(stored.theme);
    setDensityState(stored.density);
    setBrandState(stored.brand);
    setHydrated(true);
  }, [defaultTheme, defaultDensity, defaultBrand]);

  // Sync to <html>.
  useEffect(() => {
    const root = document.documentElement;
    root.classList.toggle('dark', theme === 'dark');
    root.dataset.density = density;
    if (brand === 'default') {
      delete root.dataset.brand;
    } else {
      root.dataset.brand = brand;
    }
    root.style.colorScheme = theme;
  }, [theme, density, brand]);

  const setTheme = useCallback((next: Theme) => {
    setThemeState(next);
    if (typeof window !== 'undefined') window.localStorage.setItem(STORAGE_KEYS.theme, next);
  }, []);

  const setDensity = useCallback((next: Density) => {
    setDensityState(next);
    if (typeof window !== 'undefined') window.localStorage.setItem(STORAGE_KEYS.density, next);
  }, []);

  const setBrand = useCallback((next: Brand) => {
    setBrandState(next);
    if (typeof window !== 'undefined') window.localStorage.setItem(STORAGE_KEYS.brand, next);
  }, []);

  const toggleTheme = useCallback(() => {
    setTheme(theme === 'dark' ? 'light' : 'dark');
  }, [theme, setTheme]);

  const toggleDensity = useCallback(() => {
    setDensity(density === 'comfortable' ? 'compact' : 'comfortable');
  }, [density, setDensity]);

  const value = useMemo<ThemeContextValue>(
    () => ({
      theme,
      density,
      brand,
      setTheme,
      toggleTheme,
      setDensity,
      toggleDensity,
      setBrand,
    }),
    [theme, density, brand, setTheme, toggleTheme, setDensity, toggleDensity, setBrand],
  );

  // Render children even before hydration so SSR markup matches; the
  // <html> sync runs once we mount.
  void hydrated;

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export function useDesignSystem() {
  const ctx = useContext(ThemeContext);
  if (!ctx) {
    throw new Error('useDesignSystem must be used inside <ThemeProvider>');
  }
  return ctx;
}
