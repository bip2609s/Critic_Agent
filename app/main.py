from fastapi import FastAPI
from app.modules.critic.api.routes import router as critic_router
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Ассистент для анализа и верификации математических доказательств",
    description="Система с агентами Формулировщик и Критик для верификации доказательств",
    version="1.0.0"
)

# Подключение роутеров
app.include_router(critic_router)


@app.get("/")
async def root():
    """Корневой эндпоинт."""
    return {
        "message": "Система верификации доказательств",
        "status": "running",
        "modules": ["critic", "formulator"]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)