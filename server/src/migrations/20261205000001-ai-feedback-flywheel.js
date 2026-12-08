'use strict';

async function getExistingTables(queryInterface) {
  const raw = await queryInterface.showAllTables();
  return new Set(
    raw.map((t) => (typeof t === 'string' ? t : Object.values(t)[0]).toLowerCase())
  );
}

async function addColIfMissing(queryInterface, table, existingCols, colName, definition) {
  if (!existingCols[colName]) {
    await queryInterface.addColumn(table, colName, definition);
  }
}

async function removeColIfPresent(queryInterface, table, existingCols, colName) {
  if (existingCols[colName]) {
    await queryInterface.removeColumn(table, colName);
  }
}

async function safeAddIndex(queryInterface, tableName, fields, options) {
  try {
    await queryInterface.addIndex(tableName, fields, options);
  } catch (err) {
    if (!/Duplicate key name|already exists/i.test(err.message)) {
      throw err;
    }
  }
}

async function safeRemoveIndex(queryInterface, tableName, indexName) {
  try {
    await queryInterface.removeIndex(tableName, indexName);
  } catch (err) {
    if (!/check that column\/key exists|does not exist|Unknown/i.test(err.message)) {
      throw err;
    }
  }
}

module.exports = {
  async up(queryInterface, Sequelize) {
    const existing = await getExistingTables(queryInterface);
    if (!existing.has('ai_feedback')) return;

    const cols = await queryInterface.describeTable('ai_feedback');

    if (cols.image_hash && cols.image_hash.allowNull === false) {
      await queryInterface.changeColumn('ai_feedback', 'image_hash', {
        type: Sequelize.STRING(64),
        allowNull: true
      });
    }

    await addColIfMissing(queryInterface, 'ai_feedback', cols, 'source', {
      type: Sequelize.ENUM('vision', 'chat'),
      allowNull: false,
      defaultValue: 'vision'
    });
    await addColIfMissing(queryInterface, 'ai_feedback', cols, 'image_path', {
      type: Sequelize.STRING(255),
      allowNull: true
    });
    await addColIfMissing(queryInterface, 'ai_feedback', cols, 'input_context', {
      type: Sequelize.TEXT,
      allowNull: true
    });
    await addColIfMissing(queryInterface, 'ai_feedback', cols, 'predicted_topic_id', {
      type: Sequelize.INTEGER,
      allowNull: true
    });
    await addColIfMissing(queryInterface, 'ai_feedback', cols, 'predicted_words', {
      type: Sequelize.JSON,
      allowNull: true
    });
    await addColIfMissing(queryInterface, 'ai_feedback', cols, 'corrected_topic_id', {
      type: Sequelize.INTEGER,
      allowNull: true
    });
    await addColIfMissing(queryInterface, 'ai_feedback', cols, 'comment', {
      type: Sequelize.STRING(500),
      allowNull: true
    });
    await addColIfMissing(queryInterface, 'ai_feedback', cols, 'route', {
      type: Sequelize.STRING(64),
      allowNull: true
    });
    await addColIfMissing(queryInterface, 'ai_feedback', cols, 'model_version', {
      type: Sequelize.STRING(64),
      allowNull: true
    });
    await addColIfMissing(queryInterface, 'ai_feedback', cols, 'review_status', {
      type: Sequelize.ENUM('pending', 'approved', 'rejected'),
      allowNull: false,
      defaultValue: 'pending'
    });
    await addColIfMissing(queryInterface, 'ai_feedback', cols, 'reviewed_by', {
      type: Sequelize.INTEGER,
      allowNull: true,
      references: { model: 'users', key: 'id' },
      onDelete: 'SET NULL'
    });
    await addColIfMissing(queryInterface, 'ai_feedback', cols, 'reviewed_at', {
      type: Sequelize.DATE,
      allowNull: true
    });
    await addColIfMissing(queryInterface, 'ai_feedback', cols, 'exported_batch', {
      type: Sequelize.STRING(64),
      allowNull: true
    });

    await safeAddIndex(queryInterface, 'ai_feedback', ['source', 'review_status'], {
      name: 'idx_ai_feedback_source_review'
    });
    await safeAddIndex(queryInterface, 'ai_feedback', ['review_status', 'exported_batch'], {
      name: 'idx_ai_feedback_review_export'
    });
    await safeAddIndex(queryInterface, 'ai_feedback', ['user_id', 'image_hash', 'source'], {
      name: 'idx_ai_feedback_user_hash_source'
    });
  },

  async down(queryInterface) {
    const existing = await getExistingTables(queryInterface);
    if (!existing.has('ai_feedback')) return;

    await safeRemoveIndex(queryInterface, 'ai_feedback', 'idx_ai_feedback_user_hash_source');
    await safeRemoveIndex(queryInterface, 'ai_feedback', 'idx_ai_feedback_review_export');
    await safeRemoveIndex(queryInterface, 'ai_feedback', 'idx_ai_feedback_source_review');

    const cols = await queryInterface.describeTable('ai_feedback');
    const addedCols = [
      'exported_batch',
      'reviewed_at',
      'reviewed_by',
      'review_status',
      'model_version',
      'route',
      'comment',
      'corrected_topic_id',
      'predicted_words',
      'predicted_topic_id',
      'input_context',
      'image_path',
      'source'
    ];
    for (const col of addedCols) {
      await removeColIfPresent(queryInterface, 'ai_feedback', cols, col);
    }
  }
};
