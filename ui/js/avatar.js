let particleFrame = 0;

function initAvatar() {
    const container = document.querySelector('.avatar-container');
    if (!container) return;

    container.innerHTML = `
        <div class="avatar-wrapper">
            <img src="/assets/violeta-avatar.webp" alt="Violeta" class="avatar-image" />
            <div class="avatar-glow"></div>
            <div class="avatar-scanline"></div>
            <div class="avatar-vignette"></div>
            <canvas id="avatar-particles" class="avatar-particles"></canvas>
        </div>
    `;

    initParticles();
}

function initParticles() {
    const canvas = document.getElementById('avatar-particles');
    if (!canvas) return;
    const rect = canvas.parentElement.getBoundingClientRect();
    canvas.width = rect.width || 200;
    canvas.height = rect.height || 280;
}

function drawParticles() {
    const canvas = document.getElementById('avatar-particles');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const w = canvas.width;
    const h = canvas.height;

    ctx.clearRect(0, 0, w, h);

    particleFrame++;
    const t = particleFrame * 0.02;

    for (let i = 0; i < 30; i++) {
        const seed = i * 137.508;
        const x = (Math.sin(seed + t * 0.5) * 0.5 + 0.5) * w;
        const y = ((seed * 7 + t * 15) % h);
        const size = 0.8 + Math.sin(seed + t) * 0.4;
        const alpha = 0.15 + Math.sin(t * 2 + seed) * 0.1;

        ctx.fillStyle = `rgba(0, 255, 200, ${alpha})`;
        ctx.beginPath();
        ctx.arc(x, y, size, 0, Math.PI * 2);
        ctx.fill();
    }

    for (let i = 0; i < 5; i++) {
        const seed = i * 97.3;
        const x = w * 0.3 + Math.sin(t + seed) * w * 0.15;
        const y = ((seed * 11 + t * 8) % h);
        const alpha = 0.08 + Math.sin(t * 3 + seed) * 0.05;

        ctx.fillStyle = `rgba(255, 42, 109, ${alpha})`;
        ctx.beginPath();
        ctx.arc(x, y, 0.6, 0, Math.PI * 2);
        ctx.fill();
    }
}

function animateParticles() {
    drawParticles();
    requestAnimationFrame(animateParticles);
}

document.addEventListener('DOMContentLoaded', () => {
    initAvatar();
    animateParticles();
});
