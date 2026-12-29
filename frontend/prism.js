(() => {
  const star = document.getElementById('prism');
  const sky = star.parentElement;
  const backdrop = document.getElementById('orbit');
  const feed = document.getElementById('feed');
  const ctx = backdrop.getContext('2d');
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  const dust = Array.from({length: 480}, () => [Math.random(), Math.random(), Math.random()]);
  let width, height, colors, frame, started, lastFrame;

  function drawComet(time, delay, origin, elevation, direction) {
    const progress = ((time + delay) % 7.6) / 1.65;
    if (progress >= 1) return;
    const dx = direction * Math.min(360, width * .48);
    const dy = Math.abs(dx) * .44;
    const x = origin * width + progress * dx;
    const y = elevation * height + progress * dy;
    const tailX = x - dx * .4;
    const tailY = y - dy * .4;
    const tail = ctx.createLinearGradient(x, y, tailX, tailY);
    tail.addColorStop(0, colors[0]);
    tail.addColorStop(1, `${colors[1]}00`);
    ctx.globalAlpha = .85 * Math.sin(progress * Math.PI);
    ctx.strokeStyle = tail;
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(tailX, tailY);
    ctx.stroke();
    ctx.fillStyle = colors[0];
    ctx.beginPath();
    ctx.arc(x, y, 1.7, 0, Math.PI * 2);
    ctx.fill();
  }

  function draw(now) {
    if (!reducedMotion.matches) frame = requestAnimationFrame(draw);
    if (now - lastFrame < 32) return;
    lastFrame = now;
    const time = reducedMotion.matches ? 0 : (now - started) / 1000;
    ctx.clearRect(0, 0, width, height);
    for (const [x, y, size] of dust) {
      const px = (x * width + time * (1 + size * 4)) % width;
      const py = y * height;
      const fade = Math.min(1, Math.abs(px / width - .5) * 6);
      const twinkle = .72 + .28 * Math.sin(time * (1 + size) + x * 95);
      ctx.globalAlpha = fade * (.16 + size * .64) * twinkle;
      ctx.fillStyle = colors[size > .5 ? 1 : 0];
      ctx.beginPath();
      ctx.arc(px, py, .25 + size ** 3 * 1.1, 0, 2 * Math.PI);
      ctx.fill();
      if (size > .977) {
        ctx.fillRect(px - .45, py - 4, .9, 8);
        ctx.fillRect(px - 3, py - .45, 6, .9);
      }
    }
    if (!reducedMotion.matches) {
      drawComet(time, .18, .99, .17, -1);
      drawComet(time, 5.1, .02, .36, 1);
      drawComet(time, 2.4, .72, .05, -1);
    }
  }

  function refresh() {
    cancelAnimationFrame(frame);
    if (!ctx || !sky.classList.contains('expanded') || document.hidden || !feed.hidden) return;
    width = backdrop.clientWidth;
    height = backdrop.clientHeight;
    if (!width || !height) return;
    const ratio = Math.min(devicePixelRatio, 2);
    backdrop.width = width * ratio;
    backdrop.height = height * ratio;
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    const style = getComputedStyle(sky);
    colors = ['--accent', '--glint'].map(key => style.getPropertyValue(key).trim());
    lastFrame = -Infinity;
    draw(performance.now());
  }

  function expand(value) {
    if (sky.classList.contains('expanded') === value) return;
    sky.classList.toggle('expanded', value);
    star.setAttribute('aria-pressed', String(value));
    if (value) started = performance.now();
    refresh();
  }

  star.onclick = () => expand(!sky.classList.contains('expanded'));
  star.onkeydown = event => {
    if (event.key === 'Escape') expand(false);
  };

  new ResizeObserver(refresh).observe(backdrop);
  new MutationObserver(refresh).observe(document.documentElement, {attributeFilter: ['data-theme']});
  new MutationObserver(() => {
    if (!feed.hidden) expand(false);
  }).observe(feed, {attributeFilter: ['hidden']});
  reducedMotion.addEventListener('change', refresh);
  document.addEventListener('visibilitychange', refresh);
})();
