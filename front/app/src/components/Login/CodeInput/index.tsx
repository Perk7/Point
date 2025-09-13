import React, { useState } from "react";

import styles from './styles.module.css';

type CodeInputProps = { 
  value: string;
  onChange: (newValue: string) => void;
  disabled?: boolean;
  submit: () => void;
};

export const CodeInput: React.FC<CodeInputProps> = ({ value, onChange, submit, disabled=false }) => {
  const [localValue, setLocalValue] = useState(' '.repeat(6).split(''));
  const [focused, setFocus] = useState(-1)

  function handleKeyDown(e: React.KeyboardEvent<HTMLSpanElement>) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      if (value.length === 6)
        submit();
    }
  };

  function onTypeCode(value: string) {
      if (!value.match(/^\d*$/)) return
      onChange(value.slice(0, 6))
      const newValue = value.slice(0, 6) + ' '.repeat(6 - value.length)
      setLocalValue(newValue.split(''));
      handleFocus(value.slice(0, 6));
  }

  function handleFocus(value: string) {
    setFocus(value.length)
  }
  
  return (
      <div className={styles.codeInputWrapper}>
          {localValue.map((number, key) => 
            <div className={`${styles.codeCell} ${(key === focused || (focused === 6 && key === 5)) && styles.codeCellActive}`} key={key}>{number || '_'}</div>
          )}
          <input 
              onKeyDown={handleKeyDown}
              maxLength={6} 
              onChange={ev => onTypeCode(ev.currentTarget.value)} 
              onFocus={ev => handleFocus(ev.currentTarget.value)}
              onBlur={() => setFocus(-1)}
              type='text'
              value={value} 
              disabled={disabled}
          />
      </div>
  )
};