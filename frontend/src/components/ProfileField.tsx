import type React from "react";
import { Select } from "antd";

interface Option {
  value: string;
  label: string;
}

interface ProfileFieldProps {
  label: string;
  name: string;
  value: string;
  onChange: (
    e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>,
  ) => void;
  type?: string;
  options?: Option[];
  disabled?: boolean;
  hint?: string;
  placeholder?: string;
  required?: boolean;
}

export default function ProfileField({
  label,
  name,
  value,
  onChange,
  type = "text",
  options,
  disabled,
  hint,
  placeholder,
  required,
}: ProfileFieldProps) {
  const active = !disabled;

  return (
    <div>
      <label className="field-label">
        {label}
        {required && " *"}
        {hint && <span className="normal-case tracking-normal ml-1">{hint}</span>}
      </label>
      {options ? (
        <Select
          size="large"
          className="w-full"
          value={value || undefined}
          placeholder={`Select ${label}`}
          disabled={!active}
          options={options}
          onChange={(val: string) =>
            onChange({
              target: { name, value: val },
            } as React.ChangeEvent<HTMLSelectElement>)
          }
        />
      ) : (
        <input
          type={type}
          name={name}
          value={value}
          onChange={onChange}
          disabled={!active}
          placeholder={placeholder}
          className="field"
        />
      )}
    </div>
  );
}
