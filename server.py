import os
import json
import subprocess
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from openai import OpenAI
from dotenv import load_dotenv

# Загружаем переменные из файла .env (нужно только для локального запуска)
load_dotenv()

# ==========================================
# НАСТРОЙКИ
# ==========================================
# Берем ключ из переменной окружения ROUTER_API_KEY
API_KEY = os.getenv("ROUTER_API_KEY")
if not API_KEY:
    print("ВНИМАНИЕ: Переменная ROUTER_API_KEY не задана!")

BASE_URL = "https://routerapi.ru/api/v1"
MODEL = "anthropic/claude-sonnet-5"
# ==========================================

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
app = FastAPI()

class ChatRequest(BaseModel):
    message: str

# ==========================================
# ИНСТРУМЕНТЫ АГЕНТА (Tools)
# ==========================================
tools = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Читает содержимое файла по указанному пути.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Создает или перезаписывает файл.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"}
                },
                "required": ["path", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Запускает команду в терминале (например, 'python script.py').",
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "string"}},
                "required": ["command"]
            }
        }
    }
]

def execute_tool(name, args):
    try:
        if name == "read_file":
            with open(args["path"], "r", encoding="utf-8") as f:
                return f.read()
        elif name == "write_file":
            os.makedirs(os.path.dirname(args["path"]) or ".", exist_ok=True)
            with open(args["path"], "w", encoding="utf-8") as f:
                f.write(args["content"])
            return f"Файл {args['path']} записан."
        elif name == "run_command":
            allowed = ["pytest", "python", "npm", "node", "ls", "dir", "echo"]
            cmd_first = args["command"].split()[0]
            if cmd_first not in allowed:
                return f"Ошибка: команда '{cmd_first}' запрещена."
            result = subprocess.run(args["command"], shell=True, capture_output=True, text=True, timeout=30)
            return f"Код выхода: {result.returncode}\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        return "Неизвестный инструмент"
    except Exception as e:
        return f"Ошибка: {str(e)}"

def run_agent(user_task):
    messages = [
        {"role": "system", "content": "Ты — TurboCode, опытный ИИ-агент для веб-кодинга. Ты умеешь читать, писать и запускать код."},
        {"role": "user", "content": user_task}
    ]

    for step in range(10):
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=tools,
            tool_choice="auto"
        )
        message = response.choices[0].message
        messages.append(message)

        if message.tool_calls:
            for tool_call in message.tool_calls:
                function_name = tool_call.function.name
                function_args = json.loads(tool_call.function.arguments)
                result = execute_tool(function_name, function_args)
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result
                })
        else:
            return message.content
    return "Агент остановлен: превышено количество шагов."

@app.post("/api/chat")
async def chat(request: ChatRequest):
    result = run_agent(request.message)
    return {"response": result}

# Отдаем HTML/CSS/JS
app.mount("/", StaticFiles(directory=".", html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)