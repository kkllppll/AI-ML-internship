DEFAULT_SYSTEM_PROMPT = "You are a personal tutor."
VALID_LOG_FORMATS = {"md", "json"}
DEFAULT_MODEL = "gpt-4o-mini"
EXIT_COMMANDS = {"quit", "exit"}

# maximum number of consecutive tool calling iterations
# to prevent infinite tool loops
MAX_TOOL_CALL_ITERATIONS = 5
