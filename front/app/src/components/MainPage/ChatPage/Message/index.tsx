import { useEffect, useState } from 'react';

import styles from './styles.module.css';

type MessageProps = {
  text: string,
  time: number,
  isOpp?: boolean,
}

export const Message: React.FC<MessageProps> = ({ isOpp=false, text, time }) => {
  const [stringTime, setStringTime] = useState('')
  const [stringList, setStringList] = useState<Array<string>>([])

  useEffect(() => {
    const str = text.toString()
    setStringList(str.split('\n'))
  }, [text])

  useEffect(() => {
    const currentDate = new Date(time);
    const hours = "0" + currentDate.getHours();
    const minutes = "0" + currentDate.getMinutes();
    
    setStringTime(hours.slice(-2) + ':' + minutes.slice(-2))
  }, [time])

  return (
    <div className={`${styles.message} ${isOpp ? styles.opp : ''}`}>
      <div>
        <pre className={styles.messageText}>
          {stringList.map((line, index) => (<div key={line + index}>
            {line}
          </div>))}
        </pre>
        <div className={styles.messageMeta}>
          <span>{stringTime}</span>
          {/* <img src="" alt="" /> */}
        </div>
      </div>
    </div>
  );
}
