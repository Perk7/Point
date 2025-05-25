import React, { useRef, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

import useAuthStore from '../../../store';
import { useDebounce } from '../../../hooks/useDebounce';

import styles from './styles.module.css';

type MsgInputProps = {
  value: string,
  onChange: (txt: string) => void,
  inputRef: React.RefObject<HTMLSpanElement | null>,
  send: () => void
}

export const MsgInput: React.FC<MsgInputProps> = ({ value = '', onChange, send, inputRef }) => {
  const { sendMyStatus, selectedChat } = useAuthStore()
  const { t } = useTranslation()
  const [isFocused, setIsFocused] = useState(false);

  const setTypingStatus = useDebounce(handleStopTyping, 1000)

  const isTouchDevice = useRef(
    'ontouchstart' in window || 
    navigator.maxTouchPoints > 0 || 
    window.matchMedia('(pointer: coarse)').matches
  );

  useEffect(() => {
    if (inputRef.current && inputRef.current.innerText !== value) {
      inputRef.current.innerText = value;
    }
  }, [value]);

  function handleKeyDown(e: React.KeyboardEvent<HTMLSpanElement>) {
    if (e.key === 'Enter' && !e.shiftKey) {
      if (isTouchDevice.current && isFocused) {
        return;
      } else {
        e.preventDefault();
        handleSend();
      }
    }
  };

  function handleSend() {
    send();
    if (inputRef.current) {
      inputRef.current.focus();
    }
  }
  
  function handleTyping(ev: React.ChangeEvent<HTMLInputElement>) {
    const text = ev.currentTarget.innerText;
    onChange(text.trim() ? text : text.trim());
    sendMyStatus({
      reading: selectedChat?._id || '',
      lastVisited: Date.now(),
      online: true,
    })
    setTypingStatus()
  }

  function handleStopTyping() {
    sendMyStatus({
      reading: '',
      lastVisited: Date.now(),
      online: true,
    })
  }

  return (
    <span
      ref={inputRef}
      contentEditable
      onInput={handleTyping}
      onFocus={() => setIsFocused(true)}
      onBlur={() => {
        setIsFocused(false);
        handleStopTyping();
      }}
      onKeyDown={handleKeyDown}
      className={styles.editable}
      data-placeholder={t('Message')}
      suppressContentEditableWarning={true}
    />
  );
};