import { useState, useEffect } from 'react';
import useAuthStore from '../../store/auth';

export default function useTimer(): number {
  const { codeSent } = useAuthStore()

  const [time, setTime] = useState(60);
  const [clear, setClear] = useState(0);
  
  useEffect(() => {
    if (!codeSent) return
    if (time > 0) {
      const currentTime = +Date.now();
      setClear(
        setTimeout(() => setTime(Math.floor((+(codeSent || 0) - currentTime) / 1000)), 1000)
      )
    }
  }, [time])

  useEffect(() => {
    if (clear) clearTimeout(clear)
    setTime(60)
  }, [codeSent])

  return time;
}