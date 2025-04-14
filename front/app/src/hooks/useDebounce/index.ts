import { useRef, useCallback } from 'react';

export function useDebounce<T extends unknown[]>(
  callback: (...args: T) => void, delay: number = 1000
): (...args: T) => void {
  
  const timerRef = useRef<number | null>(null);

  const debouncedFunction = useCallback((...args: T) => {
    if (timerRef.current) {
      clearTimeout(timerRef.current);
    }
    timerRef.current = window.setTimeout(() => {
      callback(...args);
    }, delay);
  }, [callback, delay]);

  return debouncedFunction;
}
