import React from "react";

import styles from './styles.module.css';

type MailInputProps = { 
  value: string;
  onChange: (newValue: string) => void;
  disabled?: boolean;
  submit: () => void;
};

export const MailInput: React.FC<MailInputProps> = ({ value, onChange, submit, disabled = false }) => {
  function handleKeyDown(e: React.KeyboardEvent<HTMLSpanElement>) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      if (value)
        submit();
    }
  };

  return (
    <input 
      onKeyDown={handleKeyDown}
      className={styles.mailInput} 
      type="email"
      value={value}
      onChange={ev => onChange(ev.currentTarget.value)}
      disabled={disabled}
      placeholder="Email"
    />
  );
};