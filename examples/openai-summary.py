"""使用OpenAI生成文本摘要"""
from openai import OpenAI
client = OpenAI()
response = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[{"role": "user", "content": "请用一句话总结：数据可视化是数据分析的重要环节"}]
)
print(response.choices[0].message.content)
