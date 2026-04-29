"use client";

import { useRef } from "react";
import { useScroll } from "framer-motion";
import SequenceCanvas from "./SequenceCanvas";
import HeroContent from "./HeroContent";

export default function Hero() {
  const containerRef = useRef<HTMLDivElement>(null);
  
  // Track scroll progress of this container.
  // 'offset' configuration maps 0 to the start of the container,
  // and 1 to the end of the container relative to the viewport.
  const { scrollYProgress } = useScroll({
    target: containerRef,
    offset: ["start start", "end end"]
  });

  return (
    // Increase height to 500vh to give the user enough scrolling space
    // to smoothly transition through all 240 frames text anti-gravity effects
    <section ref={containerRef} className="relative w-full h-[500vh] bg-black">
      <div className="sticky top-0 h-screen w-full overflow-hidden">
        <SequenceCanvas 
          scrollProgress={scrollYProgress} 
          imagePathPrefix="/frames/ezgif-frame-" 
          frameCount={240} 
        />
        <HeroContent scrollProgress={scrollYProgress} />
      </div>
    </section>
  );
}
