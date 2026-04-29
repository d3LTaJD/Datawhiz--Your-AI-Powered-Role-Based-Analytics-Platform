"use client";

import { motion } from "framer-motion";
import { Activity, BarChart3, Map, BrainCircuit } from "lucide-react";

export default function Features() {
  return (
    <section id="features" className="py-32 px-6 md:px-12 bg-black min-h-screen relative z-10 flex flex-col items-center border-t border-white/10">
      <div className="max-w-6xl w-full">
        <motion.div 
          initial={{ opacity: 0, y: 40 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: "-100px" }}
          className="mb-20 text-center"
        >
          <h2 className="font-serif text-5xl md:text-7xl text-white mb-6">
            The Complete <br/><span className="italic text-white/70">Analytics Engine</span>
          </h2>
          <p className="text-white/60 font-sans max-w-2xl mx-auto text-lg">
            DataWhiz integrates everything from geospatial market concentration to complex predictive churn modeling into a single, cohesive ecosystem.
          </p>
        </motion.div>

        {/* Bento Grid */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 auto-rows-[300px]">
          
          {/* Main Large Card */}
          <motion.div 
            initial={{ opacity: 0, scale: 0.95 }}
            whileInView={{ opacity: 1, scale: 1 }}
            viewport={{ once: true }}
            whileHover={{ scale: 0.98 }}
            className="md:col-span-2 md:row-span-2 rounded-3xl bg-neutral-900 border border-white/10 p-10 flex flex-col justify-between overflow-hidden relative group"
          >
            <div className="absolute inset-0 bg-gradient-to-br from-indigo-500/10 via-transparent to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
            <div className="relative z-10">
              <BrainCircuit className="w-12 h-12 text-indigo-400 mb-6" />
              <h3 className="font-serif text-3xl text-white mb-4">Descriptive Analytics & ML</h3>
              <p className="text-white/60 text-lg max-w-md">
                Deploy advanced Central Tendency and Centrality models. Identify Gaussian distribution patterns and outliers using <strong>IQR Method</strong> and <strong>Z-Score Analysis</strong> instantly.
              </p>
            </div>
            
            {/* Pseudo-UI Element */}
            <div className="relative z-10 w-full h-48 bg-black/50 border border-white/10 rounded-2xl mt-8 overflow-hidden flex flex-col p-4 shadow-2xl">
                <div className="flex justify-between items-center border-b border-white/10 pb-2 mb-4">
                   <div className="text-xs text-white/40 uppercase font-semibold">Distribution Confidence</div>
                   <div className="text-xs text-indigo-400 font-mono">Shapiro-Wilk: 0.94 P-Value</div>
                </div>
                <div className="flex-1 flex items-end gap-2 px-2">
                    {[30, 45, 25, 60, 80, 50, 95, 40, 20].map((h, i) => (
                        <motion.div 
                          key={i}
                          initial={{ height: "0%" }}
                          whileInView={{ height: `${h}%` }}
                          transition={{ duration: 0.8, delay: i * 0.1 }}
                          className="flex-1 bg-indigo-500/40 rounded-t-sm"
                        />
                    ))}
                </div>
            </div>
          </motion.div>

          {/* Small Top Right Card */}
          <motion.div 
            initial={{ opacity: 0, scale: 0.95 }}
            whileInView={{ opacity: 1, scale: 1 }}
            viewport={{ once: true }}
            whileHover={{ scale: 0.98 }}
            className="rounded-3xl bg-neutral-900 border border-white/10 p-8 flex flex-col justify-between relative group"
          >
            <div className="absolute inset-0 bg-gradient-to-bl from-emerald-500/10 via-transparent to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
            <div className="relative z-10">
              <BarChart3 className="w-10 h-10 text-emerald-400 mb-4" />
              <h3 className="font-serif text-2xl text-white mb-2">KPI Volatility</h3>
              <p className="text-white/50 text-sm">Automated variance analysis between actual and budgeted performance across key business vectors.</p>
            </div>
          </motion.div>

          {/* Small Bottom Right Card */}
          <motion.div 
            initial={{ opacity: 0, scale: 0.95 }}
            whileInView={{ opacity: 1, scale: 1 }}
            viewport={{ once: true }}
            whileHover={{ scale: 0.98 }}
            className="rounded-3xl bg-neutral-900 border border-white/10 p-8 flex flex-col justify-between relative group"
          >
             <div className="absolute inset-0 bg-gradient-to-tr from-rose-500/10 via-transparent to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
            <div className="relative z-10">
              <Map className="w-10 h-10 text-rose-400 mb-4" />
              <h3 className="font-serif text-2xl text-white mb-2">Portfolio Density</h3>
              <p className="text-white/50 text-sm">Visualize market concentration and portfolio holdings with 100% data fidelity on global maps.</p>
            </div>
          </motion.div>

          {/* Wide Bottom Card */}
          <motion.div 
            initial={{ opacity: 0, scale: 0.95 }}
            whileInView={{ opacity: 1, scale: 1 }}
            viewport={{ once: true }}
            whileHover={{ scale: 0.98 }}
            className="md:col-span-3 rounded-3xl bg-neutral-900 border border-white/10 p-10 flex flex-col md:flex-row justify-between items-center relative group"
          >
            <div className="absolute inset-0 bg-gradient-to-r from-blue-500/10 via-purple-500/10 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
            <div className="relative z-10 md:max-w-xl">
              <Activity className="w-12 h-12 text-blue-400 mb-6" />
              <h3 className="font-serif text-3xl text-white mb-4">Correlation Core</h3>
              <p className="text-white/60 text-lg">
                Calculate both <strong>Pearson</strong> and <strong>Spearman</strong> coefficients across multi-dimensional arrays to identify hidden linear and rank-based relationships.
              </p>
            </div>
            
            <div className="mt-8 md:mt-0 relative w-full md:w-1/3 h-full min-h-[150px] bg-black/50 rounded-xl border border-white/5 flex items-center justify-center overflow-hidden shadow-inner">
               <div className="absolute inset-0" style={{ backgroundImage: "radial-gradient(circle at 2px 2px, rgba(255,255,255,0.1) 1px, transparent 0)", backgroundSize: "16px 16px" }} />
               <div className="text-white/30 text-xs tracking-widest uppercase animate-pulse backdrop-blur-sm px-4 py-2 rounded-full border border-white/10 bg-black/40">Statistical Matrix Active</div>
            </div>
          </motion.div>

        </div>
      </div>
    </section>
  );
}
