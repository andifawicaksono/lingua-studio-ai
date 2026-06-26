from app.routers.ai import router as ai
from app.routers.videos import router as videos
from app.routers.subtitles import router as subtitles
from app.routers.vocabulary import router as vocabulary
from app.routers.flashcards import router as flashcards
from app.routers.quiz import router as quiz
from app.routers.progress import router as progress
from app.routers.settings import router as settings
from app.routers.search import router as search
from app.routers.export import router as export

# Phase 7+ placeholder routers
from fastapi import APIRouter
dictionary = APIRouter(prefix="/api/dictionary", tags=["dictionary"])
