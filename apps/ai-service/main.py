import logging
from src.traveler_profiles import TRAVELER_PROFILES
from src.questionnaire import QUESTIONS
from dotenv import load_dotenv
from fastapi import FastAPI
from pydantic import BaseModel
from src.vectorizer import create_user_vector
from src.similarity import find_traveler_profile
from src.chat.router import router as chat_router

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(name)s - %(message)s")

app = FastAPI(title="VibnGo AI Service")
app.include_router(chat_router)


class ProfileRequest(BaseModel):
    responses: dict[int, str]


@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/profile/vector")
def create_profile_vector(request: ProfileRequest):
    vector = create_user_vector(request.responses)
    traveler_profile = find_traveler_profile(vector)

    return {
        "vector": vector,
        "traveler_profile": traveler_profile
    }

@app.get("/profiles")
def get_traveler_profiles():
    return [
        {
            "code": profile_code,
            "name": profile_data["name"],
            "description": profile_data["description"]
        }
        for profile_code, profile_data in TRAVELER_PROFILES.items()
    ]

@app.get("/profile/questions")
def get_profile_questions():
    return QUESTIONS