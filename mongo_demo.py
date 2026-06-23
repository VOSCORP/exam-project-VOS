# mongo_demo.py — демонстрация MongoDB audit_payloads
# Запуск: python mongo_demo.py

# pip install pymongo
from pymongo import MongoClient, ASCENDING

# Подключение
client = MongoClient('mongodb://localhost:27017/')
db = client['mfo_platform']
collection = db['audit_payloads']

# Структура документа (2 уровня вложенности)
documents = [
    {
        "application_id": "app_9901",
        "scoring_results": {
            "bki_history": {
                "score_value": 720,
                "active_debts_count": 0
            },
            "antifraud_flags": {
                "device_match": True,
                "ip_risk_level": "low"
            }
        }
    },
    {
        "application_id": "app_9902",
        "scoring_results": {
            "bki_history": {
                "score_value": 480,
                "active_debts_count": 3
            },
            "antifraud_flags": {
                "device_match": False,
                "ip_risk_level": "high"
            }
        }
    },
    {
        "application_id": "app_9903",
        "scoring_results": {
            "bki_history": {
                "score_value": 810,
                "active_debts_count": 0
            },
            "antifraud_flags": {
                "device_match": True,
                "ip_risk_level": "low"
            }
        }
    },
]

# Вставка документов
collection.insert_many(documents)
print("Документы вставлены")

# Индекс на score_value (вложенное поле)
collection.create_index(
    [("scoring_results.bki_history.score_value", ASCENDING)],
    name="idx_score_value"
)
print("Индекс создан: scoring_results.bki_history.score_value")

# Поиск с хорошим скорингом
good_clients = collection.find({
    "scoring_results.bki_history.score_value": {"$gte": 700},
    "scoring_results.antifraud_flags.ip_risk_level": "low"
})

print("\nКлиенты с хорошим скорингом (score >= 700, ip_risk = low):")
for doc in good_clients:
    print(f"  {doc['application_id']} — score: {doc['scoring_results']['bki_history']['score_value']}")

client.close()