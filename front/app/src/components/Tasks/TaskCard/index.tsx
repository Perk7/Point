import React  from 'react';
import { useNavigate } from 'react-router';

import { Task } from '../../../types/tasks';

import useAuthStore from '../../../store/auth';
import useMainStore from '../../../store/main';
import useFriendsStore from '../../../store/friends';
import useChatsStore from '../../../store/chats';

import { getChatName } from '../../../utils/chatGetters';

import styles from './styles.module.css'
import { Avatar } from '../../ui/Avatar';

type TaskCardProps = {
  mode?: 'chats'|'users'
  task: Task;
  onEdit: (task: Task) => void;
  isDragging?: boolean;
  dragAttributes?: React.HTMLAttributes<HTMLDivElement>;
  dragListeners?: React.HTMLAttributes<HTMLDivElement>;
};

export const TaskCard: React.FC<TaskCardProps> = ({ mode='users', task, dragAttributes, dragListeners, isDragging, onEdit }) => {
  const navigate = useNavigate()
  const { email } = useAuthStore()
  const { chatList, selectChat } = useChatsStore()
  const { selectNavPage } = useMainStore()
  const { friends } = useFriendsStore()

  function getDeadlineColor() {
    if (!task.deadline) return 'inherit';
    const diff = task.deadline - Date.now();
    if (diff < 0) return '#ff0000';
    if (diff < 86400000) return '#ffa500';
    if (diff < 86400000*7) return '#fbff00';
    return 'inherit';
  };

  function handleOpenChat(chat_id: string, event: React.MouseEvent<HTMLButtonElement>) {
    event.stopPropagation()
    selectChat(chat_id);
    selectNavPage('chat')
    navigate('/#chat')
  }

  return (
    <div className={`${styles.taskCard} ${isDragging ? styles.dragging : ''}`}>
      <div className={styles.header}>
        <div 
          className={styles.dragHandle}
          {...dragAttributes}
          {...dragListeners}
        >
          ⋮⋮
        </div>
        <h4>{task.name}</h4>
        <button onClick={onEdit.bind(null, task)}> ⋮ </button>
      </div>

      {task.progress !== undefined && (
        <div className={styles.progressBar}>
          <div 
            className={styles.progressBarInner} 
            style={{ width: `${task.progress*100}%` }} />
        </div>
      )}
      
      <div className={styles.taskInfo}>
        <div>
          {task.deadline && (
            <span style={{ color: getDeadlineColor() }}>
              {new Date(task.deadline).toLocaleDateString()}
            </span>
          )}
        </div>
        {mode === 'users' ?
          <button 
            onClick={event => handleOpenChat(task.chat_id, event)}
            className={styles.taskChat}
          >
            {getChatName(chatList.find(chat => chat._id === task.chat_id), email, friends)}
          </button>
          :
          <div className={styles.avatarsBlock}>
            {task.executors.map(user => 
              <Avatar className={styles.avatarTask} avatar={user.avatar} />
            )}
          </div>
        }
      </div>
    </div>
  );
};