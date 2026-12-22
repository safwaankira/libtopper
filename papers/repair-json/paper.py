TITLE = "Parse broken JSON from an LLM"
ABOUT = "Model output that is almost JSON: fences, trailing commas, cut-off responses."
REQUIRE = ['json', 'fix|repair|broken|malformed|invalid|llm|model output|lenient|tolerant|trailing|truncat|almost']  # a request must match every one
NOT = ['schema', 'validate', 'yaml', 'generate', 'serialize', 'dump', 'pretty', 'diff', 'query', 'jsonl']  # other jobs that share these words
CONTRACT = "solve(text: str) -> the parsed Python value"
def eq(want):
    def check(got): return None if got == want and type(got) is type(want) else f"got {got!r}"[:200]
    return check
CASES = [
 dict(id="valid", why="Valid JSON comes back unchanged", input='{"a": [1, 2.5, null, true], "b": "x"}', check=eq({"a": [1, 2.5, None, True], "b": "x"})),
 dict(id="big-int", why="A 19-digit ID keeps every digit", input='{"id": 1234567890123456789}', check=eq({"id": 1234567890123456789})),
 dict(id="unicode", why="Hindi, emoji and \\u escapes survive", input='{"n": "\\u0928मस्ते 🙏"}', check=eq({"n": "नमस्ते 🙏"})),
 dict(id="trailing-comma", why="Trailing commas in objects and lists", input='{"a": [1, 2,], "b": 3,}', check=eq({"a": [1, 2], "b": 3})),
 dict(id="single-quotes", why="Single-quoted keys and strings", input="{'a': 'b', 'c': 1}", check=eq({"a": "b", "c": 1})),
 dict(id="fence", why="Wrapped in a ```json fence", input='```json\n{"a": 1}\n```', check=eq({"a": 1})),
 dict(id="prose", why="A chatty sentence before and after", input='Sure! Here is the JSON:\n{"a": 1, "b": [2]}\nLet me know if you need more.', check=eq({"a": 1, "b": [2]})),
 dict(id="truncated", why="Cut off mid-list: keeps what arrived", input='{"a": 1, "items": [10, 20', check=eq({"a": 1, "items": [10, 20]})),
 dict(id="python-literals", why="Python's True, False and None", input='{"a": True, "b": None, "c": False}', check=eq({"a": True, "b": None, "c": False})),
 dict(id="comments", why="// and /* */ comments; a URL in a string is not one", input='{\n "u": "https://x.dev/a", // link\n /* n */ "b": 2\n}', check=eq({"u": "https://x.dev/a", "b": 2})),
 dict(id="raw-newline", why="A real line break inside a string", input='{"a": "line one\nline two"}', check=eq({"a": "line one\nline two"})),
 dict(id="missing-comma", why="A missing comma between fields", input='{"a": 1\n "b": 2}', check=eq({"a": 1, "b": 2})),
 dict(id="inner-quotes", why="Unescaped quotes inside a string", input='{"a": "she said "hi" to me", "b": 1}', check=eq({"a": 'she said "hi" to me', "b": 1})),
]
