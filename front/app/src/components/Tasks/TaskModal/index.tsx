import React, { useEffect, useState }  from 'react';

import { StatusType, CreatingTask, Task, UpdatingTask, TasksControl } from '../../../types/tasks';

import useAuthStore from '../../../store/auth';
import useFriendsStore from '../../../store/friends';
import useChatsStore from '../../../store/chats';

import styles from './styles.module.css'
import { getChatName } from '../../../utils/chatGetters';
import { getValidFriendName } from '../../../utils/friendsCheck';
import { t } from 'i18next';

type TaskModalProps = {
  mode?: 'chats'|'users';
  onClose: () => void;
  activeTask: Task|undefined;
  controls: TasksControl|void
};

export const TaskModal: React.FC<TaskModalProps> = ({ onClose, activeTask, controls, mode='users'}) => {
  const { email } = useAuthStore()
  const { chatList, selectedChat } = useChatsStore()
  const { friends } = useFriendsStore()
  const [formData, setFormData] = useState<CreatingTask|UpdatingTask>(getInitialFormData());

  useEffect(() => {
    if (!activeTask) {
      setFormData(getInitialFormData())
    } else {
      const currentFormData: UpdatingTask = { 
        ...activeTask, 
        executors: activeTask.executors.map(user => user.email), 
      }
      setFormData(currentFormData)
    }
  }, [activeTask])

  function getInitialFormData(): CreatingTask {
    return {
      name: '',
      descr: '',
      executors: [email],
      progress: 0,
      deadline: undefined,
      status: 'ToDo' as StatusType,
      chat_id: (mode === 'chats' ? selectedChat?._id : chatList[0]?._id) || ''
    }
  }

  function handleSubmit() {
    if (activeTask)
      controls?.update(formData as UpdatingTask)
    else
      controls?.add(formData)
    onClose()
  }

  function handleSelectExecutors(options: HTMLOptionsCollection) {
    const values = []
    for (const item of options) {
      if (item.selected)
        values.push(item.value)
    }

    setFormData({ ...formData, executors: values })
  }

  return (
    <div className={styles.modalWrapper}>
      <div className={styles.modalContainer}>
        <h2>{activeTask ? t('Change task') : t('New task')}</h2>
        
        <div className={styles.formInputs}>
          {mode === 'users' && 
            <div>
              <label>{t('Chat')}:</label>
              <select
                value={formData.chat_id}
                onChange={(e) => setFormData({ ...formData, chat_id: e.target.value })}
                required
              >
                {chatList.map(chat => (
                  <option key={chat._id} value={chat._id}>{getChatName(chat, email, friends)}</option>
                ))}
              </select>
            </div>
          }
          
          <div>
            <label>{t('Taskname')}:</label>
            <input
              type="text"
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              required
            />
          </div>
          
          <div>
            <label>{t('Description')}:</label>
            <textarea
              value={formData.descr}
              onChange={(e) => setFormData({ ...formData, descr: e.target.value })}
            />
          </div>
          
          <div>
            <label>{t('Deadline')}:</label>
            <input
              value={formData.deadline && new Date(formData.deadline).toISOString().substring(0, 10)}
              type="date"
              onChange={(e) => setFormData({ ...formData, deadline: e.target.valueAsNumber })}
            />
          </div>
          
          <div>
            <label>{t('Status')}:</label>
            <select
              value={formData.status}
              onChange={(e) => setFormData({ ...formData, status: e.target.value as StatusType })}
            >
              {['Backlog', 'ToDo', 'In progress', 'Done'].map(status => (
                <option key={status} value={status}>{t(status)}</option>
              ))}
            </select>
          </div>

          <div>
            <label>{t('Executors')}:</label>
            <select
              multiple
              value={formData.executors}
              onChange={(e) => handleSelectExecutors(e.target.options)}
            >
              {chatList.find(chat => chat._id === formData.chat_id)?.members.map(item => (
                <option key={item.email} value={item.email}>{`${getValidFriendName(item.email, item.username, friends)} - ${item.email}`}</option>
              ))}
            </select>
          </div>
          
          <div>
            <label>{t('Progress')}: {((formData.progress||0)*100).toFixed(0)}%</label>
            <input
              type="range"
              min="0"
              max="100"
              value={(formData.progress||0)*100}
              onChange={(e) => setFormData({ ...formData, progress: Number((Number(e.target.value)/100).toFixed(2)) })}
            />
          </div>
        </div>
        
        <div className={styles.buttonsBlock}>
          {activeTask 
            ? <button onClick={() => { controls?.remove(formData as UpdatingTask); onClose() }}>{t('Delete')}</button>
            : <div></div>
          }
          <div>
            <button onClick={onClose}>{t('Cancel')}</button>
            <button disabled={!formData.chat_id || !formData.name || !formData.status} onClick={handleSubmit}>{activeTask ? t('Edit') : t('Create')}</button>
          </div>
        </div>
      </div>
    </div>
  );
};