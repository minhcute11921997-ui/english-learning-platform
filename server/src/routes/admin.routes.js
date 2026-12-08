const express = require('express');
const adminController = require('../controllers/admin.controller');
const { authenticate, authorize } = require('../middleware/auth');

const router = express.Router();

router.use(authenticate);
router.use(authorize('admin'));

// Quản trị người dùng
router.get('/users', adminController.getUsers);
router.put('/users/:id/role', adminController.updateUserRole);
router.put('/users/:id/status', adminController.toggleUserStatus);

// Quản trị từ vựng mỹ thuật & mỹ nghệ
router.post('/vocabularies', adminController.createVocabulary);
router.put('/vocabularies/:id', adminController.updateVocabulary);
router.delete('/vocabularies/:id', adminController.deleteVocabulary);

// Nhật ký thao tác quản trị (Audit Logs)
router.get('/audit-logs', adminController.getAuditLogs);

// Kiểm duyệt AI Feedback (Human-in-the-loop Data Flywheel)
router.get('/ai-feedback', adminController.getAiFeedbacks);
router.get('/ai-feedback/:id/image', adminController.getAiFeedbackImage);
router.patch('/ai-feedback/:id/review', adminController.reviewAiFeedback);
router.delete('/ai-feedback/:id', adminController.deleteAiFeedback);

module.exports = router;
