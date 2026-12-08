const ApiResponse = require('../utils/apiResponse');
const AppError = require('../utils/AppError');
const catchAsync = require('../utils/catchAsync');
const visionService = require('../services/vision.service');
const { feedbackStorage, normalizeHash, scrubPiiAndTokens } = require('../utils/feedbackStorage');

let feedbackTableSynced = false;

async function ensureFeedbackTableReady(AiFeedback) {
  if (!feedbackTableSynced && typeof AiFeedback.sync === 'function') {
    await AiFeedback.sync();
    feedbackTableSynced = true;
  }
}

/**
 * POST /api/ai/identify
 * Nhận file ảnh mỹ thuật/mỹ nghệ, trả về thuật ngữ tiếng Anh khớp trong DB.
 */
const identifyImage = catchAsync(async (req, res) => {
  if (!req.file || !req.file.buffer) {
    throw new AppError('Vui lòng chọn hoặc kéo thả một hình ảnh để nhận diện.', 400);
  }

  // Strict off-topic rejection if caller attempts to pass free-form text prompts
  const textAttempt = req.body?.prompt || req.body?.question || req.body?.message;
  if (typeof textAttempt === 'string' && textAttempt.trim().length > 0) {
    return ApiResponse.success(
      res,
      {
        status: 'out_of_scope',
        tier: 0,
        cached: false,
        message: 'Chatbox chỉ nhận diện hình ảnh theo 60 thuật ngữ mỹ thuật & mỹ nghệ trong EngLearn, không hỗ trợ hỏi đáp tự do.',
        matches: [],
        facets: []
      },
      'Chỉ hỗ trợ nhận diện hình ảnh mỹ thuật/mỹ nghệ'
    );
  }

  const result = await visionService.identifyImage(req.file.buffer, {
    action: req.body?.action,
    userId: req.user?.id
  });

  if (result.status === 'out_of_scope') {
    return ApiResponse.success(res, result, 'Ảnh nằm ngoài phạm vi mỹ thuật/mỹ nghệ');
  }

  return ApiResponse.success(res, result, 'Nhận diện hình ảnh thành công');
});

/**
 * GET /api/ai/refine/:jobId
 * Lấy kết quả tinh chỉnh bất đồng bộ nếu AI_TIER2_MODE=async
 */
const getRefineStatus = catchAsync(async (req, res) => {
  const job = visionService.getRefineJob(req.params.jobId);
  if (!job) {
    throw new AppError('Không tìm thấy tác vụ tinh chỉnh hoặc đã hết hạn.', 404);
  }
  return ApiResponse.success(res, job, 'Lấy trạng thái tinh chỉnh thành công');
});

/**
 * POST /api/ai/feedback
 * Ghi nhận phản hồi Đúng/Sai của người dùng (không lưu ảnh gốc).
 */
