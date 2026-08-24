function drawAvatar() {
    const canvas = document.getElementById('avatar-canvas');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const w = canvas.width;
    const h = canvas.height;

    ctx.clearRect(0, 0, w, h);

    // Background
    const bgGrad = ctx.createLinearGradient(0, 0, 0, h);
    bgGrad.addColorStop(0, '#080812');
    bgGrad.addColorStop(0.5, '#0a0a1a');
    bgGrad.addColorStop(1, '#06060e');
    ctx.fillStyle = bgGrad;
    ctx.fillRect(0, 0, w, h);

    // Grid lines (Tron style)
    ctx.strokeStyle = 'rgba(5, 217, 232, 0.06)';
    ctx.lineWidth = 0.5;
    for (let i = 0; i < w; i += 12) {
        ctx.beginPath();
        ctx.moveTo(i, 0);
        ctx.lineTo(i, h);
        ctx.stroke();
    }
    for (let i = 0; i < h; i += 12) {
        ctx.beginPath();
        ctx.moveTo(0, i);
        ctx.lineTo(w, i);
        ctx.stroke();
    }

    const cx = w / 2;
    const cy = h / 2 - 10;

    // BODY - feminine silhouette
    ctx.save();

    // Torso
    const torsoGrad = ctx.createLinearGradient(cx - 40, cy - 40, cx + 40, cy + 80);
    torsoGrad.addColorStop(0, 'rgba(5, 217, 232, 0.15)');
    torsoGrad.addColorStop(0.5, 'rgba(13, 13, 30, 0.9)');
    torsoGrad.addColorStop(1, 'rgba(255, 42, 109, 0.1)');

    ctx.beginPath();
    // Shoulders
    ctx.moveTo(cx - 35, cy - 30);
    ctx.quadraticCurveTo(cx - 45, cy - 15, cx - 42, cy + 10);
    // Waist (narrow)
    ctx.quadraticCurveTo(cx - 30, cy + 40, cx - 25, cy + 55);
    // Hips (wider)
    ctx.quadraticCurveTo(cx - 35, cy + 75, cx - 38, cy + 95);
    // Legs
    ctx.lineTo(cx - 22, cy + 130);
    ctx.lineTo(cx - 15, cy + 130);
    ctx.lineTo(cx - 18, cy + 95);
    // Crotch area
    ctx.quadraticCurveTo(cx, cy + 100, cx + 18, cy + 95);
    ctx.lineTo(cx + 15, cy + 130);
    ctx.lineTo(cx + 22, cy + 130);
    // Right side
    ctx.lineTo(cx + 38, cy + 95);
    ctx.quadraticCurveTo(cx + 35, cy + 75, cx + 25, cy + 55);
    ctx.quadraticCurveTo(cx + 30, cy + 40, cx + 42, cy + 10);
    ctx.quadraticCurveTo(cx + 45, cy - 15, cx + 35, cy - 30);
    ctx.closePath();
    ctx.fillStyle = torsoGrad;
    ctx.fill();

    // Body outline glow
    ctx.strokeStyle = 'rgba(5, 217, 232, 0.6)';
    ctx.lineWidth = 1.5;
    ctx.shadowColor = '#05d9e8';
    ctx.shadowBlur = 15;
    ctx.stroke();
    ctx.shadowBlur = 0;

    // Circuit lines on body
    ctx.strokeStyle = 'rgba(5, 217, 232, 0.3)';
    ctx.lineWidth = 0.8;
    // Center line
    ctx.beginPath();
    ctx.moveTo(cx, cy - 25);
    ctx.lineTo(cx, cy + 50);
    ctx.stroke();
    // Cross lines
    for (let i = 0; i < 5; i++) {
        const y = cy - 15 + i * 15;
        ctx.beginPath();
        ctx.moveTo(cx - 20 - i * 2, y);
        ctx.lineTo(cx + 20 + i * 2, y);
        ctx.stroke();
    }

    // NECK
    ctx.beginPath();
    ctx.moveTo(cx - 10, cy - 30);
    ctx.lineTo(cx - 8, cy - 45);
    ctx.lineTo(cx + 8, cy - 45);
    ctx.lineTo(cx + 10, cy - 30);
    ctx.fillStyle = 'rgba(13, 13, 30, 0.9)';
    ctx.fill();
    ctx.strokeStyle = 'rgba(5, 217, 232, 0.4)';
    ctx.lineWidth = 1;
    ctx.stroke();

    // HEAD
    const headGrad = ctx.createRadialGradient(cx, cy - 65, 5, cx, cy - 65, 28);
    headGrad.addColorStop(0, 'rgba(20, 20, 40, 0.95)');
    headGrad.addColorStop(1, 'rgba(10, 10, 25, 0.9)');

    ctx.beginPath();
    ctx.ellipse(cx, cy - 65, 22, 28, 0, 0, Math.PI * 2);
    ctx.fillStyle = headGrad;
    ctx.fill();
    ctx.strokeStyle = 'rgba(5, 217, 232, 0.7)';
    ctx.lineWidth = 1.5;
    ctx.shadowColor = '#05d9e8';
    ctx.shadowBlur = 12;
    ctx.stroke();
    ctx.shadowBlur = 0;

    // Hair (flowing, cyberpunk)
    ctx.beginPath();
    ctx.moveTo(cx - 22, cy - 70);
    ctx.quadraticCurveTo(cx - 35, cy - 90, cx - 30, cy - 110);
    ctx.quadraticCurveTo(cx - 20, cy - 120, cx, cy - 118);
    ctx.quadraticCurveTo(cx + 20, cy - 120, cx + 30, cy - 110);
    ctx.quadraticCurveTo(cx + 35, cy - 90, cx + 22, cy - 70);
    ctx.quadraticCurveTo(cx + 28, cy - 55, cx + 30, cy - 40);
    ctx.lineTo(cx + 25, cy - 35);
    ctx.quadraticCurveTo(cx + 20, cy - 50, cx + 15, cy - 60);
    ctx.quadraticCurveTo(cx, cy - 95, cx - 15, cy - 60);
    ctx.quadraticCurveTo(cx - 20, cy - 50, cx - 25, cy - 35);
    ctx.lineTo(cx - 30, cy - 40);
    ctx.quadraticCurveTo(cx - 28, cy - 55, cx - 22, cy - 70);
    ctx.closePath();

    const hairGrad = ctx.createLinearGradient(cx - 30, cy - 120, cx + 30, cy - 40);
    hairGrad.addColorStop(0, 'rgba(211, 0, 197, 0.4)');
    hairGrad.addColorStop(0.5, 'rgba(138, 43, 226, 0.3)');
    hairGrad.addColorStop(1, 'rgba(5, 217, 232, 0.2)');
    ctx.fillStyle = hairGrad;
    ctx.fill();
    ctx.strokeStyle = 'rgba(211, 0, 197, 0.5)';
    ctx.lineWidth = 1;
    ctx.stroke();

    // Hair strands flowing down
    ctx.strokeStyle = 'rgba(211, 0, 197, 0.25)';
    ctx.lineWidth = 0.8;
    for (let i = -2; i <= 2; i++) {
        ctx.beginPath();
        ctx.moveTo(cx + i * 8, cy - 80);
        ctx.quadraticCurveTo(cx + i * 12 + 15, cy - 30, cx + i * 10 + 20, cy + 20);
        ctx.stroke();
    }

    // EYES (glowing)
    const eyeY = cy - 68;

    // Left eye
    ctx.beginPath();
    ctx.ellipse(cx - 9, eyeY, 6, 3.5, 0, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(5, 217, 232, 0.15)';
    ctx.fill();
    ctx.strokeStyle = '#05d9e8';
    ctx.lineWidth = 1.5;
    ctx.shadowColor = '#05d9e8';
    ctx.shadowBlur = 10;
    ctx.stroke();

    // Left pupil
    ctx.beginPath();
    ctx.arc(cx - 9, eyeY, 2, 0, Math.PI * 2);
    ctx.fillStyle = '#05d9e8';
    ctx.fill();

    // Right eye
    ctx.beginPath();
    ctx.ellipse(cx + 9, eyeY, 6, 3.5, 0, 0, Math.PI * 2);
    ctx.strokeStyle = '#05d9e8';
    ctx.lineWidth = 1.5;
    ctx.stroke();

    // Right pupil
    ctx.beginPath();
    ctx.arc(cx + 9, eyeY, 2, 0, Math.PI * 2);
    ctx.fillStyle = '#05d9e8';
    ctx.fill();

    ctx.shadowBlur = 0;

    // Eye glow lines
    ctx.strokeStyle = 'rgba(5, 217, 232, 0.3)';
    ctx.lineWidth = 0.5;
    ctx.beginPath();
    ctx.moveTo(cx - 16, eyeY);
    ctx.lineTo(cx - 22, eyeY - 2);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(cx + 16, eyeY);
    ctx.lineTo(cx + 22, eyeY - 2);
    ctx.stroke();

    // Mouth (subtle)
    ctx.beginPath();
    ctx.moveTo(cx - 6, cy - 55);
    ctx.quadraticCurveTo(cx, cy - 52, cx + 6, cy - 55);
    ctx.strokeStyle = 'rgba(255, 42, 109, 0.5)';
    ctx.lineWidth = 1;
    ctx.stroke();

    // ARMS (simplified, cyberpunk style)
    ctx.strokeStyle = 'rgba(5, 217, 232, 0.4)';
    ctx.lineWidth = 1.2;
    // Left arm
    ctx.beginPath();
    ctx.moveTo(cx - 42, cy - 10);
    ctx.quadraticCurveTo(cx - 55, cy + 20, cx - 50, cy + 55);
    ctx.stroke();
    // Right arm
    ctx.beginPath();
    ctx.moveTo(cx + 42, cy - 10);
    ctx.quadraticCurveTo(cx + 55, cy + 20, cx + 50, cy + 55);
    ctx.stroke();

    // Arm joints
    ctx.fillStyle = 'rgba(5, 217, 232, 0.5)';
    ctx.beginPath();
    ctx.arc(cx - 50, cy + 55, 3, 0, Math.PI * 2);
    ctx.fill();
    ctx.beginPath();
    ctx.arc(cx + 50, cy + 55, 3, 0, Math.PI * 2);
    ctx.fill();

    // HANDS (small circles)
    ctx.strokeStyle = 'rgba(5, 217, 232, 0.5)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.arc(cx - 50, cy + 62, 5, 0, Math.PI * 2);
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(cx + 50, cy + 62, 5, 0, Math.PI * 2);
    ctx.stroke();

    // ENERGY CORE (chest)
    const coreGrad = ctx.createRadialGradient(cx, cy + 5, 2, cx, cy + 5, 12);
    coreGrad.addColorStop(0, 'rgba(255, 42, 109, 0.8)');
    coreGrad.addColorStop(0.5, 'rgba(255, 42, 109, 0.2)');
    coreGrad.addColorStop(1, 'rgba(255, 42, 109, 0)');
    ctx.fillStyle = coreGrad;
    ctx.beginPath();
    ctx.arc(cx, cy + 5, 12, 0, Math.PI * 2);
    ctx.fill();

    ctx.beginPath();
    ctx.arc(cx, cy + 5, 4, 0, Math.PI * 2);
    ctx.fillStyle = '#ff2a6d';
    ctx.shadowColor = '#ff2a6d';
    ctx.shadowBlur = 15;
    ctx.fill();
    ctx.shadowBlur = 0;

    // DATA STREAMS (floating particles)
    ctx.fillStyle = 'rgba(5, 217, 232, 0.6)';
    for (let i = 0; i < 15; i++) {
        const px = cx + (Math.random() - 0.5) * 140;
        const py = cy - 100 + Math.random() * 250;
        const size = Math.random() * 1.5 + 0.5;
        ctx.globalAlpha = Math.random() * 0.5 + 0.2;
        ctx.beginPath();
        ctx.arc(px, py, size, 0, Math.PI * 2);
        ctx.fill();
    }
    ctx.globalAlpha = 1;

    ctx.restore();
}

// Animate avatar glow
function animateAvatar() {
    drawAvatar();
}

document.addEventListener('DOMContentLoaded', () => {
    drawAvatar();
    setInterval(animateAvatar, 3000);
});
