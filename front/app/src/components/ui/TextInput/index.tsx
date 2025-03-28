import React from "react";
import { InputHTMLAttributes } from "react";
import styles from './styles.module.css';

interface PhoneInputProps extends Omit<InputHTMLAttributes<HTMLInputElement>, 'onChange'> { 
  value: string;
  onChange: (newValue: string) => void;
  disabled?: boolean;
};

export const TextInput: React.FC<PhoneInputProps> = ({ value, onChange, disabled = false, placeholder, maxLength }) => {

  return (
    <input 
      className={styles.textInput} 
      type="text"
      value={value}
      onChange={ev => onChange(ev.currentTarget.value)}
      maxLength={maxLength}
      placeholder={placeholder}
      disabled={disabled}
    />
  );
};