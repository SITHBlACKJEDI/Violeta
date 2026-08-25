let frame = 0;

function drawAvatar() {
    const canvas = document.getElementById('avatar-canvas');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const w = canvas.width;
    const h = canvas.height;
    const t = frame * 0.03;

    ctx.clearRect(0, 0, w, h);

    // Background gradient
    const bg = ctx.createLinearGradient(0, 0, 0, h);
    bg.addColorStop(0, '#030308');
    bg.addColorStop(0.5, '#060610');
    bg.addColorStop(1, '#030308');
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, w, h);

    // Grid (Tron style)
    ctx.strokeStyle = 'rgba(0, 255, 200, 0.03)';
    ctx.lineWidth = 0.5;
    for (let i = 0; i < w; i += 16) {
        ctx.beginPath(); ctx.moveTo(i, 0); ctx.lineTo(i, h); ctx.stroke();
    }
    for (let i = 0; i < h; i += 16) {
        ctx.beginPath(); ctx.moveTo(0, i); ctx.lineTo(w, i); ctx.stroke();
    }

    const cx = w / 2;
    const breathe = Math.sin(t * 1.2) * 1.5;
    const sway = Math.sin(t * 0.8) * 0.5;

    ctx.save();
    ctx.translate(sway, 0);

    // ---- LEGS ----
    drawLeg(ctx, cx - 16, 185, -1, t);
    drawLeg(ctx, cx + 16, 185, 1, t);

    // ---- TORSO (feminine, fitted armor) ----
    const torsoGrad = ctx.createLinearGradient(cx - 30, 70, cx + 30, 180);
    torsoGrad.addColorStop(0, '#0a1628');
    torsoGrad.addColorStop(0.5, '#0d1f35');
    torsoGrad.addColorStop(1, '#0a1628');

    ctx.beginPath();
    ctx.moveTo(cx - 22, 72 + breathe);
    ctx.quadraticCurveTo(cx - 32, 90, cx - 28, 115);
    ctx.quadraticCurveTo(cx - 22, 135, cx - 20, 150);
    ctx.quadraticCurveTo(cx - 26, 165, cx - 28, 180);
    ctx.lineTo(cx + 28, 180);
    ctx.quadraticCurveTo(cx + 26, 165, cx + 20, 150);
    ctx.quadraticCurveTo(cx + 22, 135, cx + 28, 115);
    ctx.quadraticCurveTo(cx + 32, 90, cx + 22, 72 + breathe);
    ctx.closePath();
    ctx.fillStyle = torsoGrad;
    ctx.fill();

    // Torso outline
    ctx.strokeStyle = 'rgba(0, 255, 200, 0.5)';
    ctx.lineWidth = 1.2;
    ctx.shadowColor = '#00ffc8';
    ctx.shadowBlur = 8;
    ctx.stroke();
    ctx.shadowBlur = 0;

    // Armor panels on torso
    ctx.strokeStyle = 'rgba(0, 255, 200, 0.2)';
    ctx.lineWidth = 0.6;
    // Center line
    ctx.beginPath(); ctx.moveTo(cx, 75 + breathe); ctx.lineTo(cx, 175); ctx.stroke();
    // Horizontal segments
    for (let i = 0; i < 6; i++) {
        const y = 82 + i * 16 + breathe;
        const spread = 12 + Math.abs(i - 2.5) * 2;
        ctx.beginPath(); ctx.moveTo(cx - spread, y); ctx.lineTo(cx + spread, y); ctx.stroke();
    }

    // Energy core (chest)
    const coreY = 100 + breathe;
    const corePulse = 0.5 + Math.sin(t * 3) * 0.3;
    const coreGrad = ctx.createRadialGradient(cx, coreY, 1, cx, coreY, 15);
    coreGrad.addColorStop(0, `rgba(255, 42, 109, ${0.9 * corePulse})`);
    coreGrad.addColorStop(0.4, `rgba(255, 42, 109, ${0.3 * corePulse})`);
    coreGrad.addColorStop(1, 'rgba(255, 42, 109, 0)');
    ctx.fillStyle = coreGrad;
    ctx.beginPath(); ctx.arc(cx, coreY, 15, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#ff2a6d';
    ctx.shadowColor = '#ff2a6d';
    ctx.shadowBlur = 12;
    ctx.beginPath(); ctx.arc(cx, coreY, 3, 0, Math.PI * 2); ctx.fill();
    ctx.shadowBlur = 0;

    // ---- SHOULDERS + ARMS ----
    drawArm(ctx, cx - 22, 78 + breathe, -1, t);
    drawArm(ctx, cx + 22, 78 + breathe, 1, t);

    // ---- NECK ----
    ctx.fillStyle = '#0a1220';
    ctx.beginPath();
    ctx.moveTo(cx - 8, 60 + breathe);
    ctx.lineTo(cx - 6, 48);
    ctx.lineTo(cx + 6, 48);
    ctx.lineTo(cx + 8, 60 + breathe);
    ctx.closePath();
    ctx.fill();
    ctx.strokeStyle = 'rgba(0, 255, 200, 0.3)';
    ctx.lineWidth = 0.8;
    ctx.stroke();

    // Neck circuit lines
    ctx.strokeStyle = 'rgba(0, 255, 200, 0.15)';
    ctx.lineWidth = 0.5;
    ctx.beginPath(); ctx.moveTo(cx, 50); ctx.lineTo(cx, 58 + breathe); ctx.stroke();

    // ---- HEAD ----
    drawHead(ctx, cx, 32, t, breathe);

    // ---- DATA PARTICLES ----
    drawParticles(ctx, cx, h, t);

    ctx.restore();
}

