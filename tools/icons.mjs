// Original Mood Pixels icon: a serene 3x3 botanical mood pixel grid on warm linen paper.
import { deflateSync, crc32 } from 'node:zlib';
import { mkdirSync, writeFileSync } from 'node:fs';

function u32(n) {
  const b = Buffer.alloc(4);
  b.writeUInt32BE(n);
  return b;
}

function chunk(type, data) {
  const input = Buffer.concat([Buffer.from(type), data]);
  return Buffer.concat([u32(data.length), input, u32(crc32(input))]);
}

function inRoundedRect(x, y, rx, ry, rw, rh, rad) {
  if (x < rx || x > rx + rw || y < ry || y > ry + rh) return false;
  const cx = Math.min(Math.max(x, rx + rad), rx + rw - rad);
  const cy = Math.min(Math.max(y, ry + rad), ry + rh - rad);
  const dx = x - cx;
  const dy = y - cy;
  return dx * dx + dy * dy <= rad * rad;
}

const palette = [
  [0xd99a3e, 0x79a385, 0x79a385],
  [0x79a385, 0xd99a3e, 0xcdc6b6],
  [0x4e5d7a, 0x7b93a6, 0x79a385]
];

const bg = 0xf5f3ec;
const frame = 0xe1ddd2;

mkdirSync('icons', { recursive: true });
for (const n of [180, 192, 512]) {
  const data = Buffer.alloc((n * 3 + 1) * n);
  const pad = n * 0.14;
  const gap = n * 0.05;
  const cell = (n - pad * 2 - gap * 2) / 3;
  const rad = cell * 0.22;
  const borderPad = n * 0.05;

  for (let y = 0; y < n; y++) {
    for (let x = 0; x < n; x++) {
      let color = bg;
      const px = x + 0.5;
      const py = y + 0.5;
      // Subtle linen outer ring inside icon margin
      const inOuter = inRoundedRect(px, py, borderPad, borderPad, n - borderPad * 2, n - borderPad * 2, n * 0.16);
      const inInner = inRoundedRect(px, py, borderPad + n * 0.012, borderPad + n * 0.012, n - (borderPad + n * 0.012) * 2, n - (borderPad + n * 0.012) * 2, n * 0.148);
      if (inOuter && !inInner) color = frame;

      for (let r = 0; r < 3; r++) {
        for (let c = 0; c < 3; c++) {
          const rx = pad + c * (cell + gap);
          const ry = pad + r * (cell + gap);
          if (inRoundedRect(px, py, rx, ry, cell, cell, rad)) {
            color = palette[r][c];
          }
        }
      }
      data.writeUIntBE(color, y * (n * 3 + 1) + 1 + x * 3, 3);
    }
  }
  const png = Buffer.concat([
    Buffer.from('89504e470d0a1a0a', 'hex'),
    chunk('IHDR', Buffer.concat([u32(n), u32(n), Buffer.from([8, 2, 0, 0, 0])])),
    chunk('IDAT', deflateSync(data)),
    chunk('IEND', Buffer.alloc(0))
  ]);
  writeFileSync('icons/app-' + n + '.png', png);
}
