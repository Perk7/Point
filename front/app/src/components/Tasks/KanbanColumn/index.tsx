import React from 'react';
import {
  SortableContext,
  useSortable,
} from '@dnd-kit/sortable';
import { useDroppable } from '@dnd-kit/core';
import { CSS } from '@dnd-kit/utilities';
import { useTranslation } from 'react-i18next';

import { StatusType, Task } from '../../../types/tasks';

import { TaskCard } from '../TaskCard'

import styles from './styles.module.css'

type TaskCardProps = {
  mode?: 'chats'|'users'
  task: Task;
  onEdit: (task: Task) => void;
};

type KanbanColumnProps = {
  mode?: 'chats'|'users'
  status: StatusType;
  tasks: Task[];
  onEdit: (task: Task) => void;
};

const SortableTask = ({ task, onEdit, mode='users' }: TaskCardProps) => {
  const {
    attributes,
    listeners,
    setNodeRef,
    transform,
    transition,
    isDragging,
    active
  } = useSortable({ 
    id: task.id,
    data: {
      status: task.status
    }
  });

  const isActuallyDragging = isDragging && active?.id === task.id;

  const style = {
    transform: CSS.Translate.toString(transform),
    transition,
    zIndex: isActuallyDragging ? 999 : 'auto',
    position: 'relative' as const
  };

  return (
    <div
      ref={setNodeRef} 
      style={style}
      className={isActuallyDragging ? styles.dragging : ''}
    >
      <TaskCard 
        mode={mode}
        task={task} 
        onEdit={onEdit}
        isDragging={isActuallyDragging}
        dragAttributes={attributes}
        dragListeners={listeners}
      />
    </div>
  );
};

export const KanbanColumn: React.FC<KanbanColumnProps> = ({ status, tasks, onEdit, mode='users' }) => {
  const { t } = useTranslation()
  const { setNodeRef } = useDroppable({
    id: status,
    data: {
      type: 'column',
      status: status
    }
  });

  return (
    <div 
        ref={setNodeRef}
        className={styles.canbanColumn}
    >
      <h3>{t(status)}</h3>
      <SortableContext items={tasks}>
        {tasks.map(task => (
          <SortableTask
            mode={mode}
            key={task.id}
            task={task}
            onEdit={onEdit}
          />
        ))}
      </SortableContext>
    </div>
  )
};
