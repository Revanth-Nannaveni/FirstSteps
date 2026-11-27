import { useEffect, useState } from "react";

import { num } from "../format";

type Props = Omit<React.InputHTMLAttributes<HTMLInputElement>, "value" | "onChange"> & {
  value: number | null | undefined;
  onChange: (value: number) => void;
};

/** Number input that keeps the typed text (e.g. "0.") while reporting a number upward. */
export default function NumInput({ value, onChange, ...rest }: Props) {
  const [text, setText] = useState(value ? String(value) : "");

  useEffect(() => {
    if (num(text) !== (value ?? 0)) setText(value ? String(value) : "");
    // Only resync when the value is changed from outside.
  }, [value]);

  return (
    <input {...rest} type="number" step="any" value={text}
           onChange={(e) => { setText(e.target.value); onChange(num(e.target.value)); }} />
  );
}
