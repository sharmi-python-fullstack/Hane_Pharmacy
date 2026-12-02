import { ChevronLeft, ChevronRight } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';

export default function HorizontalCarousel({ children, className = '', autoAdvance = false, label = 'Carousel' }) {
  const track = useRef(null);
  const [paused, setPaused] = useState(false);

  const move = direction => {
    const node = track.current;
    if (!node) return;
    const distance = Math.max(260, node.clientWidth * 0.82);
    const behavior = window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth';
    if (direction > 0 && node.scrollLeft + node.clientWidth >= node.scrollWidth - 12) {
      node.scrollTo({ left: 0, behavior });
    } else if (direction < 0 && node.scrollLeft <= 12) {
      node.scrollTo({ left: node.scrollWidth, behavior });
    } else {
      node.scrollBy({ left: distance * direction, behavior });
    }
  };

  useEffect(() => {
    if (!autoAdvance || paused || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return undefined;
    const timer = window.setInterval(() => move(1), 5000);
    return () => window.clearInterval(timer);
  }, [autoAdvance, paused]);

  return (
    <div className={`carousel-shell ${className}`} onMouseEnter={() => setPaused(true)} onMouseLeave={() => setPaused(false)}>
      <button className="carousel-button previous" type="button" onClick={() => move(-1)} aria-label={`Previous ${label}`}><ChevronLeft/></button>
      <div className="carousel-track" ref={track} role="region" aria-label={label} tabIndex="0">{children}</div>
      <button className="carousel-button next" type="button" onClick={() => move(1)} aria-label={`Next ${label}`}><ChevronRight/></button>
    </div>
  );
}
