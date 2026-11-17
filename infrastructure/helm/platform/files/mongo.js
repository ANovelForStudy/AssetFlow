// Run only when the MongoDB volume is first initialized.
db = db.getSiblingDB('assetflow');
db.createUser({
    user: 'assetflow',
    pwd: process.env.MONGO_ASSET_PASSWORD,
    roles: [{ role: 'readWrite', db: 'assetflow' }],
});
