DEFAULT_SYSTEM_PROMPT = "You are a personal tutor."
VALID_LOG_FORMATS = {"md", "json"}
DEFAULT_MODEL = "gpt-4o-mini"
EXIT_COMMANDS = {"quit", "exit"}

# maximum number of consecutive tool calling iterations
# to prevent infinite tool loops
MAX_TOOL_CALL_ITERATIONS = 5

EMBEDDING_MODEL = "text-embedding-3-small"
TOP_N_MATCHES = 3
SUPPORTED_EXTENSIONS = {".md", ".txt"}
CORPUS_PATH = "data"

STORAGE_DIR = "storage"
FAISS_INDEX = f"{STORAGE_DIR}/index.faiss"
METADATA_FILE = f"{STORAGE_DIR}/metadata.json"
MANIFEST_FILE = f"{STORAGE_DIR}/manifest.json"

RAG_SYSTEM_PROMPT = (
    "You are a helpful study assistant. "
    "Answer ONLY using the provided context. "
    "If the answer cannot be found in the context, say so instead of making it up."
)


WHISPER_MODEL = "whisper-1"
SUPPORTED_AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a"}
MAX_AUDIO_FILE_SIZE_MB = 25

SUMMARY_MODES = {"summary", "extract_keywords", "generate_title", "qna"}
DEFAULT_SUMMARY_MODE = "summary"

SUMMARY_SYSTEM_PROMPT = (
    "You are a helpful assistant that summarizes spoken-word transcripts "
    "clearly and concisely, preserving the key ideas without adding "
    "information that wasn't in the transcript."
)
