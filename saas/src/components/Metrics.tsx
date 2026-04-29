"use client";

import { motion } from "framer-motion";

export default function Metrics() {
  const stats = [
    { label: "Predictive Accuracy", value: "99.9%" },
    { label: "Data Points Processed", value: "10B+" },
    { label: "Global Enterprises", value: "150K" },
    { label: "Integration Pipelines", value: "500+" }
  ];

  return (
    <section id="metrics" className="py-32 px-6 md:px-12 bg-zinc-950 relative overflow-hidden border-t border-white/5">
      {/* Subtle Background Glow */}
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] md:w-[800px] md:h-[800px] bg-indigo-500/10 rounded-full blur-[120px] pointer-events-none" />

      <div className="max-w-6xl mx-auto relative z-10">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-12 text-center md:text-left">
          {stats.map((stat, i) => (
            <motion.div 
              key={i}
              initial={{ opacity: 0, y: 30 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, margin: "-50px" }}
              transition={{ duration: 0.6, delay: i * 0.15 }}
              className="flex flex-col gap-2 items-center md:items-start"
            >
              <h4 className="font-serif text-5xl md:text-6xl lg:text-7xl text-white tracking-tight drop-shadow-lg">{stat.value}</h4>
              <p className="font-sans text-xs md:text-sm text-white/50 uppercase tracking-widest font-semibold">{stat.label}</p>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}
