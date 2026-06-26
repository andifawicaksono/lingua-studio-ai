from app.schemas.video import VideoBase, VideoCreate, VideoUpdate, VideoResponse
from app.schemas.subtitle import (
    SubtitleBase,
    SubtitleCreate,
    SubtitleResponse,
    SubtitleSegmentBase,
    SubtitleSegmentCreate,
    SubtitleSegmentUpdate,
    SubtitleSegmentBulkCreate,
    SubtitleSegmentResponse,
)
from app.schemas.dictionary import (
    WordBase,
    WordCreate,
    WordUpdate,
    WordResponse,
    WordAnalysisRequest,
    WordSearchRequest,
)
from app.schemas.vocabulary import (
    UserVocabularyBase,
    UserVocabularyCreate,
    UserVocabularyUpdate,
    UserVocabularyResponse,
    VocabularySaveRequest,
)
from app.schemas.flashcard import (
    FlashcardDeckBase,
    FlashcardDeckCreate,
    FlashcardDeckUpdate,
    FlashcardDeckResponse,
    FlashcardBase,
    FlashcardCreate,
    FlashcardUpdate,
    FlashcardResponse,
)
from app.schemas.quiz import (
    QuizSessionBase,
    QuizSessionCreate,
    QuizSessionUpdate,
    QuizSessionResponse,
    QuizAnswerBase,
    QuizAnswerCreate,
    QuizAnswerResponse,
)
from app.schemas.settings import SettingsBase, SettingsUpdate, SettingsBulkUpdate, SettingsResponse
from app.schemas.progress import (
    LearningSessionBase,
    LearningSessionCreate,
    LearningSessionUpdate,
    LearningSessionResponse,
)

__all__ = [
    # Video
    "VideoBase", "VideoCreate", "VideoUpdate", "VideoResponse",
    # Subtitle
    "SubtitleBase", "SubtitleCreate", "SubtitleResponse",
    "SubtitleSegmentBase", "SubtitleSegmentCreate", "SubtitleSegmentUpdate",
    "SubtitleSegmentBulkCreate", "SubtitleSegmentResponse",
    # Dictionary
    "WordBase", "WordCreate", "WordUpdate", "WordResponse",
    "WordAnalysisRequest", "WordSearchRequest",
    # Vocabulary
    "UserVocabularyBase", "UserVocabularyCreate", "UserVocabularyUpdate",
    "UserVocabularyResponse", "VocabularySaveRequest",
    # Flashcard
    "FlashcardDeckBase", "FlashcardDeckCreate", "FlashcardDeckUpdate", "FlashcardDeckResponse",
    "FlashcardBase", "FlashcardCreate", "FlashcardUpdate", "FlashcardResponse",
    # Quiz
    "QuizSessionBase", "QuizSessionCreate", "QuizSessionUpdate", "QuizSessionResponse",
    "QuizAnswerBase", "QuizAnswerCreate", "QuizAnswerResponse",
    # Settings
    "SettingsBase", "SettingsUpdate", "SettingsBulkUpdate", "SettingsResponse",
    # Progress
    "LearningSessionBase", "LearningSessionCreate", "LearningSessionUpdate", "LearningSessionResponse",
]
