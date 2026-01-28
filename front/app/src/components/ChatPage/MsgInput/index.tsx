import React, { useRef, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

import useChatsStore from '../../../store/chats';
import { useDebounce } from '../../../hooks/useDebounce';
import { isTouchDevice } from '../../../utils/deviceType';

import styles from './styles.module.css';

type MsgInputProps = {
  value: string,
  onChange: (txt: string) => void,
  inputRef: React.RefObject<HTMLSpanElement | null>,
  send: () => void
}

export const MsgInput: React.FC<MsgInputProps> = ({ value = '', onChange, send, inputRef }) => {
  const { sendMyStatus, selectedChat } = useChatsStore()
  const { t } = useTranslation()
  const [isFocused, setIsFocused] = useState(false);

  const setTypingStatus = useDebounce(handleStopTyping, 1000)

  const isTouch = useRef(isTouchDevice());

  useEffect(() => {
    if (inputRef.current && inputRef.current.innerText !== value) {
      inputRef.current.innerText = value;
    }
  }, [value]);

  function handleKeyDown(e: React.KeyboardEvent<HTMLSpanElement>) {
    if (e.key === 'Enter' && !e.shiftKey) {
      if (isTouch.current && isFocused) {
        return;
      } else {
        e.preventDefault();
        if (value)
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
      typing: selectedChat?._id || '',
      lastVisited: Date.now(),
      online: true,
    })
    setTypingStatus()
  }

  function handleStopTyping() {
    sendMyStatus({
      typing: '',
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