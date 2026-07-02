import asyncio
import logging
from datetime import datetime, timezone
import pymongo
from app.config import settings
from app.database import db
from app.auth.security import get_password_hash
from app.utils.generator import SyntheticDataGenerator
from app.ml.train import train_models
from app.ml.engine import fraud_engine
from app.rules.engine import RulesEngine

# Configure Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("finguard.seed")

async def seed_data():
    # 1. Initialize MongoDB and Redis
    await db.connect_to_db()
    
    # 2. Clear existing collections
    logger.info("Dropping existing collections...")
    await db.db.users.drop()
    await db.db.transactions.drop()
    await db.db.alerts.drop()
    
    # Setup indexes again
    await db.setup_indexes()

    # 3. Create compliance portals portal logins
    logger.info("Creating portal compliance roles...")
    portal_users = [
        {
            "name": "Admin Director",
            "account_number": "ACC_ADM01",
            "country": "US",
            "risk_score": 0.0,
            "username": "admin",
            "hashed_password": get_password_hash("admin123"),
            "role": "Admin"
        },
        {
            "name": "Compliance Officer Jane",
            "account_number": "ACC_OFF01",
            "country": "US",
            "risk_score": 0.0,
            "username": "officer",
            "hashed_password": get_password_hash("officer123"),
            "role": "Compliance Officer"
        },
        {
            "name": "External Auditor Bob",
            "account_number": "ACC_AUD01",
            "country": "GB",
            "risk_score": 0.0,
            "username": "auditor",
            "hashed_password": get_password_hash("auditor123"),
            "role": "Auditor"
        }
    ]
    await db.users_collection.insert_many(portal_users)
    logger.info("Compliance portal roles created successfully.")

    # 4. Generate Synthetic Datasets
    logger.info("Generating 10,000 synthetic transaction records...")
    generator = SyntheticDataGenerator()
    users, transactions = generator.generate_dataset(num_accounts=150, num_transactions=10000)
    
    # Insert users (bank accounts)
    logger.info(f"Inserting {len(users)} banking accounts into MongoDB...")
    await db.users_collection.insert_many(users)
    
    # Insert transactions
    logger.info(f"Inserting {len(transactions)} transaction ledgers into MongoDB...")
    # MongoDB insert_many requires timezone-aware datetime or standard datetimes
    await db.transactions_collection.insert_many(transactions)
    logger.info("Basic dataset seeding complete.")

    # 5. Run Machine Learning Training
    logger.info("Retraining ML models on seeded dataset...")
    # This writes scaler.pkl, isolation_forest.pkl, and autoencoder.pth
    train_success = await train_models()
    if not train_success:
        logger.error("ML model training failed. Seeder aborted.")
        await db.close_db_connection()
        return

    # 6. Initialize Fraud Engine (Loads the newly trained models)
    fraud_engine.load_models()

    # 7. Post-Processing: Run Rules Engine & ML Inference to flag transactions
    # To speed this up for 10,000 records, we will run the evaluation on a subset of transactions,
    # or loop through all in batches to update risk scores and create initial alerts.
    # Let's update the last 1,000 transactions with full scoring & rule evaluation to populate the dashboard alerts.
    logger.info("Evaluating recent transactions to generate live alerts and update risk scores...")
    
    # Cache account details locally to avoid DB query overhead in this loop
    cursor_accounts = db.users_collection.find({})
    accounts_list = await cursor_accounts.to_list(length=200)
    accounts_dict = {a["account_number"]: a for a in accounts_list}
    
    # We update the last 1500 transactions for a rich initial dashboard experience
    cursor_recent = db.transactions_collection.find({}, sort=[("timestamp", -1)]).limit(1500)
    recent_txs = await cursor_recent.to_list(length=1500)
    
    logger.info(f"Processing evaluation for {len(recent_txs)} recent transactions...")
    alerts_to_insert = []
    
    for tx in recent_txs:
        sender_num = tx["sender"]
        receiver_num = tx["receiver"]
        
        sender = accounts_dict.get(sender_num, {"country": "US", "risk_score": 0.0})
        receiver = accounts_dict.get(receiver_num, {"country": "US", "risk_score": 0.0})
        
        # 1. Run Rules Engine
        flagged_rules = await RulesEngine.evaluate_all(tx, sender, receiver)
        
        # 2. Run AI Inference
        risk_score, _, _ = await fraud_engine.calculate_anomaly_score(tx, sender, receiver)
        
        # If rules flagged, boost risk score
        if flagged_rules:
            risk_score = max(risk_score, 45.0 + 10.0 * len(flagged_rules))
            risk_score = min(risk_score, 99.0)
            
        status = "suspicious" if (risk_score >= 70.0 or len(flagged_rules) > 1) else "safe"
        
        # Update transaction
        await db.transactions_collection.update_one(
            {"_id": tx["_id"]},
            {"$set": {
                "risk_score": risk_score,
                "status": status,
                "flagged_rules": flagged_rules
            }}
        )
        
        # Update sender risk score if current is higher
        if risk_score > sender.get("risk_score", 0.0):
            sender["risk_score"] = risk_score
            await db.users_collection.update_one(
                {"account_number": sender_num},
                {"$set": {"risk_score": risk_score}}
            )
            
        # Create Alert if suspicious
        if status == "suspicious":
            alert_type = flagged_rules[0] if flagged_rules else "AI Anomaly Trigger"
            severity = "medium"
            if risk_score >= 85.0:
                severity = "high"
            if risk_score >= 95.0:
                severity = "critical"
                
            alerts_to_insert.append({
                "account": sender_num,
                "alert_type": alert_type,
                "severity": severity,
                "transaction_id": str(tx["_id"]),
                "risk_score": risk_score,
                "created_at": tx["timestamp"],
                "resolved": False
            })
            
    if alerts_to_insert:
        logger.info(f"Inserting {len(alerts_to_insert)} generated compliance alerts...")
        await db.alerts_collection.insert_many(alerts_to_insert)
        
    logger.info("Database seeding and initial ML training process successfully completed.")
    await db.close_db_connection()

if __name__ == "__main__":
    asyncio.run(seed_data())
