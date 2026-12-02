const { DataTypes } = require('sequelize');
const { sequelize } = require('./models');

async function ensureGoogleIdColumn() {
  const db = sequelize.getQueryInterface();
  const columns = await db.describeTable('users');
  if (columns.google_id) return;

  try {
    await db.addColumn('users', 'google_id', {
      type: DataTypes.STRING(128),
      allowNull: true,
      unique: true
    });
  } catch (error) {
    // Another server may have added the column during startup.
    if (error.original?.code !== 'ER_DUP_FIELDNAME') throw error;
  }
}

async function bootstrap() {
  await sequelize.authenticate();
  await sequelize.sync();
  await ensureGoogleIdColumn();
  if (process.env.SEED_DEMO === 'true') {
    if (process.env.NODE_ENV === 'production') throw new Error('Demo seeding is disabled in production');
    await require('./seeders').seed();
  }
}
if (require.main === module) bootstrap().then(()=>sequelize.close()).catch(async err=>{
  console.error('Bootstrap failed:',err.message);await sequelize.close();process.exitCode=1;
});
module.exports=bootstrap;