const submitFeedback = catchAsync(async (req, res) => {
  const {
    imageHash,
    embId,
    predictedWord,
    correctedWord,
    isCorrect,
    tier,
    confidence,
    comment,
    allowImageSave
  } = req.body || {};

  const normalizedHash = normalizeHash(imageHash);
  if (!normalizedHash) {
    throw new AppError('Mã định danh ảnh (imageHash) không hợp lệ.', 400);
  }
  if (typeof isCorrect !== 'boolean') {
    throw new AppError('Thiếu trường xác nhận isCorrect (boolean).', 400);
  }

  let normalizedCorrected = null;
  if (!isCorrect) {
    if (!correctedWord || typeof correctedWord !== 'string' || !correctedWord.trim()) {
      throw new AppError('Vui lòng chọn nhãn đúng khi đánh dấu AI nhận diện sai.', 400);
    }
    const vocabMap = await visionService.getVocabMap();
    const matchedVocab = vocabMap.get(correctedWord.trim().toLowerCase());
    if (!matchedVocab) {
      throw new AppError('Thuật ngữ chỉnh sửa không tồn tại trong hệ thống.', 400);
    }
    normalizedCorrected = matchedVocab.word;
  } else if (correctedWord && typeof correctedWord === 'string') {
    normalizedCorrected = correctedWord.trim().slice(0, 100);
  }

  const { AiFeedback } = require('../models');
  await ensureFeedbackTableReady(AiFeedback);

  if (typeof AiFeedback.findOne === 'function') {
    const existing = await AiFeedback.findOne({
      where: { user_id: req.user.id, image_hash: normalizedHash, source: 'vision' }
    });
    if (existing) {
      throw new AppError('Bạn đã gửi phản hồi cho hình ảnh này trước đó.', 409);
    }
  }

  let imagePath = null;
  if (!isCorrect && allowImageSave !== false) {
    imagePath = await feedbackStorage.promoteFeedbackImage({
      userId: req.user.id,
      imageHash: normalizedHash
    });
  }

  const scrubbedComment = comment ? scrubPiiAndTokens(String(comment), 500) : null;

  const record = await AiFeedback.create({
    source: 'vision',
    user_id: req.user.id,
    image_hash: normalizedHash,
    image_path: imagePath,
    predicted_word: predictedWord ? String(predictedWord).slice(0, 100) : null,
    corrected_word: normalizedCorrected,
    is_correct: isCorrect,
    comment: scrubbedComment || null,
    tier: typeof tier === 'number' ? tier : null,
    confidence: typeof confidence === 'number' ? confidence : null,
    review_status: 'pending'
  });

  if (embId) {
    visionService
      .forwardFeedbackVector({
        embId,
        predictedWord,
        correctedWord: normalizedCorrected,
        isCorrect
      })
      .catch(() => {});
  }

  return ApiResponse.created(
    res,
    { id: record.id, imageSaved: Boolean(imagePath) },
    'Cảm ơn phản hồi của bạn! Hệ thống đã ghi nhận để cải thiện độ chính xác.'
  );
});

/**
 * POST /api/ai/chat
 * Nhận đoạn ngữ cảnh tiếng Việt (có thể kèm ảnh), trả về chủ đề & các mục từ phù hợp.
 */
const chatRecommend = catchAsync(async (req, res) => {
  const rawContext = req.body?.context ?? req.body?.message ?? '';
  const context = typeof rawContext === 'string' ? rawContext.trim() : '';
  const imageBuffer = req.file?.buffer || null;

  if (!context && !imageBuffer) {
    throw new AppError('Vui lòng nhập đoạn ngữ cảnh tiếng Việt hoặc tải lên một hình ảnh.', 400);
  }
  if (context.length > 2000) {
    throw new AppError('Đoạn ngữ cảnh quá dài (tối đa 2000 ký tự).', 400);
  }

  const rawTopK = req.body?.topK ?? req.body?.top_k;
  const topK = rawTopK !== undefined ? Math.max(1, Math.min(10, parseInt(rawTopK, 10) || 5)) : 5;
  const rawTopicId = req.body?.topicId ?? req.body?.topic_id;
  const topicId = rawTopicId !== undefined && String(rawTopicId).trim() !== '' ? parseInt(rawTopicId, 10) : null;

  const result = await visionService.chatRecommend({
    context,
    imageBuffer,
    topK,
    topicId: Number.isFinite(topicId) ? topicId : null,
    userId: req.user?.id
  });

  if (result.status === 'out_of_scope') {
    return ApiResponse.success(res, result, 'Ngữ cảnh nằm ngoài phạm vi mỹ thuật/mỹ nghệ');
  }

  return ApiResponse.success(res, result, 'Gợi ý mục từ theo ngữ cảnh thành công');
});

/**
 * POST /api/ai/chat-feedback
 * Ghi nhận đánh giá Hữu ích / Chưa sát cho kết quả gợi ý ngữ cảnh tiếng Việt.
 */
