import React, { createContext, useCallback, useContext, useMemo } from "react";
import { ru } from "./ru.js";

const I18nContext = createContext({
  locale: "ru",
  t: (key) => key,
});

const catalogs = { ru };

export function I18nProvider({ children, locale = "ru" }) {
  const t = useCallback(
    (key, vars) => {
      const table = catalogs[locale] || catalogs.ru;
      let s = table[key] ?? key;
      if (vars && typeof s === "string") {
        Object.entries(vars).forEach(([k, v]) => {
          s = s.replace(`{${k}}`, String(v));
        });
      }
      return s;
    },
    [locale]
  );

  const value = useMemo(() => ({ locale, t }), [locale, t]);
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n() {
  return useContext(I18nContext);
}
