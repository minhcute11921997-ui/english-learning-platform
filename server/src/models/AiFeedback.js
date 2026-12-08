const { DataTypes } = require('sequelize');

module.exports = (sequelize) => {
  const AiFeedback = sequelize.define('AiFeedback', {
    id: {
      type: DataTypes.INTEGER,
      autoIncrement: true,
      primaryKey: true
    },
    user_id: {
      type: DataTypes.INTEGER,
      allowNull: false,
      references: { model: 'users', key: 'id' }
    },
    source: {
      type: DataTypes.ENUM('vision', 'chat'),
      allowNull: false,
      defaultValue: 'vision',
      comment: 'Nguồn phản hồi: nhận diện ảnh (vision) hoặc gợi ý ngữ cảnh (chat)'
    },
    image_hash: {
      type: DataTypes.STRING(64),
      allowNull: true,
      comment: 'SHA-256 của ảnh đã chuẩn hóa (nullable với chat chỉ có text)'
    },
    image_path: {
      type: DataTypes.STRING(255),
      allowNull: true,
      comment: 'Đường dẫn tương đối ảnh feedback đã làm sạch EXIF'
    },
    input_context: {
      type: DataTypes.TEXT,
      allowNull: true,
      comment: 'Ngữ cảnh tiếng Việt đã lọc PII/token (dùng cho chat)'
    },
    predicted_topic_id: {
      type: DataTypes.INTEGER,
      allowNull: true,
      comment: 'Chủ đề AI dự đoán'
    },
    predicted_words: {
      type: DataTypes.JSON,
      allowNull: true,
      comment: 'Danh sách top-k từ AI gợi ý'
    },
    predicted_word: {
      type: DataTypes.STRING(100),
      allowNull: true,
      comment: 'Nhãn AI dự đoán'
    },
    corrected_word: {
      type: DataTypes.STRING(100),
      allowNull: true,
      comment: 'Nhãn đúng do người dùng hoặc Admin chọn'
    },
    corrected_topic_id: {
      type: DataTypes.INTEGER,
      allowNull: true,
      comment: 'Chủ đề đúng do Admin chọn khi duyệt'
    },
    is_correct: {
      type: DataTypes.BOOLEAN,
      allowNull: false,
      comment: 'Người dùng xác nhận dự đoán đúng/hữu ích hay sai/chưa sát'
    },
    comment: {
      type: DataTypes.STRING(500),
      allowNull: true,
      comment: 'Ghi chú bổ sung từ người dùng (đã lọc PII/token)'
    },
    route: {
      type: DataTypes.STRING(64),
      allowNull: true,
      comment: 'Nhánh xử lý AI (vlm, fast_path, vlm_slow_path, probe_blend...)'
    },
    model_version: {
      type: DataTypes.STRING(64),
      allowNull: true,
      comment: 'Phiên bản model AI tại thời điểm suy luận'
    },
    tier: {
      type: DataTypes.INTEGER,
      allowNull: true,
      comment: 'Tầng AI đã trả kết quả'
    },
    confidence: {
      type: DataTypes.FLOAT,
      allowNull: true,
      comment: 'Độ tin cậy dự đoán'
    },
    review_status: {
      type: DataTypes.ENUM('pending', 'approved', 'rejected'),
      allowNull: false,
      defaultValue: 'pending',
      comment: 'Trạng thái kiểm duyệt dữ liệu huấn luyện'
    },
    reviewed_by: {
      type: DataTypes.INTEGER,
      allowNull: true,
      references: { model: 'users', key: 'id' },
      comment: 'ID Admin đã duyệt mẫu feedback'
    },
    reviewed_at: {
      type: DataTypes.DATE,
      allowNull: true,
      comment: 'Thời điểm Admin duyệt'
    },
    exported_batch: {
      type: DataTypes.STRING(64),
      allowNull: true,
      comment: 'Mã đợt export dataset đã đưa mẫu này vào huấn luyện'
    }
  }, {
    tableName: 'ai_feedback',
    indexes: [
      { fields: ['user_id'] },
      { fields: ['image_hash'] },
      { fields: ['is_correct'] },
      { fields: ['source', 'review_status'] },
      { fields: ['review_status', 'exported_batch'] }
    ]
  });

  return AiFeedback;
};
