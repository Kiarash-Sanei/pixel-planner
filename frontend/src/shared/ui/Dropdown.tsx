'use client';

import { useEffect, useId, useRef, useState, type KeyboardEvent } from 'react';
import { Check, ChevronDown } from './icons';

type Props<T extends string> = {
  label: string;
  value: T;
  options: Record<T, string>;
  onChange: (value: T) => void;
};

/** A select in the site's own style. Focus stays on the button; arrow keys move through the list. */
export default function Dropdown<T extends string>({ label, value, options, onChange }: Props<T>) {
  const id = useId();
  const values = Object.keys(options) as T[];
  const [open, setOpen] = useState(false);
  const [current, setCurrent] = useState(0);
  const list = useRef<HTMLUListElement>(null);

  useEffect(() => { if (open) list.current?.scrollIntoView({ block: 'nearest' }); }, [open]);

  const show = () => {
    setCurrent(Math.max(0, values.indexOf(value)));
    setOpen(true);
  };
  const pick = (next: T) => {
    onChange(next);
    setOpen(false);
  };

  const onKeyDown = (event: KeyboardEvent) => {
    const { key } = event;
    if (!open) {
      if (key !== 'ArrowDown' && key !== 'ArrowUp') return;
      show();
    } else if (key === 'Tab') {
      return setOpen(false);
    } else if (key === 'Escape') {
      setOpen(false); // Only the list; preventDefault keeps the dialog open.
    } else if (key === 'Enter' || key === ' ') {
      pick(values[current]);
    } else if (key === 'ArrowDown') {
      setCurrent(Math.min(values.length - 1, current + 1));
    } else if (key === 'ArrowUp') {
      setCurrent(Math.max(0, current - 1));
    } else if (key === 'Home') {
      setCurrent(0);
    } else if (key === 'End') {
      setCurrent(values.length - 1);
    } else {
      return;
    }
    event.preventDefault();
  };

  return (
    <div className="dropdown">
      <span id={`${id}-label`} className="dropdown-label">{label}</span>
      <button type="button" role="combobox" className="dropdown-button" aria-haspopup="listbox" aria-expanded={open}
        aria-controls={`${id}-list`} aria-labelledby={`${id}-label ${id}-value`}
        aria-activedescendant={open ? `${id}-${current}` : undefined}
        onClick={() => (open ? setOpen(false) : show())} onKeyDown={onKeyDown} onBlur={() => setOpen(false)}>
        <span id={`${id}-value`}>{options[value]}</span>
        <ChevronDown />
      </button>
      {open && (
        <ul ref={list} id={`${id}-list`} role="listbox" aria-labelledby={`${id}-label`} className="menu dropdown-list">
          {values.map((item, index) => (
            <li key={item} id={`${id}-${index}`} role="option" aria-selected={item === value}
              className={index === current ? 'menu-item current' : 'menu-item'}
              onPointerDown={event => event.preventDefault()} // Keep focus, or the list closes before the click.
              onPointerMove={() => setCurrent(index)} onClick={() => pick(item)}>
              <span>{options[item]}</span>
              {item === value && <Check />}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
