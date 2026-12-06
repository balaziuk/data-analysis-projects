import { useEffect, useRef, useState } from "react";
import { usd } from "../format";

interface AnimatedNumberProps {
  value: number;
  durationMs?: number;
  className?: string;
  sx?: object;
}

/** Smoothly eases a currency amount from the previous value to `value`. */
export default function AnimatedNumber({ value, durationMs = 420 }: AnimatedNumberProps) {
  const [display, setDisplay] = useState(value);
  const fromRef = useRef(value);
  const frameRef = useRef(0);

  useEffect(() => {
    const from = fromRef.current;
    const start = performance.now();
    cancelAnimationFrame(frameRef.current);

    const tick = (now: number) => {
      const t = Math.min(1, (now - start) / durationMs);
      const eased = 1 - (1 - t) ** 3;
      const next = from + (value - from) * eased;
      setDisplay(next);
      if (t < 1) {
        frameRef.current = requestAnimationFrame(tick);
      } else {
        fromRef.current = value;
      }
    };

    frameRef.current = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frameRef.current);
  }, [value, durationMs]);

  return <>{usd(Math.round(display))}</>;
}
