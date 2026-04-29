"use client";

import { useRef } from "react";
import { useScroll, motion, useTransform, useSpring } from "framer-motion";
import SequenceCanvas from "./SequenceCanvas";

export default function FeatureSequence() {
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

  // Layered text staggers
  const y1 = useTransform(smoothProgress, [0, 0.4, 0.7], [300, 0, -300]);
  const opacity1 = useTransform(smoothProgress, [0, 0.2, 0.4, 0.6], [0, 1, 1, 0]);

  const y2 = useTransform(smoothProgress, [0.5, 0.8, 1], [400, 0, -400]);
  const opacity2 = useTransform(smoothProgress, [0.5, 0.7, 0.9, 1], [0, 1, 1, 0]);

  return (
    <section ref={containerRef} className="relative w-full h-[300vh] bg-black">
      <div className="sticky top-0 h-screen w-full overflow-hidden">
        <SequenceCanvas 
          scrollProgress={scrollYProgress} 
          imagePathPrefix="/feature/ezgif-frame-" 
          frameCount={192}
          overlayGradient="from-black/90 via-transparent to-black/90"
        />
        
        <div className="absolute inset-0 flex flex-col items-center justify-center p-6 text-center z-10">
          <motion.div 
            style={{ y: y1, opacity: opacity1 }}
            className="max-w-4xl p-8 rounded-3xl bg-black/40 backdrop-blur-sm border border-white/5 shadow-[0_0_50px_rgba(0,0,0,0.5)]"
          >
            <h2 className="font-serif text-5xl md:text-7xl lg:text-8xl mb-6 text-transparent bg-clip-text bg-gradient-to-b from-white via-cyan-100 to-cyan-400 drop-shadow-[0_0_30px_rgba(6,182,212,0.4)]">
              RFM <span className="italic opacity-90">Segmentation</span>
            </h2>
            <p className="font-sans text-xl text-white/80 max-w-xl mx-auto drop-shadow-md">
              Unlock deep <strong className="text-white">Recency, Frequency, and Monetary</strong> insights. Segment your customer base by behavioral clusters to maximize lifetime value and retention.
            </p>
          </motion.div>

          <motion.div 
            style={{ y: y2, opacity: opacity2 }}
            className="absolute max-w-4xl p-8 rounded-3xl bg-black/40 backdrop-blur-sm border border-white/5 shadow-[0_0_50px_rgba(0,0,0,0.5)]"
          >
            <h2 className="font-serif text-5xl md:text-7xl lg:text-8xl mb-6 text-transparent bg-clip-text bg-gradient-to-b from-white via-cyan-100 to-cyan-400 drop-shadow-[0_0_30px_rgba(6,182,212,0.4)]">
              Market <span className="italic opacity-90">Volatility</span>
            </h2>
            <p className="font-sans text-xl text-white/80 max-w-xl mx-auto drop-shadow-md">
              Analyze complex <strong className="text-white">Stock Price</strong> and <strong className="text-white">Portfolio Risk</strong> vectors. Our financial sub-module identifies economic indicators and market trends with millisecond precision.
            </p>
          </motion.div>
        </div>

      </div>
    </section>
  );
}
