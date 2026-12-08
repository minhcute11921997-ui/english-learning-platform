const fs = require('fs');
const fsp = fs.promises;
const path = require('path');
const crypto = require('crypto');
const sharp = require('sharp');
const { Op } = require('sequelize');
const config = require('../config/app');

const HASH_REGEX = /^[a-f0-9]{64}$/;
const TMP_TTL_MS = 30 * 60 * 1000;
const TMP_MAX_ENTRIES = 500;
const TMP_MAX_BYTES = 200 * 1024 * 1024;
const FEEDBACK_MAX_BYTES = 2 * 1024 * 1024 * 1024;
const MAX_INPUT_PIXELS = 4096 * 4096;

const CONTROL_TOKEN_REGEX = /<\|(?:im_start|im_end|vision_start|vision_end|endoftext|pad|system|user|assistant)\|?>|<\/?s>/gi;
const EMAIL_REGEX = /[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}/g;
const PHONE_REGEX = /(?:\+84|0)(?:[\s.-]?\d){8,10}/g;

function normalizeHash(imageHash) {
  if (typeof imageHash !== 'string') return null;
  const cleaned = imageHash.trim().toLowerCase();
  return HASH_REGEX.test(cleaned) ? cleaned : null;
}

function scrubPiiAndTokens(text, maxLen = 2000) {
  if (typeof text !== 'string') return '';
  return text
    .replace(CONTROL_TOKEN_REGEX, '')
    .replace(EMAIL_REGEX, '[email]')
    .replace(PHONE_REGEX, '[phone]')
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, maxLen);
}

class FeedbackStorage {
  constructor(options = {}) {
    this.tmpDir = path.resolve(options.tmpDir || config.ai.tmpStorageDir);
    this.feedbackDir = path.resolve(options.feedbackDir || config.ai.feedbackStorageDir);
    this.tmpTtlMs = options.tmpTtlMs || TMP_TTL_MS;
    this.tmpMaxEntries = options.tmpMaxEntries || TMP_MAX_ENTRIES;
    this.tmpMaxBytes = options.tmpMaxBytes || TMP_MAX_BYTES;
    this.feedbackMaxBytes = options.feedbackMaxBytes || FEEDBACK_MAX_BYTES;
    /** @type {Map<string, { userId: string|number, imageHash: string, sizeBytes: number, expiresAt: number }>} */
    this.tempIndex = new Map();
  }

  _safeResolveInside(baseDir, fileName) {
    const resolvedBase = path.resolve(baseDir);
    const resolvedTarget = path.resolve(resolvedBase, fileName);
    if (!resolvedTarget.startsWith(resolvedBase + path.sep)) {
      throw new Error('Unsafe storage path resolution');
    }
    return resolvedTarget;
  }

  async _ensureDirs() {
    await fsp.mkdir(this.tmpDir, { recursive: true });
    await fsp.mkdir(this.feedbackDir, { recursive: true });
  }

  async _dirSizeBytes(dirPath) {
    try {
      const entries = await fsp.readdir(dirPath, { withFileTypes: true });
      let total = 0;
      for (const entry of entries) {
        if (!entry.isFile() || !entry.name.endsWith('.jpg')) continue;
        const stat = await fsp.stat(path.join(dirPath, entry.name)).catch(() => null);
        if (stat) total += stat.size;
      }
      return total;
    } catch {
      return 0;
    }
  }

  async _atomicWrite(targetPath, buffer) {
    const rand = crypto.randomBytes(6).toString('hex');
    const tmpPath = `${targetPath}.${rand}.tmp`;
    await fsp.writeFile(tmpPath, buffer);
    await fsp.rename(tmpPath, targetPath);
  }

  async sanitizeImageBuffer(rawBuffer) {
    if (!Buffer.isBuffer(rawBuffer) || rawBuffer.length === 0) {
      throw new Error('Empty image buffer');
    }
    // Re-encoding without .withMetadata() strips EXIF/GPS/ICC profiles and blocks polyglots.
    return sharp(rawBuffer, { limitInputPixels: MAX_INPUT_PIXELS })
      .rotate()
      .resize(768, 768, { fit: 'inside', withoutEnlargement: true })
      .jpeg({ quality: 85 })
      .toBuffer();
  }

  _hasActiveTempRef(imageHash, now = Date.now()) {
    for (const entry of this.tempIndex.values()) {
      if (entry.imageHash === imageHash && entry.expiresAt > now) {
        return true;
      }
    }
    return false;
  }

