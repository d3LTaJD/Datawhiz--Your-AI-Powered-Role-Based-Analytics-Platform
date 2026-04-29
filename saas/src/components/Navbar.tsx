"use client";

import { motion, useScroll, useMotionValueEvent } from "framer-motion";
import { useState } from "react";
import Image from "next/image";

export default function Navbar() {
  const { scrollY } = useScroll();
  const [hidden, setHidden] = useState(false);

  useMotionValueEvent(scrollY, "change", (latest) => {
    const previous = scrollY.getPrevious() ?? 0;
    if (latest > previous && latest > 150) {
      setHidden(true); // scrolling down and past 150px
    } else {
      setHidden(false); // scrolling up or at top
    }
  });

  return (
    <motion.nav
      variants={{
        visible: { y: 0 },
        hidden: { y: "-100%" },
      }}
      animate={hidden ? "hidden" : "visible"}
      transition={{ duration: 0.35, ease: "easeInOut" }}
      className="fixed top-0 inset-x-0 h-20 z-50 flex items-center justify-between px-6 md:px-12 bg-transparent"
    >
      {/* Logo Section */}
      <div className="flex items-center gap-3">
        <Image 
          src="/logo.png" 
          alt="DataWhiz Logo" 
          width={40} 
          height={40} 
          className="object-contain"
          priority
        />
        <span className="font-serif font-bold text-2xl tracking-wide text-white">DataWhiz</span>
      </div>

      {/* Nav Links */}
      <div className="hidden md:flex items-center gap-8 text-sm font-medium text-white/70">
        <a href="#features" className="hover:text-white transition-colors">Platform</a>
        <a href="#metrics" className="hover:text-white transition-colors">Architecture</a>
        <a href="#pricing" className="hover:text-white transition-colors">Pricing</a>
      </div>

      {/* CTA */}
      <button className="px-6 py-2.5 rounded-full bg-gradient-to-r from-blue-700 to-cyan-500 text-white font-semibold text-sm shadow-[0_0_20px_rgba(37,99,235,0.4)] hover:shadow-[0_0_30px_rgba(37,99,235,0.6)] hover:scale-105 transition-all duration-300">
        Start Free Trial
      </button>
    </motion.nav>
  );
}
