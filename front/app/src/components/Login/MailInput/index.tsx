import React from "react";

import styles from './styles.module.css';

type MailInputProps = { 
  value: string;
  onChange: (newValue: string) => void;
  disabled?: boolean;
};

export const MailInput: React.FC<MailInputProps> = ({ value, onChange, disabled = false }) => {
  return (
    <input 
      className={styles.mailInput} 
      type="email"
      value={value}
      onChange={ev => onChange(ev.currentTarget.value)}
      disabled={disabled}
      placeholder="Email"
    />
  );
};