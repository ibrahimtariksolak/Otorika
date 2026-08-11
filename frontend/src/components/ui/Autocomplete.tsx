"use client";

import { useEffect, useMemo, useRef, useState } from "react";

interface AutocompleteProps {
  label: string;
  value: string;
  onChange: (value: string) => void;
  suggestions: string[];
  placeholder?: string;
  required?: boolean;
  /**
   * Kademeli seçimde üst seviye boşken alt seviye kapatılır: marka
   * seçilmeden model listesi anlamsızdır ve boş liste kullanıcıya hata
   * gibi görünür.
   */
  disabled?: boolean;
}

export function Autocomplete({
  label,
  value,
  onChange,
  suggestions,
  placeholder,
  required,
  disabled = false,
}: AutocompleteProps) {
  const [open, setOpen] = useState(false);
  const [highlight, setHighlight] = useState(0);
  const wrapperRef = useRef<HTMLDivElement>(null);
  const listRef = useRef<HTMLUListElement>(null);

  // Liste KIRPILMAZ: kullanıcı aradığı markayı/motoru görebilmeli.
  // Eskiden ilk 8 kayıtla sınırlıydı ve "Volkswagen" gibi alfabenin
  // sonundaki markalar hiç görünmüyordu. Uzun listeyi aşağıdaki
  // max-height + kaydırma çözer.
  const filtered = useMemo(() => {
    const q = value.trim().toLocaleLowerCase("tr");
    if (!q) return suggestions;
    return suggestions
      .filter((s) => s.toLocaleLowerCase("tr").includes(q))
      .sort((a, b) => {
        const aStarts = a.toLocaleLowerCase("tr").startsWith(q) ? 0 : 1;
        const bStarts = b.toLocaleLowerCase("tr").startsWith(q) ? 0 : 1;
        return aStarts - bStarts;
      });
  }, [value, suggestions]);

  useEffect(() => {
    function onClickOutside(e: MouseEvent) {
      if (wrapperRef.current && !wrapperRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", onClickOutside);
    return () => document.removeEventListener("mousedown", onClickOutside);
  }, []);

  // Liste artık kırpılmadığı için klavyeyle aşağı inerken seçili öğe
  // görünür alanın dışına çıkabiliyor; onu görünüre kaydırıyoruz.
  useEffect(() => {
    if (!open) return;
    const item = listRef.current?.children[highlight] as HTMLElement | undefined;
    item?.scrollIntoView({ block: "nearest" });
  }, [highlight, open]);

  function select(v: string) {
    onChange(v);
    setOpen(false);
  }

  function onKeyDown(e: React.KeyboardEvent) {
    if (!open || filtered.length === 0) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setHighlight((h) => Math.min(h + 1, filtered.length - 1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setHighlight((h) => Math.max(h - 1, 0));
    } else if (e.key === "Enter" && open) {
      e.preventDefault();
      select(filtered[highlight]);
    } else if (e.key === "Escape") {
      setOpen(false);
    }
  }

  return (
    <div className="relative flex flex-col gap-1.5" ref={wrapperRef}>
      <label className="text-sm font-medium text-foreground">{label}</label>
      <input
        value={value}
        required={required}
        disabled={disabled}
        placeholder={placeholder}
        onChange={(e) => {
          onChange(e.target.value);
          setHighlight(0);
          setOpen(true);
        }}
        onFocus={() => !disabled && setOpen(true)}
        onKeyDown={onKeyDown}
        className="rounded-lg border border-border bg-surface-sunken px-3.5 py-2.5 text-sm shadow-[inset_0_1px_2px_rgba(0,0,0,0.3)] outline-none transition-all focus:border-brand focus:shadow-[inset_0_1px_2px_rgba(0,0,0,0.3),0_0_0_3px_rgba(0,227,160,0.15)] disabled:cursor-not-allowed disabled:opacity-50"
        autoComplete="off"
      />
      {open && !disabled && filtered.length > 0 && (
        <ul
          ref={listRef}
          className="absolute top-full mt-1 w-full z-50 rounded-lg border border-border bg-surface-raised shadow-lg py-1 max-h-72 overflow-y-auto"
        >
          {filtered.map((item, i) => (
            <li key={item}>
              <button
                type="button"
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => select(item)}
                className={`w-full text-left px-3.5 py-2 text-sm transition-colors ${
                  i === highlight ? "bg-brand/10 text-brand" : "hover:bg-surface-muted"
                }`}
              >
                {item}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
