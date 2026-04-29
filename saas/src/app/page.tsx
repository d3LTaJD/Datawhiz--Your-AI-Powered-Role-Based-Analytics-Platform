import Navbar from "@/components/Navbar";
import Hero from "@/components/Hero";
import Features from "@/components/Features";
import Mechanism from "@/components/Mechanism";
import FeatureSequence from "@/components/FeatureSequence";
import Metrics from "@/components/Metrics";
import Footer from "@/components/Footer";

export default function Home() {
  return (
    <main className="min-h-screen bg-black font-sans relative">
      <Navbar />
      <Hero />
      <Features />
      <Mechanism />
      <FeatureSequence />
      <Footer />
    </main>
  );
}
