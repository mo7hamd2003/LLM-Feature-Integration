import openai 
from dotenv import load_dotenv
import os

load_dotenv()

client = openai.OpenAI(
    base_url= os.getenv("LLM_BASE_URL"),
    api_key= os.getenv("LLM_API_KEY"),
)

def result() -> str:
    res =   client.chat.completions.create(
        model=os.getenv("LLM_MODEL"),
        messages=[{ "role": "user", "content": "Reply with excatly the word: ready" }]
    )
    return res.choices[0].message.content

print(result())