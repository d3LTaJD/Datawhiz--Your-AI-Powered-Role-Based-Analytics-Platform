"use client";

import { useEffect, useRef, useState } from "react";
import { MotionValue, useMotionValueEvent } from "framer-motion";

const FRAME_COUNT = 240;

// Function to format the frame number with leading zeros
const currentFrame = (index: number) =>
  `/frames/ezgif-frame-${index.toString().padStart(3, "0")}.jpg`;

interface HeroCanvasProps {
  scrollProgress: MotionValue<number>;
}

export default function HeroCanvas({ scrollProgress }: HeroCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [images, setImages] = useState<HTMLImageElement[]>([]);
  
  // Preload images
  useEffect(() => {
    const loadedImages: HTMLImageElement[] = [];
    for (let i = 1; i <= FRAME_COUNT; i++) {
      const img = new Image();
      img.src = currentFrame(i);
      loadedImages.push(img);
    }
    setImages(loadedImages);
    
    // Draw the first frame when it loads
    loadedImages[0].onload = () => {
      const canvas = canvasRef.current;
      const ctx = canvas?.getContext("2d");
      if (canvas && ctx) {
        canvas.width = window.innerWidth;
        canvas.height = window.innerHeight;
        drawImageScaled(loadedImages[0], ctx, canvas);
      }
    };
  }, []);

  // Update canvas on scroll
  useMotionValueEvent(scrollProgress, "change", (latest) => {
    if (images.length === 0) return;
    
    const frameIndex = Math.min(
      FRAME_COUNT - 1,
      Math.floor(latest * FRAME_COUNT)
    );
    
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    
    if (canvas && ctx && images[frameIndex]) {
      requestAnimationFrame(() => {
        drawImageScaled(images[frameIndex], ctx, canvas);
      });
    }
  });

  // Helper to draw image scaled to cover the canvas (like object-fit: cover)
  const drawImageScaled = (
    img: HTMLImageElement,
    ctx: CanvasRenderingContext2D,
    canvas: HTMLCanvasElement
  ) => {
    const hRatio = canvas.width / img.width;
    const vRatio = canvas.height / img.height;
    const ratio = Math.max(hRatio, vRatio);
    const centerShift_x = (canvas.width - img.width * ratio) / 2;
    const centerShift_y = (canvas.height - img.height * ratio) / 2;
    
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(
      img,
      0,
      0,
      img.width,
      img.height,
      centerShift_x,
      centerShift_y,
      img.width * ratio,
      img.height * ratio
    );
  };

  // Handle window resize
  useEffect(() => {
    const handleResize = () => {
      const canvas = canvasRef.current;
      const ctx = canvas?.getContext("2d");
      if (canvas && ctx && images.length > 0) {
        canvas.width = window.innerWidth;
        canvas.height = window.innerHeight;
        
        // Re-draw current frame
        const latest = scrollProgress.get();
        const frameIndex = Math.min(
          FRAME_COUNT - 1,
          Math.floor(latest * FRAME_COUNT)
        );
        if (images[frameIndex]) {
          drawImageScaled(images[frameIndex], ctx, canvas);
        }
      }
    };

    window.addEventListener("resize", handleResize);
    return () => window.removeEventListener("resize", handleResize);
  }, [images, scrollProgress]);

  return (
    <div className="absolute inset-0 w-full h-full z-0 pointer-events-none">
      <canvas ref={canvasRef} className="h-full w-full object-cover" />
      {/* Dark overlay for text contrast */}
      <div className="absolute inset-0 bg-gradient-to-b from-black/60 via-black/20 to-black/80" />
    </div>
  );
}
