import React, { useRef, useEffect } from 'react';
import { useTranslation } from 'react-i18next';

import styles from './styles.module.css';

type MsgInputProps = {
  value: string,
  onChange: (txt: string) => void
}

export const MsgInput: React.FC<MsgInputProps> = ({ value = '', onChange }) => {
  const divRef = useRef<HTMLSpanElement>(null);
  const { t } = useTranslation()

  useEffect(() => {
    if (divRef.current && divRef.current.innerText !== value) {
      divRef.current.innerText = value;
    }
  }, [value]);

  return (
    <span
      ref={divRef}
      contentEditable
      onInput={ev => { onChange(ev.currentTarget.innerText.trim() ? ev.currentTarget.innerText : ev.currentTarget.innerText.trim()) }}
      className={styles.editable}
      data-placeholder={t('Message')}
    />
  );
};