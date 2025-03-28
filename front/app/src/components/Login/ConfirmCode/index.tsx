import React from "react";
import { useTranslation } from "react-i18next";
import useTimer from "../../../hooks/useTimer";

import { Button } from "../../ui/Button";
import { StringButton } from "../../ui/StringButton";

import styles from './styles.module.css';

type ConfirmCodeProps = { 
  submitHandler: () => void;
  resendHandler: () => void;
  disabled?: boolean;
};

export const ConfirmCode: React.FC<ConfirmCodeProps> = ({ submitHandler, resendHandler, disabled = false }) => {
  const time = useTimer();
  const { t } = useTranslation()
  
  return (
      <div className={styles.confirmCodeWrapper}>
        <Button onClick={submitHandler} disabled={disabled}>{t('Confirm')}</Button>
        {time > 0
         ? <div>{t('Time')}: {time === 60 ? '..' : time} {t('sec')}.</div>
         : <StringButton onClick={resendHandler} disabled={time > 0}>{t('Resend code')}</StringButton>
        }
      </div>
  )
};