const submitChatFeedback = catchAsync(async (req, res) => {
  const {
    context,
    imageHash,
    predictedTopicId,
    predictedWords,
    isHelpful,
    correctedWord,
    correctedTopicId,
    comment,
    route,
    allowImageSave
  } = req.body || {};

  if (!context || typeof context !== 'string' || !context.trim()) {
    throw new AppError('Thiếu ngữ cảnh (context) để ghi nhận phản hồi.', 400);
  }
  if (typeof isHelpful !== 'boolean') {
    throw new AppError('Thiếu trường xác nhận isHelpful (boolean).', 400);
  }

  let normalizedHash = null;
  if (imageHash !== undefined && imageHash !== null && String(imageHash).trim() !== '') {
    normalizedHash = normalizeHash(String(imageHash));
    if (!normalizedHash) {
      throw new AppError('Mã định danh ảnh (imageHash) không hợp lệ.', 400);
    }
  }

  let normalizedCorrectedWord = null;
  if (typeof correctedWord === 'string' && correctedWord.trim()) {
    const vocabMap = await visionService.getVocabMap();
    const matchedVocab = vocabMap.get(correctedWord.trim().toLowerCase());
    if (!matchedVocab) {
      throw new AppError('Thuật ngữ chỉnh sửa không tồn tại trong hệ thống.', 400);
    }
    normalizedCorrectedWord = matchedVocab.word;
  }

  const parsedPredictedTopicId = Number.isInteger(Number(predictedTopicId)) && Number(predictedTopicId) > 0
    ? Number(predictedTopicId)
    : null;
  const parsedCorrectedTopicId = Number.isInteger(Number(correctedTopicId)) && Number(correctedTopicId) > 0
    ? Number(correctedTopicId)
    : null;

  const cleanedWords = Array.isArray(predictedWords)
    ? predictedWords.map((w) => String(w || '').trim().slice(0, 100)).filter(Boolean).slice(0, 10)
    : [];

  const scrubbedContext = scrubPiiAndTokens(context, 2000);
  const scrubbedComment = comment ? scrubPiiAndTokens(String(comment), 500) : null;
  const normalizedRoute = typeof route === 'string' ? route.trim().slice(0, 64) : null;

  let imagePath = null;
  if (!isHelpful && allowImageSave !== false && normalizedHash) {
    imagePath = await feedbackStorage.promoteFeedbackImage({
      userId: req.user.id,
      imageHash: normalizedHash
    });
  }

  const { AiFeedback } = require('../models');
  await ensureFeedbackTableReady(AiFeedback);

  const record = await AiFeedback.create({
    source: 'chat',
    user_id: req.user.id,
    image_hash: normalizedHash,
    image_path: imagePath,
    input_context: scrubbedContext,
    predicted_topic_id: parsedPredictedTopicId,
    predicted_words: cleanedWords,
    predicted_word: cleanedWords[0] || null,
    corrected_word: normalizedCorrectedWord,
    corrected_topic_id: parsedCorrectedTopicId,
    is_correct: isHelpful,
    comment: scrubbedComment || null,
    route: normalizedRoute || null,
    review_status: 'pending'
  });

  visionService
    .submitChatFeedback({
      context: scrubbedContext,
      predictedTopicId: parsedPredictedTopicId,
      predictedWords: cleanedWords,
      isHelpful,
      correctedWord: normalizedCorrectedWord,
      comment: scrubbedComment,
      route: normalizedRoute
    })
    .catch(() => {});

  return ApiResponse.created(
    res,
    { id: record.id, saved: true, imageSaved: Boolean(imagePath), recorded: true },
    'Cảm ơn phản hồi của bạn! Hệ thống đã lưu để cải thiện gợi ý ngữ cảnh.'
  );
});

/**
 * GET /api/ai/health
 * Kiểm tra trạng thái AI local (Tier 1 SigLIP + Tier 2 mode + queue metrics)
 */
const getAiHealth = catchAsync(async (req, res) => {
  const health = await visionService.checkHealth();
  return ApiResponse.success(res, health, 'Kiểm tra trạng thái AI thành công');
});

module.exports = {
  identifyImage,
  chatRecommend,
  submitChatFeedback,
  getRefineStatus,
  submitFeedback,
  getAiHealth
};
