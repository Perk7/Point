import React, { useEffect, useState, useRef } from 'react';
import { DndContext, DragEndEvent, DragStartEvent, DragOverlay } from '@dnd-kit/core';
import { SortableContext,  rectSortingStrategy } from '@dnd-kit/sortable';
import { useTranslation } from 'react-i18next';

import backIcon from '../../assets/images/back_icon.svg'

import useAuthStore from '../../store/auth';
import useMainStore from '../../store/main';
import useFriendsStore from '../../store/friends';
import useChatsStore from '../../store/chats';

import { TasksControl, StatusType, Task } from '../../types/tasks';

import { TaskModal } from './TaskModal'
import { KanbanColumn } from './KanbanColumn';
import { TaskCard } from './TaskCard';

import styles from './styles.module.css'
import { getChatName } from '../../utils/chatGetters';
import { IconButton } from '../ui/IconButton';

type TasksProps = {
  mode?: 'chats'|'users'
}

export const Tasks: React.FC<TasksProps> = ({ mode='users' }) => {
  const { email } = useAuthStore();
  const { selectNavPage } = useMainStore();
  const { friends } = useFriendsStore();
  const { selectedTasks, watchTasks, chatList, selectedChat } = useChatsStore();
  const { t } = useTranslation()

  const [showModal, setShowModal] = useState(false);
  const [activeTask, setActiveTask] = useState<Task|undefined>(undefined);
  const [dragTask, setDragTask] = useState<Task|undefined>(undefined);

  const controls = useRef<TasksControl | void>({ add: () => {}, update: () => {}, remove: () => {} });

  useEffect(() => {
    if (controls.current?.ws) 
      controls.current.ws.close();
    
    controls.current = watchTasks(mode);

    return () => controls.current?.ws?.close();
  }, [email, mode, selectedChat]);
  
  const tasksByStatus = {
    'Backlog': selectedTasks.filter(t => t.status === 'Backlog'),
    'ToDo': selectedTasks.filter(t => t.status === 'ToDo'),
    'In progress': selectedTasks.filter(t => t.status === 'In progress'),
    'Done': selectedTasks.filter(t => t.status === 'Done')
  };

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;
    
    if (!over || active.id === over.id) return;

    const activeTask = selectedTasks.find(t => t.id === active.id);
    const sourceStatus = active.data.current?.status;
    const targetStatus = over.data.current?.status || sourceStatus;

    if (!activeTask || !sourceStatus || !targetStatus) return;

    if (sourceStatus !== targetStatus) {
      const updatedTask = { 
        ...activeTask, 
        status: targetStatus,
        executors: activeTask.executors.map(user => user.email)
      };
      controls.current?.update(updatedTask);
    } 
  };

  const handleDragStart = (event: DragStartEvent) => {
    const { active } = event;
    const selectedTask = selectedTasks.find(t => t.id === active.id) || undefined
    setDragTask(selectedTask)
  };

  function getTitle() {
    if (selectedChat?.name)
      return `${t('Tasks in chat')} "${getChatName(selectedChat, email, friends)}"`
    return `${t('Tasks in chat with')} ${getChatName(selectedChat, email, friends)}`
  }

  return (
    <div className={styles.tasksWrapper}>

      <div className={styles.tasksColumns}>
        {mode === 'users' 
          ? <h2>{t('My tasks')}</h2>
          : <div className={styles.titleWrapper}>
            <IconButton 
              className={styles.backButton} 
              iconLink={backIcon} 
              onClick={selectNavPage.bind(null, 'chat')} 
            />
            <h2>{getTitle()}</h2>
          </div>
        }
        <button 
          disabled={!chatList.length}
          onClick={() => {
            setActiveTask(undefined); 
            setShowModal(true);
          }}
        >+ {t('New task')}</button>
      </div>

      <DndContext 
          onDragEnd={handleDragEnd}
          onDragStart={handleDragStart}
      >
        <SortableContext 
          items={selectedTasks} 
          strategy={rectSortingStrategy}
        >
          <div className={styles.columnWrapper}>
            {Object.entries(tasksByStatus).map(([status, tasks]) => (
              <KanbanColumn
                mode={mode}
                key={status}
                status={status as StatusType}
                tasks={tasks}
                onEdit={(task) => {
                  setShowModal(true);
                  setActiveTask(task);
                }}
              />
            ))}
          </div>
        </SortableContext>

        <DragOverlay
          adjustScale={false}
          wrapperElement="div"
          dropAnimation={null}
        >
          {dragTask && <TaskCard mode={mode} task={dragTask} onEdit={() => {}} />}
        </DragOverlay>
      </DndContext>

      {showModal && 
        <TaskModal
          mode={mode}
          activeTask={activeTask}
          onClose={() => { setShowModal(false); setActiveTask(undefined)}}
          controls={controls.current}
        />
      }
    </div>
  );
};