function drawHead(ctx, cx, baseY, t, breathe) {
    // Head shape (oval, feminine)
    const headGrad = ctx.createRadialGradient(cx, baseY, 5, cx, baseY, 26);
    headGrad.addColorStop(0, '#0e1825');
    headGrad.addColorStop(1, '#080e18');

    ctx.beginPath();
    ctx.ellipse(cx, baseY, 18, 22, 0, 0, Math.PI * 2);
    ctx.fillStyle = headGrad;
    ctx.fill();
    ctx.strokeStyle = 'rgba(0, 255, 200, 0.6)';
    ctx.lineWidth = 1.2;
    ctx.shadowColor = '#00ffc8';
    ctx.shadowBlur = 10;
    ctx.stroke();
    ctx.shadowBlur = 0;

    // Face plate (lighter area)
    ctx.beginPath();
    ctx.ellipse(cx, baseY + 2, 14, 16, 0, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(0, 255, 200, 0.02)';
    ctx.fill();

    // HAIR (flowing, neon streaks)
    drawHair(ctx, cx, baseY, t);

    // EYES (holographic)
    const eyeY = baseY - 2;
    const blink = Math.sin(t * 0.7) > 0.97 ? 0.1 : 1;

    // Left eye
    ctx.save();
    ctx.translate(cx - 8, eyeY);
    ctx.scale(1, blink);
    ctx.beginPath();
    ctx.ellipse(0, 0, 5, 2.5, 0, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(0, 255, 200, 0.1)';
    ctx.fill();
    ctx.strokeStyle = '#00ffc8';
    ctx.lineWidth = 1;
    ctx.shadowColor = '#00ffc8';
    ctx.shadowBlur = 8;
    ctx.stroke();
    // Iris
    ctx.beginPath(); ctx.arc(0, 0, 1.8, 0, Math.PI * 2);
    ctx.fillStyle = '#00ffc8';
    ctx.fill();
    // Pupil
    ctx.beginPath(); ctx.arc(0, 0, 0.8, 0, Math.PI * 2);
    ctx.fillStyle = '#001a1a';
    ctx.fill();
    ctx.restore();

    // Right eye
    ctx.save();
    ctx.translate(cx + 8, eyeY);
    ctx.scale(1, blink);
    ctx.beginPath();
    ctx.ellipse(0, 0, 5, 2.5, 0, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(0, 255, 200, 0.1)';
    ctx.fill();
    ctx.strokeStyle = '#00ffc8';
    ctx.lineWidth = 1;
    ctx.shadowColor = '#00ffc8';
    ctx.shadowBlur = 8;
    ctx.stroke();
    ctx.beginPath(); ctx.arc(0, 0, 1.8, 0, Math.PI * 2);
    ctx.fillStyle = '#00ffc8';
    ctx.fill();
    ctx.beginPath(); ctx.arc(0, 0, 0.8, 0, Math.PI * 2);
    ctx.fillStyle = '#001a1a';
    ctx.fill();
    ctx.restore();

    // Eye scan lines
    ctx.strokeStyle = 'rgba(0, 255, 200, 0.15)';
    ctx.lineWidth = 0.4;
    ctx.beginPath(); ctx.moveTo(cx - 14, eyeY); ctx.lineTo(cx - 20, eyeY - 1); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(cx + 14, eyeY); ctx.lineTo(cx + 20, eyeY - 1); ctx.stroke();

    // Mouth (subtle line)
    ctx.beginPath();
    ctx.moveTo(cx - 4, baseY + 10);
    ctx.quadraticCurveTo(cx, baseY + 11.5, cx + 4, baseY + 10);
    ctx.strokeStyle = 'rgba(255, 42, 109, 0.4)';
    ctx.lineWidth = 0.8;
    ctx.stroke();

    // Head circuit details
    ctx.strokeStyle = 'rgba(0, 255, 200, 0.12)';
    ctx.lineWidth = 0.4;
    // Temple lines
    ctx.beginPath(); ctx.moveTo(cx - 16, baseY - 5); ctx.lineTo(cx - 12, baseY - 8); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(cx + 16, baseY - 5); ctx.lineTo(cx + 12, baseY - 8); ctx.stroke();
    // Forehead line
    ctx.beginPath(); ctx.moveTo(cx - 10, baseY - 12); ctx.lineTo(cx + 10, baseY - 12); ctx.stroke();
}

function drawHair(ctx, cx, baseY, t) {
    ctx.save();
    // Main hair mass
    const hairGrad = ctx.createLinearGradient(cx - 20, baseY - 25, cx + 20, baseY + 20);
    hairGrad.addColorStop(0, 'rgba(180, 0, 255, 0.35)');
    hairGrad.addColorStop(0.5, 'rgba(100, 0, 200, 0.2)');
    hairGrad.addColorStop(1, 'rgba(0, 255, 200, 0.1)');

    ctx.beginPath();
    ctx.moveTo(cx - 18, baseY - 5);
    ctx.quadraticCurveTo(cx - 25, baseY - 20, cx - 20, baseY - 30);
    ctx.quadraticCurveTo(cx - 10, baseY - 38, cx, baseY - 36);
    ctx.quadraticCurveTo(cx + 10, baseY - 38, cx + 20, baseY - 30);
    ctx.quadraticCurveTo(cx + 25, baseY - 20, cx + 18, baseY - 5);
    ctx.quadraticCurveTo(cx + 22, baseY + 5, cx + 24, baseY + 20);
    ctx.quadraticCurveTo(cx + 20, baseY + 30, cx + 15, baseY + 25);
    ctx.quadraticCurveTo(cx + 12, baseY + 5, cx + 10, baseY - 5);
    ctx.quadraticCurveTo(cx, baseY - 25, cx - 10, baseY - 5);
    ctx.quadraticCurveTo(cx - 12, baseY + 5, cx - 15, baseY + 25);
    ctx.quadraticCurveTo(cx - 20, baseY + 30, cx - 24, baseY + 20);
    ctx.quadraticCurveTo(cx - 22, baseY + 5, cx - 18, baseY - 5);
    ctx.closePath();
    ctx.fillStyle = hairGrad;
    ctx.fill();

    // Hair strands (flowing down)
    ctx.strokeStyle = 'rgba(180, 0, 255, 0.2)';
    ctx.lineWidth = 0.8;
    for (let i = -2; i <= 2; i++) {
        const sx = cx + i * 7;
        const flow = Math.sin(t + i) * 2;
        ctx.beginPath();
        ctx.moveTo(sx, baseY - 20);
        ctx.quadraticCurveTo(sx + i * 4 + flow, baseY + 10, sx + i * 3 + flow * 2, baseY + 40);
        ctx.stroke();
    }

    // Neon hair streaks
    ctx.strokeStyle = 'rgba(0, 255, 200, 0.25)';
    ctx.lineWidth = 0.6;
    ctx.beginPath();
    ctx.moveTo(cx - 5, baseY - 30);
    ctx.quadraticCurveTo(cx - 8 + Math.sin(t) * 2, baseY, cx - 6, baseY + 35);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(cx + 5, baseY - 30);
    ctx.quadraticCurveTo(cx + 8 + Math.sin(t + 1) * 2, baseY, cx + 6, baseY + 35);
    ctx.stroke();

    ctx.restore();
}

function drawArm(ctx, x, y, side, t) {
    const armWave = Math.sin(t * 0.6 + side) * 2;
    ctx.save();

    // Upper arm
    ctx.strokeStyle = 'rgba(0, 255, 200, 0.4)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.quadraticCurveTo(x + side * 18, y + 25 + armWave, x + side * 22, y + 50);
    ctx.stroke();

    // Shoulder joint
    ctx.fillStyle = 'rgba(0, 255, 200, 0.3)';
    ctx.beginPath(); ctx.arc(x, y, 4, 0, Math.PI * 2); ctx.fill();

    // Elbow joint
    ctx.beginPath(); ctx.arc(x + side * 18, y + 30, 3, 0, Math.PI * 2); ctx.fill();

    // Forearm
    ctx.beginPath();
    ctx.moveTo(x + side * 18, y + 30);
    ctx.quadraticCurveTo(x + side * 24, y + 50 + armWave, x + side * 20, y + 65);
    ctx.stroke();

    // Hand
    ctx.beginPath();
    ctx.arc(x + side * 20, y + 68, 4, 0, Math.PI * 2);
    ctx.strokeStyle = 'rgba(0, 255, 200, 0.3)';
    ctx.stroke();

    ctx.restore();
}

function drawLeg(ctx, x, y, side, t) {
    const legMove = Math.sin(t * 0.5 + side * 2) * 1;
    ctx.save();

    // Upper leg
    ctx.strokeStyle = 'rgba(0, 255, 200, 0.35)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(x + legMove, y + 40);
    ctx.stroke();

    // Knee joint
    ctx.fillStyle = 'rgba(0, 255, 200, 0.25)';
    ctx.beginPath(); ctx.arc(x + legMove, y + 42, 3, 0, Math.PI * 2); ctx.fill();

    // Lower leg
    ctx.beginPath();
    ctx.moveTo(x + legMove, y + 44);
    ctx.lineTo(x + legMove * 0.5, y + 80);
    ctx.stroke();

    // Foot
    ctx.beginPath();
    ctx.moveTo(x + legMove * 0.5, y + 80);
    ctx.lineTo(x + legMove * 0.5 + side * 8, y + 84);
    ctx.strokeStyle = 'rgba(0, 255, 200, 0.3)';
    ctx.stroke();

    ctx.restore();
}

function drawParticles(ctx, cx, h, t) {
    ctx.save();
    for (let i = 0; i < 20; i++) {
        const seed = i * 137.508;
        const x = cx + Math.sin(seed + t * 0.3) * (30 + i * 3);
        const y = ((seed + t * 20) % h);
        const size = 0.5 + Math.sin(seed) * 0.5;
        const alpha = 0.2 + Math.sin(t + seed) * 0.15;
        ctx.fillStyle = `rgba(0, 255, 200, ${alpha})`;
        ctx.beginPath(); ctx.arc(x, y, size, 0, Math.PI * 2); ctx.fill();
    }
    ctx.restore();
}

function animateAvatar() {
    frame++;
    drawAvatar();
}

document.addEventListener('DOMContentLoaded', () => {
    drawAvatar();
    setInterval(animateAvatar, 50);
});
