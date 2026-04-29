"use client";

import { motion } from "framer-motion";
import { ArrowRight } from "lucide-react";
import Image from "next/image";

export default function Footer() {
  return (
    <footer id="pricing" className="bg-black pt-32 pb-8 px-6 md:px-12 relative overflow-hidden border-t border-white/10 flex flex-col items-center">
      
      {/* Massive CTA Section */}
      <div className="w-full max-w-6xl flex flex-col items-center text-center mb-32 z-10">
        <motion.div
           initial={{ opacity: 0, scale: 0.9 }}
           whileInView={{ opacity: 1, scale: 1 }}
           viewport={{ once: true }}
           transition={{ duration: 0.8, ease: "easeOut" }}
        >
            <h2 className="font-serif text-6xl md:text-8xl lg:text-9xl text-white tracking-tighter leading-none mb-8">
                Ready to <span className="italic text-white/70 block md:inline">Transform?</span>
            </h2>
            <p className="font-sans text-xl text-white/50 max-w-2xl mx-auto mb-12">
                Join the thousands of enterprises using DataWhiz to turn raw data into strategic intelligence. Launch your interactive dashboard in minutes.
            </p>
            
            <button className="group relative inline-flex items-center gap-4 pl-8 pr-6 py-4 rounded-full bg-white text-black font-semibold text-lg hover:bg-neutral-200 transition-all duration-300 shadow-[0_0_40px_rgba(255,255,255,0.2)] hover:shadow-[0_0_60px_rgba(255,255,255,0.4)] hover:scale-105">
                Start 14-Day Free Trial
                <span className="w-8 h-8 rounded-full bg-black text-white flex items-center justify-center group-hover:translate-x-1 transition-transform">
                    <ArrowRight className="w-4 h-4" />
                </span>
            </button>
        </motion.div>
      </div>

      {/* Actual Footer Info */}
      <div className="w-full max-w-7xl mx-auto grid grid-cols-1 md:grid-cols-4 gap-12 border-t border-white/10 pt-16 z-10">
        
        {/* Brand Column */}
        <div className="md:col-span-1 flex flex-col gap-6">
           <div className="flex items-center gap-3">
             <Image src="/logo.png" alt="DataWhiz" width={32} height={32} className="object-contain" />
             <span className="font-serif font-bold text-xl text-white">DataWhiz</span>
           </div>
           <p className="text-white/40 text-sm font-sans">
             Pioneering the future of predictive machine learning and business intelligence analytics.
           </p>
        </div>

        {/* Links Columns */}
        <div className="flex flex-col gap-4">
            <h4 className="text-white/80 font-semibold mb-2">Platform</h4>
            <a href="#" className="text-white/40 hover:text-white text-sm transition-colors">Predictive Modeling</a>
            <a href="#" className="text-white/40 hover:text-white text-sm transition-colors">Geographic Analytics</a>
            <a href="#" className="text-white/40 hover:text-white text-sm transition-colors">Revenue Tracking</a>
        </div>

        <div className="flex flex-col gap-4">
            <h4 className="text-white/80 font-semibold mb-2">Company</h4>
            <a href="#" className="text-white/40 hover:text-white text-sm transition-colors">About Us</a>
            <a href="#" className="text-white/40 hover:text-white text-sm transition-colors">Customer Stories</a>
            <a href="#" className="text-white/40 hover:text-white text-sm transition-colors">Careers</a>
        </div>

        <div className="flex flex-col gap-4">
            <h4 className="text-white/80 font-semibold mb-2">Legal</h4>
            <a href="#" className="text-white/40 hover:text-white text-sm transition-colors">Privacy Policy</a>
            <a href="#" className="text-white/40 hover:text-white text-sm transition-colors">Terms of Service</a>
            <a href="#" className="text-white/40 hover:text-white text-sm transition-colors">Cookie Policy</a>
        </div>
      </div>

      {/* Copyright */}
      <div className="w-full max-w-7xl mx-auto mt-16 flex flex-col md:flex-row items-center justify-between text-white/30 text-sm z-10">
          <p>© 2026 DataWhiz Analytics. All rights reserved.</p>
          <div className="flex gap-6 mt-4 md:mt-0">
             <a href="#" className="hover:text-white transition-colors">Twitter</a>
             <a href="#" className="hover:text-white transition-colors">LinkedIn</a>
             <a href="#" className="hover:text-white transition-colors">GitHub</a>
          </div>
      </div>

      {/* Background ambient lighting */}
      <div className="absolute bottom-0 left-0 right-0 h-[500px] bg-gradient-to-t from-indigo-900/10 to-transparent pointer-events-none" />
    </footer>
  );
}
