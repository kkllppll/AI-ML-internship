import ast
from typing import Union
import operator
import wikipediaapi
from openai import OpenAI
from config.constants import DEFAULT_MODEL

_ALLOWED_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
}


_wiki_client = wikipediaapi.Wikipedia(
    language="en",
    user_agent="StudyAssistantBot/1.0 (internship-task; contact: marshrutoschkanabrovary330@gmail.com)",
)


def _safe_eval(node: ast.AST) -> Union[int, float]:
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)):
            return node.value
        raise ValueError("Only numeric constants are allowed")

    if isinstance(node, ast.BinOp):
        op = _ALLOWED_OPS.get(type(node.op))
        if op is None:
            raise ValueError(f"Operator {type(node.op).__name__} not allowed")
        return op(_safe_eval(node.left), _safe_eval(node.right))

    if isinstance(node, ast.UnaryOp):
        op = _ALLOWED_OPS.get(type(node.op))
        if op is None:
            raise ValueError(f"Operator {type(node.op).__name__} not allowed")
        return op(_safe_eval(node.operand))
    raise ValueError(f"Unsupported expression element: {type(node).__name__}")


def calculate(expr: str) -> str:
    try:
        tree = ast.parse(expr, mode="eval").body
        return str(_safe_eval(tree))
    except ZeroDivisionError:
        return "Error: division by zero"
    except Exception as e:
        return f"Error evaluating expression: {e}"


def explain(topic: str, client: OpenAI) -> str:
    try:
        resp = client.chat.completions.create(
            model=DEFAULT_MODEL,
            messages=[
                {
                    "role": "user",
                    "content": f"Explain '{topic}' simply, in 2-3 sentences.",
                }
            ],
        )
        return resp.choices[0].message.content
    except Exception as e:
        return f"Error generating explanation: {e}"


def generate_quiz(theme: str, client: OpenAI, difficulty: str = "medium") -> str:
    try:
        prompt = (
            f"Create a 3-question quiz about '{theme}' at {difficulty} difficulty. "
            "Number the questions. Do not include answers."
        )
        resp = client.chat.completions.create(
            model=DEFAULT_MODEL,
            messages=[{"role": "user", "content": prompt}],
        )
        return resp.choices[0].message.content
    except Exception as e:
        return f"Error generating quiz: {e}"


def fake_lookup(query: str) -> str:
    return (
        f"[Simulated reference result for '{query}']: "
        "This is placeholder data standing in for a real encyclopedia/database lookup."
    )


def search_wikipedia(query: str) -> str:
    try:
        page = _wiki_client.page(query)
        if not page.exists():
            return f"No Wikipedia page found for '{query}'."

        summary = page.summary
        if not summary:
            return f"Wikipedia page for '{query}' exists but has no summary text."

        sentences = summary.split(". ")
        short_summary = ". ".join(sentences[:3])
        if not short_summary.endswith("."):
            short_summary += "."
        return short_summary
    except Exception as e:
        return f"Error searching Wikipedia: {e}"


TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "Solve a math expression, e.g. '5 * (2 + 3)'",
            "parameters": {
                "type": "object",
                "properties": {
                    "expr": {
                        "type": "string",
                        "description": "Math expression to evaluate",
                    }
                },
                "required": ["expr"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "explain",
            "description": "Explain a study topic in simple terms",
            "parameters": {
                "type": "object",
                "properties": {
                    "topic": {"type": "string", "description": "Topic to explain"}
                },
                "required": ["topic"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "generate_quiz",
            "description": "Create a 3-question quiz on a given topic and difficulty",
            "parameters": {
                "type": "object",
                "properties": {
                    "theme": {"type": "string", "description": "Quiz topic"},
                    "difficulty": {
                        "type": "string",
                        "enum": ["easy", "medium", "hard"],
                        "description": "Quiz difficulty level",
                    },
                },
                "required": ["theme"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "fake_lookup",
            "description": "Simulate access to an encyclopedia or reference database (placeholder data, not real)",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Term to look up"}
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_wikipedia",
            "description": "Search real Wikipedia for a short factual summary of a topic",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search term"}
                },
                "required": ["query"],
            },
        },
    },
]


AVAILABLE_FUNCTIONS = {
    "calculate": calculate,
    "explain": explain,
    "generate_quiz": generate_quiz,
    "fake_lookup": fake_lookup,
    "search_wikipedia": search_wikipedia,
}


_CLIENT_AWARE_FUNCTIONS = {"explain", "generate_quiz"}
