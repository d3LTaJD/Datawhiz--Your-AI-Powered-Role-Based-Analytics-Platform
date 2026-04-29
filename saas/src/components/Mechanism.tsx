"use client";

import { useRef } from "react";
import { useScroll, motion, useTransform, useSpring } from "framer-motion";
import SequenceCanvas from "./SequenceCanvas";

export default function Mechanism() {
  const containerRef = useRef<HTMLDivElement>(null);
  const { scrollYProgress } = useScroll({
    target: containerRef,
    offset: ["start start", "end end"]
  });

  const smoothProgress = useSpring(scrollYProgress, {
    stiffness: 70,
    damping: 30,
    restDelta: 0.001
  });

  // Floating text content
  const y1 = useTransform(smoothProgress, [0, 0.5, 1], [200, 0, -200]);
  const opacity1 = useTransform(smoothProgress, [0, 0.2, 0.4, 0.6], [0, 1, 1, 0]);

  const y2 = useTransform(smoothProgress, [0.4, 0.7, 1], [300, 0, -300]);
  const opacity2 = useTransform(smoothProgress, [0.4, 0.6, 0.8, 1], [0, 1, 1, 0]);

  return (
    <section ref={containerRef} className="relative w-full h-[400vh] bg-black">
      <div className="sticky top-0 h-screen w-full overflow-hidden">
        <SequenceCanvas 
          scrollProgress={scrollYProgress} 
          imagePathPrefix="/mechanism/ezgif-frame-" 
          frameCount={240}
          overlayGradient="from-black/80 via-transparent to-black/80"
        />
        
        {/* Floating Narrative Content */}
        <div className="absolute inset-0 flex flex-col items-center justify-center p-6 text-center z-10">
          <motion.div 
            style={{ y: y1, opacity: opacity1 }}
            className="max-w-4xl p-8 rounded-3xl bg-black/40 backdrop-blur-sm border border-white/5 shadow-[0_0_50px_rgba(0,0,0,0.5)]"
          >
            <h2 className="font-serif text-5xl md:text-7xl mb-6 text-transparent bg-clip-text bg-gradient-to-b from-white via-cyan-100 to-cyan-400 drop-shadow-[0_0_30px_rgba(6,182,212,0.4)]">
              Distribution Integrity
            </h2>
            <p className="font-sans text-xl text-white/80 max-w-xl mx-auto drop-shadow-md">
              Our proprietary engine identifies <strong className="text-white">Gaussian</strong>, <strong className="text-white">Exponential</strong>, and <strong className="text-white">Log-Normal</strong> patterns across your dataset to ensure prediction integrity.
            </p>
          </motion.div>

          <motion.div 
            style={{ y: y2, opacity: opacity2 }}
            className="absolute max-w-4xl p-8 rounded-3xl bg-black/40 backdrop-blur-sm border border-white/5 shadow-[0_0_50px_rgba(0,0,0,0.5)]"
          >
            <h2 className="font-serif text-5xl md:text-7xl mb-6 text-transparent bg-clip-text bg-gradient-to-b from-white via-cyan-100 to-cyan-400 drop-shadow-[0_0_30px_rgba(6,182,212,0.4)]">
              Domain Specialization
            </h2>
            <p className="font-sans text-xl text-white/80 max-w-xl mx-auto drop-shadow-md">
              Toggle between specialized <strong className="text-white">Business</strong> and <strong className="text-white">Finance</strong> analytical domains, each calibrated with industry-standard p-values and confidence intervals.
            </p>
          </motion.div>
        </div>

      </div>
    </section>
  );
}
