#!/usr/bin/env node
/**
 * Safely export Admin-approved AI Feedback rows into ai-service training directories:
 *   - Vision: ai-service/data/feedback_approved/vision/<safe_word>/<hash>.jpg
 *   - Chat SFT: ai-service/data/chat_sft/feedback_approved.jsonl (+ chat images)
 *
 * Usage:
 *   node scripts/export-approved-feedback.js [--batch-name batch_20261205] [--include-exported] [--dry-run]
 */

require('dotenv').config({ path: require('path').resolve(__dirname, '../.env') });
const fs = require('fs');
const fsp = fs.promises;
const path = require('path');
const { Op } = require('sequelize');
const { AiFeedback, Vocabulary, Topic, sequelize } = require('../src/models');
const { feedbackStorage, normalizeHash, scrubPiiAndTokens } = require('../src/utils/feedbackStorage');

const SYSTEM_PROMPT =
  'Bạn là trợ lý từ vựng Mỹ thuật & Thủ công mỹ nghệ EngLearn. Đọc đoạn ngữ cảnh tiếng Việt (và hình ảnh nếu có), chọn đúng chủ đề và tối đa 5 thuật ngữ CHỈ nằm trong danh sách ứng viên được cung cấp. Nếu ngoài phạm vi mỹ thuật/mỹ nghệ, đặt is_ood=true và items=[]. Chỉ trả về JSON hợp lệ.';

function parseArgs(argv) {
  const args = {
    batchName: '',
    includeExported: false,
    dryRun: false
  };
  for (let i = 0; i < argv.length; i += 1) {
    const token = argv[i];
    if (token === '--dry-run') {
      args.dryRun = true;
    } else if (token === '--include-exported') {
      args.includeExported = true;
    } else if (token === '--batch-name' && argv[i + 1]) {
      args.batchName = String(argv[i + 1]).trim();
      i += 1;
    }
  }
  if (!args.batchName) {
    const now = new Date();
    const pad = (n) => String(n).padStart(2, '0');
    args.batchName = `batch_${now.getUTCFullYear()}${pad(now.getUTCMonth() + 1)}${pad(now.getUTCDate())}_${pad(now.getUTCHours())}${pad(now.getUTCMinutes())}${pad(now.getUTCSeconds())}`;
  }
  return args;
}

function safeDirSegment(word) {
  return String(word || '')
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9_-]+/g, '_')
    .replace(/^_+|_+$/g, '') || 'unknown';
}

