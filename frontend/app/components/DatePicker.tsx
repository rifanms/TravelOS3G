'use client';

import React, { useState, useRef, useEffect } from 'react';
import { Calendar as CalendarIcon, ChevronLeft, ChevronRight, Check } from 'lucide-react';

interface DatePickerProps {
  label?: string;
  value: string; // ISO string 'YYYY-MM-DD'
  onChange: (date: string) => void;
  required?: boolean;
  className?: string;
}

const INDONESIAN_MONTHS = [
  'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
  'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'
];

const INDONESIAN_DAYS = ['Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Sab', 'Min'];

export default function DatePicker({
  label,
  value,
  onChange,
  required = false,
  className = '',
}: DatePickerProps) {
  const [isOpen, setIsOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  const parseISO = (str: string): Date => {
    if (!str) return new Date();
    const parts = str.split('-');
    if (parts.length === 3) {
      const y = parseInt(parts[0], 10);
      const m = parseInt(parts[1], 10) - 1;
      const d = parseInt(parts[2], 10);
      return new Date(y, m, d);
    }
    return new Date();
  };

  const selectedDate = value ? parseISO(value) : null;
  const [viewYear, setViewYear] = useState<number>(() => (selectedDate ? selectedDate.getFullYear() : new Date().getFullYear()));
  const [viewMonth, setViewMonth] = useState<number>(() => (selectedDate ? selectedDate.getMonth() : new Date().getMonth()));
  const [manualInput, setManualInput] = useState<string>('');

  // Keep view in sync when value changes externally
  useEffect(() => {
    if (value) {
      const d = parseISO(value);
      setViewYear(d.getFullYear());
      setViewMonth(d.getMonth());
      const dayStr = String(d.getDate()).padStart(2, '0');
      const monStr = String(d.getMonth() + 1).padStart(2, '0');
      setManualInput(`${dayStr}/${monStr}/${d.getFullYear()}`);
    }
  }, [value]);

  // Click outside to close
  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    }
    if (isOpen) {
      document.addEventListener('mousedown', handleClickOutside);
    }
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [isOpen]);

  // Format display text (e.g. "15 September 2026")
  const formatDisplay = (val: string) => {
    if (!val) return 'Pilih Tanggal (DD/MM/YYYY)';
    const d = parseISO(val);
    const day = d.getDate();
    const month = INDONESIAN_MONTHS[d.getMonth()];
    const year = d.getFullYear();
    return `${day} ${month} ${year}`;
  };

  const getDaysInMonth = (year: number, month: number) => {
    return new Date(year, month + 1, 0).getDate();
  };

  const getFirstDayOfMonth = (year: number, month: number) => {
    const day = new Date(year, month, 1).getDay();
    return day === 0 ? 6 : day - 1;
  };

  const prevMonth = () => {
    if (viewMonth === 0) {
      setViewMonth(11);
      setViewYear((y) => y - 1);
    } else {
      setViewMonth((m) => m - 1);
    }
  };

  const nextMonth = () => {
    if (viewMonth === 11) {
      setViewMonth(0);
      setViewYear((y) => y + 1);
    } else {
      setViewMonth((m) => m + 1);
    }
  };

  const handleSelectDay = (day: number) => {
    const formattedMonth = String(viewMonth + 1).padStart(2, '0');
    const formattedDay = String(day).padStart(2, '0');
    const isoString = `${viewYear}-${formattedMonth}-${formattedDay}`;
    onChange(isoString);
    setManualInput(`${formattedDay}/${formattedMonth}/${viewYear}`);
    setIsOpen(false);
  };

  const setPresetDaysFromNow = (daysToAdd: number) => {
    const target = new Date();
    target.setDate(target.getDate() + daysToAdd);
    const y = target.getFullYear();
    const m = String(target.getMonth() + 1).padStart(2, '0');
    const d = String(target.getDate()).padStart(2, '0');
    const isoString = `${y}-${m}-${d}`;
    onChange(isoString);
    setViewYear(y);
    setViewMonth(target.getMonth());
    setManualInput(`${d}/${m}/${y}`);
    setIsOpen(false);
  };

  const handleManualBlur = () => {
    const clean = manualInput.trim().replace(/[-.]/g, '/');
    const match = clean.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/);
    if (match) {
      const day = parseInt(match[1], 10);
      const month = parseInt(match[2], 10);
      const year = parseInt(match[3], 10);

      if (month >= 1 && month <= 12 && day >= 1 && day <= 31) {
        const iso = `${year}-${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
        onChange(iso);
        setViewYear(year);
        setViewMonth(month - 1);
        setManualInput(`${String(day).padStart(2, '0')}/${String(month).padStart(2, '0')}/${year}`);
      }
    }
  };

  const daysInMonth = getDaysInMonth(viewYear, viewMonth);
  const firstDay = getFirstDayOfMonth(viewYear, viewMonth);
  const totalSlots = Math.ceil((firstDay + daysInMonth) / 7) * 7;

  return (
    <div className={`relative ${className}`} ref={containerRef}>
      {label && (
        <label className="block text-xs font-semibold text-zinc-700 dark:text-zinc-300 mb-1 flex items-center justify-between">
          <span>{label}</span>
          <span className="text-[10px] text-blue-600 dark:text-blue-400 font-mono font-medium">DD/MM/YYYY</span>
        </label>
      )}

      {/* 3D Glass Trigger Card */}
      <button
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        className="w-full px-3 py-2.5 bg-white dark:bg-zinc-800/90 border border-zinc-300 dark:border-zinc-700 rounded-xl text-left shadow-sm hover:border-blue-500/80 focus:outline-none focus:ring-2 focus:ring-blue-500/30 transition-all flex items-center justify-between group cursor-pointer"
      >
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-blue-500 to-indigo-600 text-white flex items-center justify-center shadow-md shadow-blue-500/25 group-hover:scale-105 transition-transform flex-shrink-0">
            <CalendarIcon className="w-4 h-4" />
          </div>
          <div className="truncate">
            <div className={`text-sm font-semibold ${value ? 'text-zinc-900 dark:text-white' : 'text-zinc-400'}`}>
              {formatDisplay(value)}
            </div>
            {value && (
              <div className="text-[10px] text-zinc-500 dark:text-zinc-400 font-mono">
                {manualInput || value}
              </div>
            )}
          </div>
        </div>

        <div className="text-zinc-400 group-hover:text-blue-600 transition-colors pl-2 flex-shrink-0">
          <span className="text-xs font-medium bg-zinc-100 dark:bg-zinc-700 text-zinc-600 dark:text-zinc-300 px-2 py-0.5 rounded-md">
            Pilih
          </span>
        </div>
      </button>

      {/* Hidden input to satisfy form required constraint */}
      {required && (
        <input
          type="text"
          value={value}
          onChange={() => {}}
          required
          className="sr-only"
          tabIndex={-1}
        />
      )}

      {/* 3D Popover Calendar Dropdown */}
      {isOpen && (
        <div className="absolute z-50 mt-2 w-80 bg-white/95 dark:bg-zinc-900/95 backdrop-blur-xl rounded-2xl shadow-2xl border border-zinc-200/80 dark:border-zinc-700/80 p-4 transform-style-3d animate-in fade-in zoom-in-95 duration-150">
          {/* Calendar Header with 3D Navigation */}
          <div className="flex items-center justify-between mb-3 pb-2 border-b border-zinc-100 dark:border-zinc-800">
            <button
              type="button"
              onClick={prevMonth}
              className="p-1.5 rounded-lg hover:bg-zinc-100 dark:hover:bg-zinc-800 text-zinc-600 dark:text-zinc-300 transition-colors cursor-pointer"
              title="Bulan sebelumnya"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>

            <div className="text-center font-bold text-sm text-zinc-900 dark:text-white flex items-center gap-1.5">
              <span>{INDONESIAN_MONTHS[viewMonth]}</span>
              <span className="px-1.5 py-0.5 rounded bg-blue-50 dark:bg-blue-900/40 text-blue-600 dark:text-blue-400 text-xs font-bold">
                {viewYear}
              </span>
            </div>

            <button
              type="button"
              onClick={nextMonth}
              className="p-1.5 rounded-lg hover:bg-zinc-100 dark:hover:bg-zinc-800 text-zinc-600 dark:text-zinc-300 transition-colors cursor-pointer"
              title="Bulan berikutnya"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>

          {/* Quick Presets Row */}
          <div className="flex flex-wrap gap-1 mb-3">
            <button
              type="button"
              onClick={() => setPresetDaysFromNow(0)}
              className="px-2 py-0.5 text-[11px] font-medium rounded-md bg-zinc-100 hover:bg-blue-50 dark:bg-zinc-800 dark:hover:bg-zinc-700 text-zinc-700 dark:text-zinc-300 transition-colors cursor-pointer"
            >
              Hari Ini
            </button>
            <button
              type="button"
              onClick={() => setPresetDaysFromNow(1)}
              className="px-2 py-0.5 text-[11px] font-medium rounded-md bg-zinc-100 hover:bg-blue-50 dark:bg-zinc-800 dark:hover:bg-zinc-700 text-zinc-700 dark:text-zinc-300 transition-colors cursor-pointer"
            >
              Besok
            </button>
            <button
              type="button"
              onClick={() => setPresetDaysFromNow(3)}
              className="px-2 py-0.5 text-[11px] font-medium rounded-md bg-zinc-100 hover:bg-blue-50 dark:bg-zinc-800 dark:hover:bg-zinc-700 text-zinc-700 dark:text-zinc-300 transition-colors cursor-pointer"
            >
              +3 Hari
            </button>
            <button
              type="button"
              onClick={() => setPresetDaysFromNow(7)}
              className="px-2 py-0.5 text-[11px] font-medium rounded-md bg-zinc-100 hover:bg-blue-50 dark:bg-zinc-800 dark:hover:bg-zinc-700 text-zinc-700 dark:text-zinc-300 transition-colors cursor-pointer"
            >
              +1 Minggu
            </button>
          </div>

          {/* Weekday Names */}
          <div className="grid grid-cols-7 gap-1 text-center mb-1">
            {INDONESIAN_DAYS.map((d, idx) => (
              <div
                key={d}
                className={`text-[11px] font-bold py-1 ${idx >= 5 ? 'text-rose-500' : 'text-zinc-400'}`}
              >
                {d}
              </div>
            ))}
          </div>

          {/* Days Grid */}
          <div className="grid grid-cols-7 gap-1 text-center">
            {Array.from({ length: totalSlots }).map((_, index) => {
              const dayNumber = index - firstDay + 1;
              const isCurrentMonth = dayNumber > 0 && dayNumber <= daysInMonth;

              if (!isCurrentMonth) {
                return <div key={`empty-${index}`} className="h-8" />;
              }

              const isSelected =
                selectedDate &&
                selectedDate.getFullYear() === viewYear &&
                selectedDate.getMonth() === viewMonth &&
                selectedDate.getDate() === dayNumber;

              const isToday =
                new Date().getFullYear() === viewYear &&
                new Date().getMonth() === viewMonth &&
                new Date().getDate() === dayNumber;

              return (
                <button
                  key={`day-${dayNumber}`}
                  type="button"
                  onClick={() => handleSelectDay(dayNumber)}
                  className={`h-8 w-8 mx-auto rounded-lg text-xs font-semibold flex items-center justify-center transition-all cursor-pointer ${
                    isSelected
                      ? 'bg-gradient-to-tr from-blue-600 to-indigo-600 text-white shadow-md shadow-blue-500/30 scale-105 font-bold'
                      : isToday
                      ? 'border border-blue-500 text-blue-600 dark:text-blue-400 font-bold bg-blue-50/50 dark:bg-blue-900/20'
                      : 'text-zinc-700 dark:text-zinc-300 hover:bg-zinc-100 dark:hover:bg-zinc-800'
                  }`}
                >
                  {dayNumber}
                </button>
              );
            })}
          </div>

          {/* Manual Input Bar */}
          <div className="mt-3 pt-2.5 border-t border-zinc-100 dark:border-zinc-800 flex items-center gap-2">
            <span className="text-[11px] text-zinc-500 whitespace-nowrap font-medium">Ketik:</span>
            <input
              type="text"
              value={manualInput}
              onChange={(e) => setManualInput(e.target.value)}
              onBlur={handleManualBlur}
              onKeyDown={(e) => {
                if (e.key === 'Enter') {
                  e.preventDefault();
                  handleManualBlur();
                }
              }}
              placeholder="DD/MM/YYYY (contoh: 15/09/2026)"
              className="flex-1 px-2 py-1 text-xs border border-zinc-200 dark:border-zinc-700 rounded-md bg-zinc-50 dark:bg-zinc-800 text-zinc-900 dark:text-white font-mono focus:ring-1 focus:ring-blue-500 focus:outline-none"
            />
            <button
              type="button"
              onClick={handleManualBlur}
              className="p-1 rounded bg-blue-600 hover:bg-blue-700 text-white cursor-pointer"
              title="Terapkan tanggal"
            >
              <Check className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
