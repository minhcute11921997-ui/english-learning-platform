import { useState, useEffect, useRef, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { toast } from 'react-hot-toast';
import { aiApi, vocabApi } from '../../api/services';
import useAuthStore from '../../stores/authStore';
import AddToListModal from '../../components/vocab/AddToListModal';
import {
  HiOutlinePhoto,
  HiOutlineArrowUpTray,
  HiOutlineTrash,
  HiOutlineBookmark,
  HiOutlineCheckCircle,
  HiOutlineArrowTopRightOnSquare,
  HiOutlineExclamationTriangle,
  HiOutlineChatBubbleLeftRight,
  HiOutlinePaperAirplane,
  HiOutlineXMark,
  HiOutlineHandThumbUp,
  HiOutlineHandThumbDown
} from 'react-icons/hi2';
import { HiVolumeUp } from 'react-icons/hi';

const STORAGE_KEY = 'englearn_ai_vision_history_v3';
const CONTEXT_STORAGE_KEY = 'englearn_ai_context_chat_v1';
const MAX_HISTORY_ITEMS = 12;
const MAX_CONTEXT_CHARS = 400;

const SAMPLE_ARTWORKS = [
  { label: 'Tranh khắc gỗ', url: '/images/vocab/printmaking.jpg' },
  { label: 'Sơn dầu', url: '/images/vocab/oil_painting.jpg' },
  { label: 'Màu nước', url: '/images/vocab/watercolor.jpg' },
  { label: 'Gốm sứ', url: '/images/vocab/ceramics.jpg' },
  { label: 'Sơn mài', url: '/images/vocab/lacquerware.jpg' },
  { label: 'Origami', url: '/images/vocab/origami.jpg' }
];

const SAMPLE_CONTEXTS = [
  'Họa sĩ đặt khung vải toan lên giá vẽ, dùng dao trộn màu trét sơn dày nổi khối impasto.',
  'Nghệ nhân chuốt đất sét trên bàn xoay rồi đưa vào lò nung để tạo gốm tráng men ngọc.',
  'Tìm hiểu các sản phẩm làng nghề Việt Nam như tranh Đông Hồ, nón lá và dệt lụa tơ tằm.',
  'Bức tranh tĩnh vật sử dụng ánh sáng tương phản sáng tối mạnh mẽ và điểm nhấn ở tiền cảnh.'
];

function loadSavedHistory(historyKey) {
  try {
    const raw = localStorage.getItem(historyKey);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

async function processClientImage(fileOrBlob) {
  return new Promise((resolve) => {
    const img = new Image();
    const objUrl = URL.createObjectURL(fileOrBlob);
    img.onload = () => {
      try {
        const thumbScale = Math.min(1, 260 / Math.max(img.width, img.height));
        const thumbCanvas = document.createElement('canvas');
        thumbCanvas.width = Math.max(1, Math.round(img.width * thumbScale));
        thumbCanvas.height = Math.max(1, Math.round(img.height * thumbScale));
        thumbCanvas.getContext('2d').drawImage(img, 0, 0, thumbCanvas.width, thumbCanvas.height);
        const previewUrl = thumbCanvas.toDataURL('image/jpeg', 0.72);

        const upScale = Math.min(1, 640 / Math.max(img.width, img.height));
        const upCanvas = document.createElement('canvas');
        upCanvas.width = Math.max(1, Math.round(img.width * upScale));
        upCanvas.height = Math.max(1, Math.round(img.height * upScale));
        upCanvas.getContext('2d').drawImage(img, 0, 0, upCanvas.width, upCanvas.height);

        upCanvas.toBlob(
          (blob) => {
            resolve({ previewUrl, uploadBlob: blob || fileOrBlob });
          },
          'image/jpeg',
          0.86
        );
      } catch {
        resolve({ previewUrl: '', uploadBlob: fileOrBlob });
      } finally {
        URL.revokeObjectURL(objUrl);
      }
    };
    img.onerror = () => {
      URL.revokeObjectURL(objUrl);
      resolve({ previewUrl: '', uploadBlob: fileOrBlob });
    };
    img.src = objUrl;
  });
}

export default function AiChatPage() {
  const userId = useAuthStore(state => state.user?.id);
  const [activeTab, setActiveTab] = useState('context');
  const [aiHealth, setAiHealth] = useState(null);

  useEffect(() => {
    let active = true;
    aiApi
      .health()
      .then((hRes) => {
        if (active) setAiHealth(hRes.data || { ready: false });
      })
      .catch(() => {
        if (active) setAiHealth({ ready: false });
      });
    return () => {
      active = false;
    };
  }, []);

  if (userId == null) return null;

  return (
    <div className="image-lab">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-5 border-b border-slate-200 pb-3">
        <div className="inline-flex rounded-xl bg-slate-100 p-1 gap-1" role="tablist" aria-label="Chế độ trợ lý AI">
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'context'}
            onClick={() => setActiveTab('context')}
            className={`px-3.5 py-2 rounded-lg text-xs sm:text-sm font-semibold inline-flex items-center gap-2 transition-colors cursor-pointer ${
              activeTab === 'context'
                ? 'bg-white text-slate-900 shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <HiOutlineChatBubbleLeftRight className="w-4 h-4" />
            Chat ngữ cảnh (Tiếng Việt + Ảnh)
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'vision'}
            onClick={() => setActiveTab('vision')}
            className={`px-3.5 py-2 rounded-lg text-xs sm:text-sm font-semibold inline-flex items-center gap-2 transition-colors cursor-pointer ${
              activeTab === 'vision'
                ? 'bg-white text-slate-900 shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <HiOutlinePhoto className="w-4 h-4" />
            Nhận diện ảnh nhanh
          </button>
        </div>

        <span className={aiHealth?.ready ? 'image-lab-status is-ready' : 'image-lab-status'}>
          {aiHealth == null
            ? 'Đang kiểm tra dịch vụ'
            : aiHealth.ready
              ? `AI sẵn sàng (${aiHealth.chat?.num_items || aiHealth.tier1?.numClasses || 388} mục)`
              : 'Dịch vụ AI chưa sẵn sàng'}
        </span>
      </div>

      {activeTab === 'context' ? (
        <ContextChat key={`ctx-${userId}`} historyKey={`${CONTEXT_STORAGE_KEY}:${userId}`} />
      ) : (
        <ImageLookup key={`vis-${userId}`} historyKey={`${STORAGE_KEY}:${userId}`} />
      )}
    </div>
  );
}

function ContextChat({ historyKey }) {
  const [messages, setMessages] = useState(() => loadSavedHistory(historyKey));
  const [contextText, setContextText] = useState('');
  const [attachedFile, setAttachedFile] = useState(null);
  const [attachedPreview, setAttachedPreview] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [selectedVocabForList, setSelectedVocabForList] = useState(null);
  const [learnedIds, setLearnedIds] = useState({});
  const [feedbackSent, setFeedbackSent] = useState({});
  const [openFeedbackMsgId, setOpenFeedbackMsgId] = useState(null);
  const [feedbackDraft, setFeedbackDraft] = useState({
    correctedWord: '',
    comment: '',
    allowImageSave: true
  });
  const [isSendingFeedback, setIsSendingFeedback] = useState(false);

  const fileInputRef = useRef(null);
  const latestResultRef = useRef(null);
  const scrollOnResult = useRef(false);
  const busy = useRef(false);

  useEffect(() => {
    try {
      localStorage.setItem(historyKey, JSON.stringify(messages.slice(-MAX_HISTORY_ITEMS)));
    } catch {
      // Ignore quota errors
    }
  }, [messages, historyKey]);

  useEffect(() => {
    if (isSubmitting || !scrollOnResult.current) return;
    scrollOnResult.current = false;
    latestResultRef.current?.scrollIntoView({ block: 'nearest' });
  }, [messages, isSubmitting]);

  const handleAttachFile = useCallback(async (file) => {
    if (!file) return;
    const validTypes = ['image/jpeg', 'image/jpg', 'image/png', 'image/webp'];
    if (file.type && !validTypes.includes(file.type)) {
      toast.error('Chỉ hỗ trợ ảnh JPG, PNG hoặc WEBP.');
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      toast.error('Kích thước ảnh tối đa là 5MB.');
      return;
    }
    const { previewUrl, uploadBlob } = await processClientImage(file);
    setAttachedFile({ blob: uploadBlob, name: file.name || 'context.jpg' });
    setAttachedPreview(previewUrl);
  }, []);

  useEffect(() => {
    const handlePaste = (e) => {
      const items = e.clipboardData?.items;
      if (!items) return;
      for (const item of items) {
        if (item.type.startsWith('image/')) {
          const blob = item.getAsFile();
          if (blob) {
            handleAttachFile(blob);
            break;
          }
        }
      }
    };
    window.addEventListener('paste', handlePaste);
    return () => window.removeEventListener('paste', handlePaste);
  }, [handleAttachFile]);

  const handleSpeak = (word) => {
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(word);
      u.lang = 'en-US';
      u.rate = 0.9;
      window.speechSynthesis.speak(u);
    } else {
      toast.error('Trình duyệt không hỗ trợ phát âm');
    }
  };

  const handleMarkLearned = async (vocab) => {
    if (!vocab?.id) return;
    try {
      await vocabApi.markAsLearned(vocab.id);
      setLearnedIds((prev) => ({ ...prev, [vocab.id]: true }));
      toast.success(`Đã thêm "${vocab.word}" vào lộ trình ôn tập!`);
    } catch (err) {
      toast.error(err.response?.data?.message || err.message || 'Không thể lưu tiến độ');
    }
  };

  const handleSubmit = async (overrideText = null) => {
    if (busy.current) return;
    const textToSend = (overrideText !== null ? overrideText : contextText).trim();
    const fileToSend = overrideText !== null ? null : attachedFile;
    const previewToShow = overrideText !== null ? '' : attachedPreview;

    if (!textToSend && !fileToSend) {
      toast.error('Vui lòng nhập ngữ cảnh tiếng Việt hoặc đính kèm hình ảnh.');
      return;
    }

    busy.current = true;
    scrollOnResult.current = true;
    setIsSubmitting(true);

    const userMsgId = `cu-${Date.now()}`;
    setMessages((prev) => [
      ...prev.slice(-(MAX_HISTORY_ITEMS - 1)),
      {
        id: userMsgId,
        role: 'user',
        text: textToSend,
        previewUrl: previewToShow,
        fileName: fileToSend?.name || '',
        createdAt: new Date().toISOString()
      }
    ]);

    if (overrideText === null) {
      setContextText('');
      setAttachedFile(null);
      setAttachedPreview('');
    }

    try {
      const formData = new FormData();
      formData.append('context', textToSend);
      formData.append('topK', '5');
      if (fileToSend?.blob) {
        formData.append('image', fileToSend.blob, fileToSend.name || 'context.jpg');
      }

      const res = await aiApi.chat(formData);
      const data = res.data;
      setMessages((prev) => [
        ...prev.slice(-(MAX_HISTORY_ITEMS - 1)),
        {
          id: `ca-${Date.now()}`,
          role: 'assistant',
          queryContext: textToSend,
          result: data,
          createdAt: new Date().toISOString()
        }
      ]);
    } catch (err) {
      const errMsg = err.response?.data?.message || err.message || 'Không thể kết nối dịch vụ AI ngữ cảnh.';
      toast.error(errMsg);
      setMessages((prev) => [
        ...prev.slice(-(MAX_HISTORY_ITEMS - 1)),
        {
          id: `ce-${Date.now()}`,
          role: 'assistant',
          error: errMsg,
          createdAt: new Date().toISOString()
        }
      ]);
    } finally {
      busy.current = false;
      setIsSubmitting(false);
    }
  };

  const handleClearHistory = () => {
    setMessages([]);
    try { localStorage.removeItem(historyKey); } catch { /* Storage is optional. */ }
    toast.success('Đã xóa lịch sử chat ngữ cảnh');
  };

  const handleChatFeedback = async (msg, isHelpful, options = {}) => {
    const ctx = msg.queryContext || '';
    if (!ctx || feedbackSent[msg.id]) return;

    if (!isHelpful && !options.confirmed) {
      setOpenFeedbackMsgId(msg.id);
      setFeedbackDraft({
        correctedWord: '',
        comment: '',
        allowImageSave: true
      });
      return;
    }

    try {
      setIsSendingFeedback(true);
      await aiApi.chatFeedback({
        context: ctx,
        imageHash: msg.result?.imageHash || null,
        predictedTopicId: msg.result?.predictedTopic?.id ?? null,
        predictedWords: (msg.result?.items || []).map((it) => it.word),
        isHelpful,
        correctedWord: options.correctedWord?.trim() || null,
        comment: options.comment?.trim() || null,
        route: msg.result?.route || null,
        allowImageSave: isHelpful ? false : Boolean(options.allowImageSave)
      });
      setFeedbackSent((prev) => ({ ...prev, [msg.id]: isHelpful ? 'helpful' : 'not_helpful' }));
      setOpenFeedbackMsgId(null);
      toast.success('Đã ghi nhận đánh giá của bạn!');
    } catch (err) {
      toast.error(err?.message || 'Không thể gửi phản hồi lúc này');
    } finally {
      setIsSendingFeedback(false);
    }
  };

  return (
    <>
      <header className="image-lab-header page-heading">
        <div>
          <h1 className="page-title">Gợi ý từ vựng theo ngữ cảnh</h1>
          <p className="page-description">
            Mô tả tác phẩm, kỹ thuật, dụng cụ mỹ thuật hoặc làng nghề bằng tiếng Việt (có thể kèm ảnh) để nhận chủ đề và các mục từ liên quan.
          </p>
        </div>
        {messages.length > 0 && (
          <div className="image-lab-actions">
            <button type="button" className="btn btn-secondary gap-1.5" disabled={isSubmitting} onClick={handleClearHistory}>
              <HiOutlineTrash className="w-4 h-4" aria-hidden="true" />
              Xóa lịch sử
            </button>
          </div>
        )}
      </header>

      <div className="bg-white border border-slate-200 rounded-2xl p-4 sm:p-5 shadow-xs space-y-3">
        <textarea
          rows={3}
          maxLength={MAX_CONTEXT_CHARS}
          value={contextText}
          onChange={(e) => setContextText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault();
              handleSubmit();
            }
          }}
          placeholder="Ví dụ: Họa sĩ dùng dao trộn màu trét lớp sơn dầu dày trên toan để tạo hiệu ứng nổi khối..."
          className="w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-500 resize-y"
          disabled={isSubmitting}
        />

        {attachedPreview && (
          <div className="flex items-center gap-3 bg-slate-50 border border-slate-200 rounded-xl p-2 w-fit">
            <img src={attachedPreview} alt={attachedFile?.name || 'Ảnh đính kèm'} className="w-16 h-12 object-cover rounded-lg" />
            <span className="text-xs text-slate-600 max-w-44 truncate">{attachedFile?.name}</span>
            <button
              type="button"
              onClick={() => {
                setAttachedFile(null);
                setAttachedPreview('');
              }}
              className="p-1 rounded-lg text-slate-500 hover:text-rose-600 hover:bg-rose-50 cursor-pointer"
              title="Bỏ ảnh đính kèm"
            >
              <HiOutlineXMark className="w-4 h-4" />
            </button>
          </div>
        )}

        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <input
              ref={fileInputRef}
              type="file"
              accept="image/jpeg,image/png,image/webp"
              className="hidden"
              onChange={(e) => {
                const picked = e.target.files?.[0];
                if (picked) handleAttachFile(picked);
                e.target.value = '';
              }}
            />
            <button
              type="button"
              disabled={isSubmitting}
              onClick={() => fileInputRef.current?.click()}
              className="btn btn-secondary gap-1.5 text-xs"
            >
              <HiOutlinePhoto className="w-4 h-4" />
              Đính kèm ảnh (tùy chọn)
            </button>
            <span className="text-[11px] text-slate-400 hidden sm:inline">Nhấn Enter để gửi · Có thể dán ảnh (Ctrl+V)</span>
          </div>

          <div className="flex items-center gap-3">
            <span className={`text-[11px] tabular-nums ${contextText.length >= 360 ? 'text-amber-600 font-medium' : 'text-slate-400'}`}>
              {contextText.length}/{MAX_CONTEXT_CHARS}
            </span>
            <button
              type="button"
              disabled={isSubmitting || (!contextText.trim() && !attachedFile)}
              onClick={() => handleSubmit()}
              className="btn btn-primary gap-2"
            >
              <HiOutlinePaperAirplane className="w-4 h-4" />
              {isSubmitting ? 'Đang phân tích…' : 'Phân tích ngữ cảnh'}
            </button>
          </div>
        </div>
      </div>

      <section className="image-lab-samples" aria-labelledby="ctx-samples-heading">
        <h2 id="ctx-samples-heading">Gợi ý ngữ cảnh mẫu</h2>
        <div className="grid sm:grid-cols-2 gap-2.5">
          {SAMPLE_CONTEXTS.map((sample) => (
            <button
              key={sample}
              type="button"
              disabled={isSubmitting}
              onClick={() => handleSubmit(sample)}
              className="text-left p-3 rounded-xl border border-slate-200 bg-white hover:border-blue-400 hover:bg-blue-50/40 text-xs sm:text-sm text-slate-700 transition-colors cursor-pointer disabled:opacity-50"
            >
              “{sample}”
            </button>
          ))}
        </div>
      </section>

      {(messages.length > 0 || isSubmitting) && (
        <section className="image-lab-thread" aria-labelledby="ctx-result-heading" aria-busy={isSubmitting}>
          <h2 id="ctx-result-heading">Kết quả phân tích ngữ cảnh</h2>
          <div className="image-lab-thread-items">
            {messages.map((msg, index) => {
              if (msg.role === 'user') {
                return (
                  <div key={msg.id} className="flex justify-end">
                    <div className="max-w-md bg-blue-600 text-white rounded-2xl rounded-tr-sm p-3 shadow-sm space-y-2">
                      {msg.previewUrl && (
                        <img src={msg.previewUrl} alt={msg.fileName || 'Ảnh ngữ cảnh'} className="w-56 h-40 object-cover rounded-xl bg-blue-700" />
                      )}
                      {msg.text && <p className="text-sm leading-relaxed">{msg.text}</p>}
                    </div>
                  </div>
                );
              }

              if (msg.error) {
                return (
                  <div key={msg.id} className="flex justify-start" ref={index === messages.length - 1 ? latestResultRef : null}>
                    <div className="max-w-lg bg-rose-50 border border-rose-200 text-rose-800 rounded-2xl rounded-tl-sm px-4 py-3 text-sm flex items-start gap-2.5">
                      <HiOutlineExclamationTriangle className="w-5 h-5 text-rose-600 shrink-0 mt-0.5" />
                      <span>{msg.error}</span>
                    </div>
                  </div>
                );
              }

              const result = msg.result;
              const topic = result?.predictedTopic;
              const items = Array.isArray(result?.items) ? result.items : [];

              return (
                <div key={msg.id} className="flex justify-start" ref={index === messages.length - 1 ? latestResultRef : null}>
                  <div className="image-lab-result w-full max-w-2xl bg-white border border-slate-200 rounded-2xl p-4 sm:p-5 space-y-4">
                    {result?.status === 'out_of_scope' || items.length === 0 ? (
                      <div className="flex items-start gap-2.5 text-sm text-slate-700 bg-amber-50/70 border border-amber-200/80 rounded-xl p-3.5">
                        <HiOutlineExclamationTriangle className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
                        <p className="leading-relaxed">{result?.reply || 'Ngữ cảnh nằm ngoài chủ đề mỹ thuật & thủ công mỹ nghệ.'}</p>
                      </div>
                    ) : (
                      <>
                        <div className="space-y-2">
                          {topic && (
                            <div className="flex flex-wrap items-center gap-2 text-xs font-semibold">
                              <span className="text-slate-500">Chủ đề dự đoán:</span>
                              <Link
                                to={`/topics/${topic.id}`}
                                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-blue-50 text-blue-700 border border-blue-200 hover:bg-blue-100"
                              >
                                {topic.name_vi} ({topic.name})
                                <HiOutlineArrowTopRightOnSquare className="w-3.5 h-3.5" />
                              </Link>
                            </div>
                          )}
                          {result.reply && <p className="text-sm text-slate-700 leading-relaxed">{result.reply}</p>}
                        </div>

                        <div className="space-y-2.5">
                          {items.map((item) => {
                            const vocab = item.vocabulary;
                            const itemTopicId = item.topicId || vocab?.topic_id || topic?.id;
                            const topicItemUrl = itemTopicId && item.word
                              ? `/topics/${itemTopicId}?search=${encodeURIComponent(item.word)}`
                              : null;

                            return (
                              <div key={item.word} className="rounded-xl border border-slate-200 bg-slate-50/60 p-3.5 space-y-2">
                                <div className="flex flex-wrap items-center justify-between gap-2">
                                  <div className="flex flex-wrap items-center gap-2">
                                    <span className="text-base font-extrabold text-slate-900">{item.word}</span>
                                    <button
                                      type="button"
                                      onClick={() => handleSpeak(item.word)}
                                      className="p-1 rounded-lg bg-blue-50 text-blue-600 hover:bg-blue-100 cursor-pointer"
                                      title="Nghe phát âm"
                                    >
                                      <HiVolumeUp className="w-3.5 h-3.5" />
                                    </button>
                                    <span className="text-sm font-semibold text-blue-700">{item.meaningVi}</span>
                                  </div>
                                  <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200">
                                    {Math.round((item.confidence || 0) * 100)}% phù hợp
                                  </span>
                                </div>

                                {item.reasonVi && <p className="text-xs text-slate-600">{item.reasonVi}</p>}
                                {item.culturalNote && <p className="text-xs text-slate-500">{item.culturalNote}</p>}

                                <div className="flex flex-wrap gap-2 pt-0.5">
                                  {topicItemUrl && (
                                    <Link
                                      to={topicItemUrl}
                                      className="px-2.5 py-1 rounded-lg text-xs font-semibold border bg-white text-blue-700 border-blue-200 hover:bg-blue-50 inline-flex items-center gap-1"
                                    >
                                      Xem trong chủ đề
                                      <HiOutlineArrowTopRightOnSquare className="w-3 h-3" />
                                    </Link>
                                  )}
                                  {vocab?.id && (
                                    <>
                                      <button
                                        type="button"
                                        onClick={() => setSelectedVocabForList(vocab)}
                                        className="px-2.5 py-1 rounded-lg text-xs font-semibold border bg-white text-slate-700 border-slate-200 hover:bg-slate-100 inline-flex items-center gap-1 cursor-pointer"
                                      >
                                        <HiOutlineBookmark className="w-3.5 h-3.5" />
                                        Thêm vào sổ từ
                                      </button>
                                      <button
                                        type="button"
                                        onClick={() => handleMarkLearned(vocab)}
                                        disabled={Boolean(learnedIds[vocab.id])}
                                        className={`px-2.5 py-1 rounded-lg text-xs font-semibold border inline-flex items-center gap-1 cursor-pointer ${
                                          learnedIds[vocab.id]
                                            ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                                            : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-100'
                                        }`}
                                      >
                                        <HiOutlineCheckCircle className="w-3.5 h-3.5" />
                                        {learnedIds[vocab.id] ? 'Đã đánh dấu học' : 'Đánh dấu đã học'}
                                      </button>
                                    </>
                                  )}
                                </div>
                              </div>
                            );
                          })}
                        </div>

                        <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-100 text-xs text-slate-500">
                          <div className="flex items-center gap-2">
                            {result.cached && (
                              <span className="px-2 py-0.5 rounded-full bg-slate-100 text-slate-600 font-medium">Cache</span>
                            )}
                            {result.route && (
                              <span className="px-2 py-0.5 rounded-full bg-slate-100 text-slate-600 font-medium">
                                {result.route === 'fast_path' ? 'Nhanh' : result.route === 'vlm_slow_path' ? 'VLM' : 'Ngữ cảnh'}
                              </span>
                            )}
                          </div>
                          {msg.queryContext && (
                            <div className="flex items-center gap-1.5">
                              <span>Gợi ý có sát ngữ cảnh?</span>
                              <button
                                type="button"
                                disabled={Boolean(feedbackSent[msg.id])}
                                onClick={() => handleChatFeedback(msg, true)}
                                className={`px-2 py-1 rounded-lg border inline-flex items-center gap-1 cursor-pointer ${
                                  feedbackSent[msg.id] === 'helpful'
                                    ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                                    : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
                                }`}
                              >
                                <HiOutlineHandThumbUp className="w-3.5 h-3.5" />
                                Hữu ích
                              </button>
                              <button
                                type="button"
                                disabled={Boolean(feedbackSent[msg.id]) || isSendingFeedback}
                                onClick={() => handleChatFeedback(msg, false)}
                                className={`px-2 py-1 rounded-lg border inline-flex items-center gap-1 cursor-pointer ${
                                  feedbackSent[msg.id] === 'not_helpful'
                                    ? 'bg-amber-50 text-amber-700 border-amber-200'
                                    : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
                                }`}
                              >
                                <HiOutlineHandThumbDown className="w-3.5 h-3.5" />
                                Chưa sát
                              </button>
                            </div>
                          )}
                        </div>
                        {openFeedbackMsgId === msg.id && !feedbackSent[msg.id] && (
                          <div className="mt-3 p-3 rounded-xl bg-amber-50/70 border border-amber-200 space-y-2.5 text-xs">
                            <p className="font-bold text-amber-900">Góp ý để cải thiện gợi ý AI</p>
                            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                              <input
                                type="text"
                                className="input text-xs py-1.5 bg-white"
                                maxLength={100}
                                placeholder="Thuật ngữ đúng (tuỳ chọn, vd: lacquerware)"
                                value={feedbackDraft.correctedWord}
                                onChange={(e) => setFeedbackDraft((d) => ({ ...d, correctedWord: e.target.value }))}
                              />
                              <input
                                type="text"
                                className="input text-xs py-1.5 bg-white"
                                maxLength={500}
                                placeholder="Ghi chú ngắn (tuỳ chọn)"
                                value={feedbackDraft.comment}
                                onChange={(e) => setFeedbackDraft((d) => ({ ...d, comment: e.target.value }))}
                              />
                            </div>
                            {msg.result?.imageHash && (
                              <label className="flex items-center gap-2 text-slate-700 cursor-pointer select-none">
                                <input
                                  type="checkbox"
                                  className="rounded border-slate-300"
                                  checked={feedbackDraft.allowImageSave}
                                  onChange={(e) => setFeedbackDraft((d) => ({ ...d, allowImageSave: e.target.checked }))}
                                />
                                <span>Cho phép lưu ảnh (đã xóa thông tin cá nhân) để cải thiện AI</span>
                              </label>
                            )}
                            <div className="flex justify-end gap-2">
                              <button
                                type="button"
                                disabled={isSendingFeedback}
                                onClick={() => setOpenFeedbackMsgId(null)}
                                className="px-2.5 py-1 rounded-lg border border-slate-200 bg-white text-slate-600 hover:bg-slate-50 cursor-pointer"
                              >
                                Hủy
                              </button>
                              <button
                                type="button"
                                disabled={isSendingFeedback}
                                onClick={() =>
                                  handleChatFeedback(msg, false, {
                                    confirmed: true,
                                    correctedWord: feedbackDraft.correctedWord,
                                    comment: feedbackDraft.comment,
                                    allowImageSave: feedbackDraft.allowImageSave
                                  })
                                }
                                className="px-3 py-1 rounded-lg bg-amber-600 text-white font-semibold hover:bg-amber-700 cursor-pointer disabled:opacity-50"
                              >
                                {isSendingFeedback ? 'Đang gửi...' : 'Gửi đánh giá'}
                              </button>
                            </div>
                          </div>
                        )}
                      </>
                    )}
                  </div>
                </div>
              );
            })}

            {isSubmitting && (
              <div className="flex justify-start">
                <div className="bg-white border border-slate-200 rounded-2xl rounded-tl-sm px-4 py-3 text-xs font-semibold text-slate-500 flex items-center gap-2.5 shadow-xs">
                  <span className="w-2.5 h-2.5 rounded-full bg-blue-600 animate-ping" />
                  Đang phân tích ngữ cảnh tiếng Việt…
                </div>
              </div>
            )}
          </div>
        </section>
      )}

      <AddToListModal
        isOpen={Boolean(selectedVocabForList)}
        onClose={() => setSelectedVocabForList(null)}
        vocab={selectedVocabForList}
      />
    </>
  );
}

function ImageLookup({ historyKey }) {
  const [messages, setMessages] = useState(() => loadSavedHistory(historyKey));
  const [isDragging, setIsDragging] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [selectedVocabForList, setSelectedVocabForList] = useState(null);
  const [learnedIds, setLearnedIds] = useState({});

  const fileInputRef = useRef(null);
  const latestResultRef = useRef(null);
  const scrollOnResult = useRef(false);
  const busy = useRef(false);

  useEffect(() => {
    try {
      localStorage.setItem(historyKey, JSON.stringify(messages.slice(-MAX_HISTORY_ITEMS)));
    } catch {
      // Ignore quota errors
    }
  }, [messages, historyKey]);

  useEffect(() => {
    if (isSubmitting || !scrollOnResult.current) return;
    scrollOnResult.current = false;
    latestResultRef.current?.scrollIntoView({ block: 'nearest' });
  }, [messages, isSubmitting]);

  const handleSpeak = (word) => {
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(word);
      u.lang = 'en-US';
      u.rate = 0.9;
      window.speechSynthesis.speak(u);
    } else {
      toast.error('Trình duyệt không hỗ trợ phát âm');
    }
  };

  const pollRefineJob = useCallback((msgId, jobId) => {
    let attempts = 0;
    const timer = setInterval(async () => {
      attempts += 1;
      try {
        const res = await aiApi.refineStatus(jobId);
        const job = res.data;
        if (job?.status === 'done' && job.result) {
          clearInterval(timer);
          setMessages((prev) =>
            prev.map((m) => (m.id === msgId ? { ...m, result: job.result } : m))
          );
        } else if (attempts >= 12) {
          clearInterval(timer);
        }
      } catch {
        clearInterval(timer);
      }
    }, 1200);
  }, []);

  const submitImageFile = useCallback(async (file, labelHint = '') => {
    if (!file || busy.current) return;
    const validTypes = ['image/jpeg', 'image/jpg', 'image/png', 'image/webp'];
    if (file.type && !validTypes.includes(file.type)) {
      toast.error('Chỉ hỗ trợ ảnh JPG, PNG hoặc WEBP.');
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      toast.error('Kích thước ảnh tối đa là 5MB.');
      return;
    }

    busy.current = true;
    scrollOnResult.current = true;
    setIsSubmitting(true);
    const { previewUrl, uploadBlob } = await processClientImage(file);
    const userMsgId = `u-${Date.now()}`;

    setMessages((prev) => [
      ...prev.slice(-(MAX_HISTORY_ITEMS - 1)),
      {
        id: userMsgId,
        role: 'user',
        previewUrl,
        fileName: labelHint || file.name || 'image.jpg',
        createdAt: new Date().toISOString()
      }
    ]);

    try {
      const formData = new FormData();
      formData.append('image', uploadBlob, file.name || 'upload.jpg');
      formData.append('action', 'identify');

      const res = await aiApi.identify(formData);
      const data = res.data;
      const assistantMsgId = `a-${Date.now()}`;

      setMessages((prev) => [
        ...prev.slice(-(MAX_HISTORY_ITEMS - 1)),
        {
          id: assistantMsgId,
          role: 'assistant',
          result: data,
          createdAt: new Date().toISOString()
        }
      ]);

      if (data?.preliminary && data?.refineJobId) {
        pollRefineJob(assistantMsgId, data.refineJobId);
      }
    } catch (err) {
      const status = err.response?.status;
      const retryAfter = err.response?.headers?.['retry-after'];
      const errMsg =
        status === 429
          ? `Hệ thống AI đang xử lý nhiều ảnh. Vui lòng đợi ${retryAfter || 3} giây rồi thử lại.`
          : err.response?.data?.message || err.message || 'Không thể kết nối dịch vụ AI local.';

      toast.error(errMsg);
      setMessages((prev) => [
        ...prev.slice(-(MAX_HISTORY_ITEMS - 1)),
        {
          id: `e-${Date.now()}`,
          role: 'assistant',
          error: errMsg,
          createdAt: new Date().toISOString()
        }
      ]);
    } finally {
      busy.current = false;
      setIsSubmitting(false);
    }
  }, [pollRefineJob]);

  useEffect(() => {
    const handlePaste = (e) => {
      const items = e.clipboardData?.items;
      if (!items) return;
      for (const item of items) {
        if (item.type.startsWith('image/')) {
          const blob = item.getAsFile();
          if (blob) {
            submitImageFile(blob, 'Ảnh dán từ Clipboard');
            break;
          }
        }
      }
    };
    window.addEventListener('paste', handlePaste);
    return () => window.removeEventListener('paste', handlePaste);
  }, [submitImageFile]);

  const handleSampleClick = async (sample) => {
    if (isSubmitting) return;
    try {
      const resp = await fetch(sample.url);
      if (!resp.ok) throw new Error('Không thể tải ảnh mẫu');
      const blob = await resp.blob();
      const file = new File([blob], `${sample.label}.jpg`, { type: blob.type || 'image/jpeg' });
      await submitImageFile(file, `Mẫu: ${sample.label}`);
    } catch {
      toast.error('Không thể tải ảnh mẫu');
    }
  };

  const handleMarkLearned = async (vocab) => {
    try {
      await vocabApi.markAsLearned(vocab.id);
      setLearnedIds((prev) => ({ ...prev, [vocab.id]: true }));
      toast.success(`Đã thêm "${vocab.word}" vào lộ trình ôn tập!`);
    } catch (err) {
      toast.error(err.response?.data?.message || err.message || 'Không thể lưu tiến độ');
    }
  };

  const handleClearHistory = () => {
    setMessages([]);
    try { localStorage.removeItem(historyKey); } catch { /* Storage is optional. */ }
    toast.success('Đã xóa lịch sử nhận diện');
  };

  return (
    <>
      <header className="image-lab-header page-heading">
        <div>
          <h1 className="page-title">Tra từ qua ảnh</h1>
          <p className="page-description">Gửi ảnh tác phẩm hoặc đồ thủ công để nhận gợi ý từ tiếng Anh liên quan.</p>
        </div>
        {messages.length > 0 && (
          <div className="image-lab-actions">
            <button type="button" className="btn btn-secondary gap-1.5" disabled={isSubmitting} onClick={handleClearHistory}>
              <HiOutlineTrash className="w-4 h-4" aria-hidden="true" />
              Xóa lịch sử
            </button>
          </div>
        )}
      </header>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setIsDragging(false);
          const dropped = e.dataTransfer?.files?.[0];
          if (dropped) submitImageFile(dropped);
        }}
        className={isDragging ? 'image-lab-drop is-dragging' : 'image-lab-drop'}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept="image/jpeg,image/png,image/webp"
          className="hidden"
          onChange={(e) => {
            const picked = e.target.files?.[0];
            if (picked) submitImageFile(picked);
            e.target.value = '';
          }}
        />

        <div>
          <div className="flex items-start gap-3">
            <HiOutlineArrowUpTray className="h-5 w-5 mt-0.5 text-blue-700 shrink-0" aria-hidden="true" />
            <div>
              <strong>Kéo thả hoặc dán ảnh vào đây</strong>
              <p>JPG, PNG hoặc WebP · Tối đa 5 MB</p>
            </div>
          </div>

          <button
            type="button"
            disabled={isSubmitting}
            onClick={() => fileInputRef.current?.click()}
            className="btn btn-primary shrink-0 gap-2 w-full sm:w-auto"
          >
            <HiOutlinePhoto className="w-4 h-4" />
            {isSubmitting ? 'Đang nhận diện…' : 'Chọn ảnh'}
          </button>
        </div>

      </div>

      <section className="image-lab-samples" aria-labelledby="sample-heading">
        <h2 id="sample-heading">Thử với ảnh mẫu</h2>
        <div className="image-lab-samples-grid">
          {SAMPLE_ARTWORKS.map(sample => (
            <button key={sample.label} type="button" className="image-lab-sample" disabled={isSubmitting}
              onClick={() => handleSampleClick(sample)}>
              <img src={sample.url} alt="" />
              <span>{sample.label}</span>
            </button>
          ))}
        </div>
      </section>

      {(messages.length > 0 || isSubmitting) && (
        <section className="image-lab-thread" aria-labelledby="result-heading" aria-busy={isSubmitting}>
          <h2 id="result-heading">Kết quả nhận diện</h2>
          <div className="image-lab-thread-items">
            {messages.map((msg, index) => {

            if (msg.role === 'user') {
              return (
                <div key={msg.id} className="flex justify-end">
                  <div className="max-w-xs bg-blue-600 text-white rounded-2xl rounded-tr-sm p-2.5 shadow-sm">
                    {msg.previewUrl && (
                      <img
                        src={msg.previewUrl}
                        alt={msg.fileName}
                        className="w-52 h-40 object-cover rounded-xl bg-blue-700"
                      />
                    )}
                    <div className="text-[11px] text-blue-100 mt-1.5 px-1 truncate">
                      {msg.fileName}
                    </div>
                  </div>
                </div>
              );
            }

            if (msg.error) {
              return (
                <div key={msg.id} className="flex justify-start" ref={index === messages.length - 1 ? latestResultRef : null}>
                  <div className="max-w-lg bg-rose-50 border border-rose-200 text-rose-800 rounded-2xl rounded-tl-sm px-4 py-3 text-sm flex items-start gap-2.5">
                    <HiOutlineExclamationTriangle className="w-5 h-5 text-rose-600 shrink-0 mt-0.5" />
                    <span>{msg.error}</span>
                  </div>
                </div>
              );
            }

            const result = msg.result;
            const primaryMatch = result?.matches?.[0];
            const vocab = primaryMatch?.vocabulary;
            const topic = vocab?.topic;
            const topicId = topic?.id || vocab?.topic_id;
            const topicLabel =
              topic?.name_vi ||
              (Number(vocab?.topic_id) === 2 ? 'Mỹ nghệ' : 'Các loại tranh');
            const topicUrl = topicId ? `/topics/${topicId}` : null;
            const topicItemUrl =
              topicId && vocab?.word
                ? `/topics/${topicId}?search=${encodeURIComponent(vocab.word)}`
                : null;

            return (
              <div key={msg.id} className="flex justify-start" ref={index === messages.length - 1 ? latestResultRef : null}>
                <div className="image-lab-result w-full max-w-xl bg-white border border-slate-200 p-4 sm:p-5 space-y-3">
                  {result.status === 'out_of_scope' || !vocab ? (
                    <div className="flex items-start gap-2.5 text-sm text-slate-700 bg-amber-50/70 border border-amber-200/80 rounded-xl p-3.5">
                      <HiOutlineExclamationTriangle className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
                      <p className="leading-relaxed">{result.message}</p>
                    </div>
                  ) : (
                    <>
                      <div className="space-y-2">
                        <div className="text-xs font-semibold text-blue-700">
                          Chủ đề:{' '}
                          {topicUrl ? (
                            <Link
                              to={topicUrl}
                              className="hover:underline inline-flex items-center gap-1"
                            >
                              {topicLabel}
                              {topic?.name ? ` (${topic.name})` : ''}
                            </Link>
                          ) : (
                            <span>{topicLabel}</span>
                          )}
                        </div>

                        <div className="flex flex-wrap items-center gap-2">
                          {topicItemUrl ? (
                            <Link
                              to={topicItemUrl}
                              className="text-xl font-extrabold text-slate-900 hover:text-blue-700 transition-colors"
                            >
                              <h3 className="inline">{vocab.word}</h3>
                            </Link>
                          ) : (
                            <h3 className="text-xl font-extrabold text-slate-900">
                              {vocab.word}
                            </h3>
                          )}
                          <button
                            type="button"
                            onClick={() => handleSpeak(vocab.word)}
                            className="p-1.5 rounded-lg bg-blue-50 text-blue-600 hover:bg-blue-100 transition-colors cursor-pointer"
                            title="Nghe phát âm"
                          >
                            <HiVolumeUp className="w-4 h-4" />
                          </button>
                          {vocab.part_of_speech && (
                            <span className="text-[11px] font-semibold uppercase px-2 py-0.5 rounded-md bg-slate-100 text-slate-600">
                              {vocab.part_of_speech}
                            </span>
                          )}
                        </div>

                        {vocab.pronunciation && (
                          <div className="text-xs font-mono text-slate-500">
                            {vocab.pronunciation}
                          </div>
                        )}

                        <div className="text-base font-bold text-blue-700">
                          {vocab.meaning_vi}
                        </div>
                      </div>

                      <div className="flex flex-wrap gap-2 pt-1">
                        {topicItemUrl && (
                          <Link
                            to={topicItemUrl}
                            className="px-3 py-1.5 rounded-xl text-xs font-semibold border bg-blue-50 text-blue-700 border-blue-200 hover:bg-blue-100 inline-flex items-center gap-1.5"
                          >
                            Xem đầu mục trong chủ đề
                            <HiOutlineArrowTopRightOnSquare className="w-3.5 h-3.5" />
                          </Link>
                        )}

                        <button
                          type="button"
                          onClick={() => setSelectedVocabForList(vocab)}
                          className="px-3 py-1.5 rounded-xl text-xs font-semibold border bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100 inline-flex items-center gap-1.5 cursor-pointer"
                        >
                          <HiOutlineBookmark className="w-4 h-4" />
                          Thêm vào sổ từ
                        </button>

                        <button
                          type="button"
                          onClick={() => handleMarkLearned(vocab)}
                          disabled={Boolean(learnedIds[vocab.id])}
                          className={`px-3 py-1.5 rounded-xl text-xs font-semibold border inline-flex items-center gap-1.5 cursor-pointer ${
                            learnedIds[vocab.id]
                              ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                              : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
                          }`}
                        >
                          <HiOutlineCheckCircle className="w-4 h-4" />
                          {learnedIds[vocab.id] ? 'Đã đánh dấu học' : 'Đánh dấu đã học'}
                        </button>
                      </div>
                    </>
                  )}
                </div>
              </div>
            );
            })}

        {isSubmitting && (
          <div className="flex justify-start">
            <div className="bg-white border border-slate-200 rounded-2xl rounded-tl-sm px-4 py-3 text-xs font-semibold text-slate-500 flex items-center gap-2.5 shadow-xs">
              <span className="w-2.5 h-2.5 rounded-full bg-blue-600 animate-ping" />
              Đang phân tích ảnh…
            </div>
          </div>
        )}
          </div>
        </section>
      )}

      <AddToListModal
        isOpen={Boolean(selectedVocabForList)}
        onClose={() => setSelectedVocabForList(null)}
        vocab={selectedVocabForList}
      />
    </>
  );
}