  async _evictTempIfNeeded(incomingBytes) {
    const now = Date.now();
    for (const [key, entry] of this.tempIndex.entries()) {
      if (entry.expiresAt <= now) {
        this.tempIndex.delete(key);
        if (!this._hasActiveTempRef(entry.imageHash, now)) {
          const p = this._safeResolveInside(this.tmpDir, `${entry.imageHash}.jpg`);
          await fsp.unlink(p).catch(() => {});
        }
      }
    }

    let currentBytes = 0;
    const uniqueSizes = new Map();
    for (const entry of this.tempIndex.values()) {
      if (!uniqueSizes.has(entry.imageHash)) {
        uniqueSizes.set(entry.imageHash, entry.sizeBytes);
        currentBytes += entry.sizeBytes;
      }
    }

    while (
      this.tempIndex.size >= this.tmpMaxEntries ||
      (currentBytes + incomingBytes > this.tmpMaxBytes && this.tempIndex.size > 0)
    ) {
      const oldestKey = this.tempIndex.keys().next().value;
      const oldest = this.tempIndex.get(oldestKey);
      this.tempIndex.delete(oldestKey);
      if (oldest && !this._hasActiveTempRef(oldest.imageHash, now)) {
        const p = this._safeResolveInside(this.tmpDir, `${oldest.imageHash}.jpg`);
        await fsp.unlink(p).catch(() => {});
        currentBytes = Math.max(0, currentBytes - oldest.sizeBytes);
      }
    }
  }

  async cacheTempImage({ userId, imageBuffer, imageHash }) {
    if (userId === undefined || userId === null || userId === '') return null;
    const validHash = normalizeHash(imageHash);
    if (!validHash) return null;

    const cleanBuffer = await this.sanitizeImageBuffer(imageBuffer);
    await this._ensureDirs();
    await this._evictTempIfNeeded(cleanBuffer.length);

    const tmpFilePath = this._safeResolveInside(this.tmpDir, `${validHash}.jpg`);
    await this._atomicWrite(tmpFilePath, cleanBuffer);

    const key = `${userId}:${validHash}`;
    // Refresh insertion order for LRU eviction.
    this.tempIndex.delete(key);
    this.tempIndex.set(key, {
      userId,
      imageHash: validHash,
      sizeBytes: cleanBuffer.length,
      expiresAt: Date.now() + this.tmpTtlMs
    });
    return validHash;
  }

  async promoteFeedbackImage({ userId, imageHash }) {
    if (userId === undefined || userId === null || userId === '') return null;
    const validHash = normalizeHash(imageHash);
    if (!validHash) return null;

    const key = `${userId}:${validHash}`;
    const entry = this.tempIndex.get(key);
    if (!entry || entry.expiresAt < Date.now()) {
      this.tempIndex.delete(key);
      return null;
    }

    await this._ensureDirs();
    const targetPath = this._safeResolveInside(this.feedbackDir, `${validHash}.jpg`);
    const relPath = `feedback_images/${validHash}.jpg`;

    if (fs.existsSync(targetPath)) {
      return relPath;
    }

    const tmpPath = this._safeResolveInside(this.tmpDir, `${validHash}.jpg`);
    let cleanBuffer;
    try {
      cleanBuffer = await fsp.readFile(tmpPath);
    } catch {
      return null;
    }

    const currentFeedbackBytes = await this._dirSizeBytes(this.feedbackDir);
    if (currentFeedbackBytes + cleanBuffer.length > this.feedbackMaxBytes) {
      console.warn('[FeedbackStorage] Feedback image storage quota exceeded, skipping save.');
      return null;
    }

    await this._atomicWrite(targetPath, cleanBuffer);
    return relPath;
  }

  async readFeedbackImageSafe(imageHash) {
    const validHash = normalizeHash(imageHash);
    if (!validHash) return null;
    try {
      const targetPath = this._safeResolveInside(this.feedbackDir, `${validHash}.jpg`);
      return await fsp.readFile(targetPath);
    } catch {
      return null;
    }
  }

  async deleteFeedbackImageIfOrphaned(imageHash, AiFeedbackModel) {
    const validHash = normalizeHash(imageHash);
    if (!validHash || !AiFeedbackModel) return false;

    const remaining = await AiFeedbackModel.count({
      where: {
        image_hash: validHash,
        image_path: { [Op.ne]: null }
      }
    });
    if (remaining > 0) return false;

    const targetPath = this._safeResolveInside(this.feedbackDir, `${validHash}.jpg`);
    try {
      await fsp.unlink(targetPath);
      return true;
    } catch (err) {
      if (err.code === 'ENOENT') return false;
      throw err;
    }
  }

  async cleanupExpiredTempFiles() {
    const now = Date.now();
    const activeHashes = new Set();
    for (const [key, entry] of this.tempIndex.entries()) {
      if (entry.expiresAt <= now) {
        this.tempIndex.delete(key);
      } else {
        activeHashes.add(entry.imageHash);
      }
    }

    try {
      const entries = await fsp.readdir(this.tmpDir, { withFileTypes: true });
      for (const entry of entries) {
        if (!entry.isFile()) continue;
        const hashMatch = entry.name.match(/^([a-f0-9]{64})\.jpg$/);
        if (!hashMatch || !activeHashes.has(hashMatch[1])) {
          await fsp.unlink(path.join(this.tmpDir, entry.name)).catch(() => {});
        }
      }
    } catch {
      // Directory may not exist yet.
    }
  }
}

const feedbackStorage = new FeedbackStorage();

module.exports = {
  FeedbackStorage,
  feedbackStorage,
  HASH_REGEX,
  normalizeHash,
  scrubPiiAndTokens
};
