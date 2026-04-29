"use client";

import { motion, MotionValue, useSpring, useTransform } from "framer-motion";

interface HeroContentProps {
  scrollProgress: MotionValue<number>;
}

export default function HeroContent({ scrollProgress }: HeroContentProps) {
  // Apply a spring physics effect to the raw scroll value for anti-gravity feel
  const smoothProgress = useSpring(scrollProgress, {
    stiffness: 70,
    damping: 25,
    restDelta: 0.001
  });

  // Calculate Y translations for the anti-gravity float
  // As user scrolls down (0 -> 1), the content drifts upwards (-y) at different speeds
  const y1 = useTransform(smoothProgress, [0, 1], [0, -400]);
  const y2 = useTransform(smoothProgress, [0, 1], [0, -600]);
  // Fade out slightly as it floats up
  const opacity = useTransform(smoothProgress, [0, 0.4, 0.8], [1, 0.8, 0]);

  return (
    <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center p-6 text-center z-10 w-full h-full">
      <motion.div
        style={{ y: y1, opacity }}
        className="max-w-5xl mx-auto flex flex-col items-center gap-10"
      >
        <h1 className="font-serif font-medium tracking-tight leading-[1.1] max-w-6xl text-center flex flex-col items-center gap-2">
          <span className="text-[5rem] md:text-[8rem] lg:text-[10rem] text-transparent bg-clip-text bg-gradient-to-b from-white via-cyan-100 to-cyan-400 drop-shadow-[0_0_30px_rgba(6,182,212,0.6)] pb-2">
            DataWhiz
          </span>
          <span className="italic text-white text-3xl md:text-4xl lg:text-5xl mt-2 block w-full text-center tracking-normal font-light drop-shadow-2xl">
            An AI-Powered Role-Based Analytics Platform
          </span>
        </h1>
      </motion.div>
    </div>
  );
}