async function run() {
  const opts = parseArgs(process.argv.slice(2));
  const aiServiceDir = path.resolve(__dirname, '../../ai-service');
  const visionOutDir = path.join(aiServiceDir, 'data', 'feedback_approved', 'vision');
  const chatImgOutDir = path.join(aiServiceDir, 'data', 'feedback_approved', 'chat');
  const chatJsonlPath = path.join(aiServiceDir, 'data', 'chat_sft', 'feedback_approved.jsonl');

  const where = { review_status: 'approved' };
  if (!opts.includeExported) {
    where.exported_batch = { [Op.is]: null };
  }

  const [rows, vocabRows, topicRows] = await Promise.all([
    AiFeedback.findAll({ where, order: [['id', 'ASC']] }),
    Vocabulary.findAll({ attributes: ['id', 'word', 'meaning_vi', 'topic_id'] }),
    Topic.findAll({ attributes: ['id', 'name', 'name_vi'] })
  ]);

  const vocabByWord = new Map(vocabRows.map((v) => [String(v.word).toLowerCase(), v]));
  const topicById = new Map(topicRows.map((t) => [t.id, t]));

  if (!opts.dryRun) {
    await fsp.mkdir(visionOutDir, { recursive: true });
    await fsp.mkdir(chatImgOutDir, { recursive: true });
    await fsp.mkdir(path.dirname(chatJsonlPath), { recursive: true });
  }

  let visionExported = 0;
  let chatExported = 0;
  let skipped = 0;
  const exportedIds = [];
  const jsonlLines = [];

  for (const row of rows) {
    if (row.source === 'vision') {
      const targetWord = row.corrected_word || (row.is_correct ? row.predicted_word : null);
      const validHash = normalizeHash(row.image_hash);
      const matchedVocab = targetWord ? vocabByWord.get(String(targetWord).toLowerCase()) : null;
      if (!validHash || !row.image_path || !matchedVocab) {
        skipped += 1;
        continue;
      }

      const imgBuf = await feedbackStorage.readFeedbackImageSafe(validHash);
      if (!imgBuf) {
        skipped += 1;
        continue;
      }

      const classDir = path.join(visionOutDir, safeDirSegment(matchedVocab.word));
      const destFile = path.join(classDir, `${validHash}.jpg`);
      if (!opts.dryRun) {
        await fsp.mkdir(classDir, { recursive: true });
        await fsp.writeFile(destFile, imgBuf);
      }
      visionExported += 1;
      exportedIds.push(row.id);
      continue;
    }

    if (row.source === 'chat') {
      const scrubbedContext = scrubPiiAndTokens(row.input_context || '', 2000);
      if (!scrubbedContext) {
        skipped += 1;
        continue;
      }

      const targetWord = row.corrected_word || (row.is_correct ? row.predicted_word : null);
      const matchedVocab = targetWord ? vocabByWord.get(String(targetWord).toLowerCase()) : null;
      if (!matchedVocab) {
        skipped += 1;
        continue;
      }

      const targetTopicId = row.corrected_topic_id || matchedVocab.topic_id || row.predicted_topic_id || 1;
      const topic = topicById.get(targetTopicId);
      const topicVi = topic?.name_vi || 'Mỹ thuật & Thủ công mỹ nghệ';

      let relImagePath = null;
      const validHash = normalizeHash(row.image_hash);
      if (validHash && row.image_path) {
        const imgBuf = await feedbackStorage.readFeedbackImageSafe(validHash);
        if (imgBuf) {
          relImagePath = `data/feedback_approved/chat/${validHash}.jpg`;
          if (!opts.dryRun) {
            await fsp.writeFile(path.join(chatImgOutDir, `${validHash}.jpg`), imgBuf);
          }
        }
      }

      const targetJson = {
        is_ood: false,
        reply: `Ngữ cảnh bạn mô tả thuộc chủ đề **${topicVi}**. Thuật ngữ phù hợp: ${matchedVocab.word} (${matchedVocab.meaning_vi || ''}).`,
        predicted_topic_id: targetTopicId,
        items: [
          {
            word: matchedVocab.word,
            confidence: 0.95,
            reason_vi: `Được kiểm duyệt từ phản hồi người dùng cho chủ đề ${topicVi}.`
          }
        ]
      };

      const userContent = [];
      if (relImagePath) {
        userContent.push({ type: 'image' });
      }
      userContent.push({
        type: 'text',
        text: `Ngữ cảnh người dùng: ${scrubbedContext}\nDanh sách ứng viên hợp lệ:\n- ${matchedVocab.word} | topic_id=${targetTopicId} (${topicVi}) | meaning_vi=${matchedVocab.meaning_vi || ''}`
      });

      const entry = {
        id: `fb-${row.id}`,
        split: 'train',
        batch: opts.batchName,
        context: scrubbedContext,
        image_path: relImagePath,
        is_ood: false,
        target_topic_id: targetTopicId,
        target_words: [matchedVocab.word],
        target_json: targetJson,
        messages: [
          { role: 'system', content: [{ type: 'text', text: SYSTEM_PROMPT }] },
          { role: 'user', content: userContent },
          { role: 'assistant', content: [{ type: 'text', text: JSON.stringify(targetJson) }] }
        ]
      };

      jsonlLines.push(JSON.stringify(entry));
      chatExported += 1;
      exportedIds.push(row.id);
    }
  }

  if (!opts.dryRun && jsonlLines.length > 0) {
    await fsp.appendFile(chatJsonlPath, jsonlLines.join('\n') + '\n', 'utf8');
  }

  if (!opts.dryRun && exportedIds.length > 0) {
    await AiFeedback.update(
      { exported_batch: opts.batchName },
      { where: { id: { [Op.in]: exportedIds } } }
    );
  }

  console.log(
    JSON.stringify(
      {
        dryRun: opts.dryRun,
        batchName: opts.batchName,
        totalApprovedScanned: rows.length,
        visionExported,
        chatExported,
        skipped
      },
      null,
      2
    )
  );
}

run()
  .catch((err) => {
    console.error('[export-approved-feedback] Failed:', err);
    process.exitCode = 1;
  })
  .finally(async () => {
    await sequelize.close().catch(() => {});
  });
