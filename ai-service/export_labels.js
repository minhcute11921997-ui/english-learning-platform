/**
 * Export all Fine Arts & Crafts topics and vocabulary items from artVocabData.js
 * to ai-service/labels.json (17 topics / 388 verified items).
 */
const fs = require('fs');
const path = require('path');
const { topicsData, vocabByTopic } = require('../server/src/seeders/artVocabData');

const topicMap = Object.fromEntries(topicsData.map((t) => [String(t.id), t]));
const labels = [];
const topicCounts = {};

const VISUAL_CANDIDATE_TOPIC_IDS = new Set([1, 2, 3, 7, 11, 15, 16]);
const synonymsPath = path.join(__dirname, 'data', 'synonyms_vi.json');
let synonymsMap = {};
try {
  if (fs.existsSync(synonymsPath)) {
    synonymsMap = JSON.parse(fs.readFileSync(synonymsPath, 'utf8'));
  }
} catch {
  synonymsMap = {};
}

const manifestPath = path.join(__dirname, 'data', 'full_dataset', 'manifest.json');
let manifestCounts = {};
try {
  if (fs.existsSync(manifestPath)) {
    const m = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
    manifestCounts = m.counts || {};
  }
} catch {
  manifestCounts = {};
}

for (const [topicId, items] of Object.entries(vocabByTopic)) {
  const topic = topicMap[topicId];
  const tid = Number(topicId);
  topicCounts[tid] = items.length;
  for (const item of items) {
    const imgCount = Number(manifestCounts[item.word] || 0);
    labels.push({
      word: item.word,
      topic_id: tid,
      topic_name: topic?.name || '',
      topic_name_vi: topic?.name_vi || '',
      meaning_vi: item.meaning_vi,
      synonyms_vi: Array.isArray(synonymsMap[item.word]) ? synonymsMap[item.word] : [],
      image_url: item.image_url,
      image_alt: item.image_alt || '',
      cultural_note: item.cultural_note || '',
      source_ref: item.source_ref || '',
      subtopic_vi: item.subtopic_vi || topic?.name_vi || '',
      domain: item.domain || (tid === 1 || (tid >= 3 && tid <= 10) ? 'Types of Paintings' : 'Fine Crafts & Handicrafts'),
      vision_enabled: tid <= 2 || imgCount >= 80,
      vision_candidate: VISUAL_CANDIDATE_TOPIC_IDS.has(tid)
    });
  }
}

const topics = topicsData.map((t) => ({
  id: Number(t.id),
  name: t.name,
  name_vi: t.name_vi,
  description: t.description || '',
  icon: t.icon || '',
  count: topicCounts[Number(t.id)] || 0
}));

const outPath = path.join(__dirname, 'labels.json');
fs.writeFileSync(
  outPath,
  JSON.stringify(
    {
      model_default: 'google/siglip-so400m-patch14-384',
      topics,
      labels
    },
    null,
    2
  ),
  'utf8'
);
console.log(`Exported ${topics.length} topics / ${labels.length} labels to ${outPath}`);
