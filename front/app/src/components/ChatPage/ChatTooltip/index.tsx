import { Tooltip, TooltipRefProps } from 'react-tooltip';
import { useTranslation } from 'react-i18next';
import { RefObject, useEffect, useState } from 'react';

import binIcon from '../../../assets/images/bin_icon.svg'
import editIcon from '../../../assets/images/edit_icon.svg'
import leaveIcon from '../../../assets/images/leave_icon.svg'
import usersIcon from '../../../assets/images/users_icon.svg'

import useAuthStore from '../../../store';

import styles from './styles.module.css';
import { ChatControlModal } from '../ChatControlModal';

type ChatTooltipProps = {
  ref: RefObject<TooltipRefProps|null>
}

type modalStatusType = 'members'|'leave'|'delete'|'edit'

export const ChatTooltip: React.FC<ChatTooltipProps> = ({ ref }) => {
  const { selectedChat, email } = useAuthStore()
  const { t } = useTranslation()

  const [modalOpened, toggleModal] = useState(false)
  const [modalStatus, setModalStatus] = useState<modalStatusType>('members')

  function handleVariantsClick(status: modalStatusType) {
    ref.current?.close()
    setModalStatus(status)
    toggleModal(true)
  }

  useEffect(() => {
    toggleModal(false)
  }, [selectedChat])

  function getAvailableButtons() {
    if (!selectedChat?.name)
      return <button onClick={handleVariantsClick.bind(null, 'delete')}>
              <img src={binIcon} className={styles.btnIcon} /> {t('Delete')}
             </button>
      
    if (selectedChat?.admin === email)
      return <>
        <button onClick={handleVariantsClick.bind(null, 'members')}>
          <img src={usersIcon} className={styles.btnIcon} /> {t('Users list')}
        </button>
        <button onClick={handleVariantsClick.bind(null, 'leave')}>
          <img src={leaveIcon} className={styles.btnIcon} /> {t('Leave')}
        </button>
        <button onClick={handleVariantsClick.bind(null, 'edit')}>
          <img src={editIcon} className={styles.btnIcon} /> {t('Edit')}
        </button>
        <button onClick={handleVariantsClick.bind(null, 'delete')}>
          <img src={binIcon} className={styles.btnIcon} /> {t('Delete')}
        </button>
      </>

    return <>
        <button onClick={handleVariantsClick.bind(null, 'members')}>
          <img src={usersIcon} className={styles.btnIcon} /> {t('Users list')}
        </button>
        <button onClick={handleVariantsClick.bind(null, 'leave')}>
          <img src={leaveIcon} className={styles.btnIcon} /> {t('Leave')}
        </button>
      </>
  }

  return (<>
    <Tooltip
      ref={ref}
      clickable place='bottom-end'
      offset={15} wrapper='div'
      className={styles.tooltip}
      noArrow openOnClick
    >
      {getAvailableButtons()}
    </Tooltip>
    {modalOpened && <ChatControlModal status={modalStatus} onClose={() => toggleModal(false)} />}
  </>);
}
