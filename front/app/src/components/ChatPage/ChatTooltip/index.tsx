import { useTranslation } from 'react-i18next';
import { useEffect, useState } from 'react';

import binIcon from '../../../assets/images/bin_icon.svg'
import editIcon from '../../../assets/images/edit_icon.svg'
import leaveIcon from '../../../assets/images/leave_icon.svg'
import usersIcon from '../../../assets/images/users_icon.svg'

import useAuthStore from '../../../store/auth';
import useChatStore from '../../../store/chats';

import styles from './styles.module.css';
import { ChatControlModal } from '../ChatControlModal';

type ChatTooltipProps = {
  isOpen: boolean,
  close: () => void
}

type modalStatusType = 'members'|'leave'|'delete'|'edit'

export const ChatTooltip: React.FC<ChatTooltipProps> = ({ close, isOpen }) => {
  const { email } = useAuthStore()
  const { selectedChat } = useChatStore()
  const { t } = useTranslation()

  const [modalOpened, toggleModal] = useState(false)
  const [modalStatus, setModalStatus] = useState<modalStatusType>('members')

  function handleVariantsClick(status: modalStatusType) {
    setModalStatus(status)
    toggleModal(true)
  }

  function closeOnBlur(event: React.PointerEvent<HTMLDivElement>) {
    if (event.target === event.currentTarget) 
      close()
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
    <div onClick={closeOnBlur} hidden={!isOpen} className={styles.tooltipWrapper}>
      <div className={styles.tooltip}>
        {getAvailableButtons()}
      </div>
    </div>
    {modalOpened && <ChatControlModal status={modalStatus} onClose={() => toggleModal(false)} />}
  </>);
}
