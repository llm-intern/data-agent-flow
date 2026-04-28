"""OpenAI node executors: 19 AI/ML operations as registered nodes.

All nodes call the OpenAI API. The API key is read from params or the
OPENAI_API_KEY environment variable.
"""

from __future__ import annotations

import json
import os
from typing import Any

from .schemas import PortSchema, ParamSchema, register_schema
from .node_executors import register_node, _first_input


def _get_client(params: dict):
    try:
        from openai import OpenAI
        api_key = params.get("apiKey", "") or os.environ.get("OPENAI_API_KEY", "")
        if not api_key:
            return None, "No API key provided (set apiKey param or OPENAI_API_KEY env var)"
        return OpenAI(api_key=api_key), None
    except ImportError:
        return None, "openai package not installed"


def _get_model(params: dict, default: str = "gpt-4o-mini") -> str:
    return params.get("model", default)


# ── Chat ───────────────────────────────────────────────────────────────

@register_node("openai-chat-completion",
    category="openai", sub_category="Chat",
    label="Chat Completion",
    inputs=[PortSchema(name="messages", data_type="any", description="Messages or prompt text")],
    outputs=[PortSchema(name="response", data_type="text", description="Completion response")],
    params=[
        ParamSchema(name="apiKey", type="text", description="OpenAI API key"),
        ParamSchema(name="model", type="text", default="gpt-4o-mini", description="Model name"),
        ParamSchema(name="systemPrompt", type="textarea", description="System prompt"),
        ParamSchema(name="userPrompt", type="textarea", description="User prompt"),
        ParamSchema(name="temperature", type="number", default=0.7, description="Temperature (0-2)"),
        ParamSchema(name="maxTokens", type="number", default=1024, description="Max tokens"),
    ],
)
def execute_openai_chat_completion(params: dict, inputs: list[dict]) -> dict:
    client, err = _get_client(params)
    if err:
        return {"output": "", "error": err}
    inp = _first_input(inputs)
    system_prompt = params.get("systemPrompt", "")
    user_prompt = params.get("userPrompt", "")
    if inp and not user_prompt:
        user_prompt = str(inp.get("output", inp))
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": user_prompt})
    try:
        resp = client.chat.completions.create(model=_get_model(params), messages=messages, temperature=float(params.get("temperature", 0.7)), max_tokens=int(params.get("maxTokens", 1024)))
        content = resp.choices[0].message.content
        return {"output": content, "usage": {"prompt_tokens": resp.usage.prompt_tokens, "completion_tokens": resp.usage.completion_tokens}}
    except Exception as e:
        return {"output": "", "error": str(e)}


@register_node("openai-responses-create",
    category="openai", sub_category="Chat",
    label="Responses Create",
    inputs=[PortSchema(name="input", data_type="text", description="Input text")],
    outputs=[PortSchema(name="response", data_type="text", description="Response")],
    params=[
        ParamSchema(name="apiKey", type="text", description="OpenAI API key"),
        ParamSchema(name="model", type="text", default="gpt-4o-mini", description="Model name"),
        ParamSchema(name="instructions", type="textarea", description="Instructions"),
        ParamSchema(name="input", type="textarea", description="Input text"),
    ],
)
def execute_openai_responses_create(params: dict, inputs: list[dict]) -> dict:
    client, err = _get_client(params)
    if err:
        return {"output": "", "error": err}
    inp = _first_input(inputs)
    input_text = params.get("input", "") or (str(inp.get("output", "")) if inp else "")
    try:
        resp = client.responses.create(model=_get_model(params), input=input_text, instructions=params.get("instructions", ""))
        return {"output": resp.output_text if hasattr(resp, "output_text") else str(resp)}
    except Exception as e:
        return {"output": "", "error": str(e)}


@register_node("openai-text-generation",
    category="openai", sub_category="Chat",
    label="Text Generation",
    inputs=[PortSchema(name="prompt", data_type="text", description="Prompt text")],
    outputs=[PortSchema(name="response", data_type="text", description="Generated text")],
    params=[
        ParamSchema(name="apiKey", type="text", description="OpenAI API key"),
        ParamSchema(name="model", type="text", default="gpt-4o-mini", description="Model name"),
        ParamSchema(name="prompt", type="textarea", description="Prompt text"),
        ParamSchema(name="temperature", type="number", default=0.7, description="Temperature"),
        ParamSchema(name="maxTokens", type="number", default=1024, description="Max tokens"),
    ],
)
def execute_openai_text_generation(params: dict, inputs: list[dict]) -> dict:
    client, err = _get_client(params)
    if err:
        return {"output": "", "error": err}
    inp = _first_input(inputs)
    prompt = params.get("prompt", "") or (str(inp.get("output", "")) if inp else "")
    try:
        resp = client.chat.completions.create(model=_get_model(params), messages=[{"role": "user", "content": prompt}], temperature=float(params.get("temperature", 0.7)), max_tokens=int(params.get("maxTokens", 1024)))
        return {"output": resp.choices[0].message.content}
    except Exception as e:
        return {"output": "", "error": str(e)}


# ── Embedding ──────────────────────────────────────────────────────────

@register_node("openai-embedding",
    category="openai", sub_category="Embedding",
    label="Embedding",
    inputs=[PortSchema(name="text", data_type="text", description="Text to embed")],
    outputs=[PortSchema(name="embedding", data_type="embedding", description="Embedding vector")],
    params=[
        ParamSchema(name="apiKey", type="text", description="OpenAI API key"),
        ParamSchema(name="model", type="text", default="text-embedding-3-small", description="Embedding model"),
        ParamSchema(name="text", type="textarea", description="Text to embed"),
    ],
)
def execute_openai_embedding(params: dict, inputs: list[dict]) -> dict:
    client, err = _get_client(params)
    if err:
        return {"output": [], "error": err}
    inp = _first_input(inputs)
    text = params.get("text", "") or (str(inp.get("output", "")) if inp else "")
    try:
        resp = client.embeddings.create(model=_get_model(params, "text-embedding-3-small"), input=text)
        return {"output": resp.data[0].embedding, "dimensions": len(resp.data[0].embedding)}
    except Exception as e:
        return {"output": [], "error": str(e)}


@register_node("openai-batch-embedding",
    category="openai", sub_category="Embedding",
    label="Batch Embedding",
    inputs=[PortSchema(name="texts", data_type="any", description="List of texts to embed")],
    outputs=[PortSchema(name="embeddings", data_type="embedding", description="Embedding vectors")],
    params=[
        ParamSchema(name="apiKey", type="text", description="OpenAI API key"),
        ParamSchema(name="model", type="text", default="text-embedding-3-small", description="Embedding model"),
        ParamSchema(name="texts", type="textarea", description="Texts to embed (one per line)"),
    ],
)
def execute_openai_batch_embedding(params: dict, inputs: list[dict]) -> dict:
    client, err = _get_client(params)
    if err:
        return {"output": [], "error": err}
    texts_str = params.get("texts", "")
    texts = [t.strip() for t in texts_str.split("\n") if t.strip()]
    if not texts:
        inp = _first_input(inputs)
        if inp:
            data = inp.get("output", inp)
            if isinstance(data, list):
                texts = [str(d) for d in data]
    if not texts:
        return {"output": [], "error": "No texts provided"}
    try:
        resp = client.embeddings.create(model=_get_model(params, "text-embedding-3-small"), input=texts)
        embeddings = [d.embedding for d in resp.data]
        return {"output": embeddings, "count": len(embeddings)}
    except Exception as e:
        return {"output": [], "error": str(e)}


# ── Image ──────────────────────────────────────────────────────────────

@register_node("openai-image-generation",
    category="openai", sub_category="Image",
    label="Image Generation",
    inputs=[],
    outputs=[PortSchema(name="image", data_type="image", description="Generated image URL")],
    params=[
        ParamSchema(name="apiKey", type="text", description="OpenAI API key"),
        ParamSchema(name="model", type="text", default="dall-e-3", description="Image model"),
        ParamSchema(name="prompt", type="textarea", description="Image description"),
        ParamSchema(name="size", type="select", options=["1024x1024", "1792x1024", "1024x1792"], default="1024x1024", description="Image size"),
        ParamSchema(name="quality", type="select", options=["standard", "hd"], default="standard", description="Image quality"),
    ],
)
def execute_openai_image_generation(params: dict, inputs: list[dict]) -> dict:
    client, err = _get_client(params)
    if err:
        return {"output": "", "error": err}
    prompt = params.get("prompt", "")
    if not prompt:
        return {"output": "", "error": "No prompt provided"}
    try:
        resp = client.images.generate(model=_get_model(params, "dall-e-3"), prompt=prompt, size=params.get("size", "1024x1024"), quality=params.get("quality", "standard"), n=1)
        return {"output": resp.data[0].url, "image_url": resp.data[0].url}
    except Exception as e:
        return {"output": "", "error": str(e)}


@register_node("openai-image-edit",
    category="openai", sub_category="Image",
    label="Image Edit",
    inputs=[PortSchema(name="image", data_type="image", description="Source image")],
    outputs=[PortSchema(name="image", data_type="image", description="Edited image URL")],
    params=[
        ParamSchema(name="apiKey", type="text", description="OpenAI API key"),
        ParamSchema(name="prompt", type="textarea", description="Edit description"),
        ParamSchema(name="image", type="text", description="Source image path or URL"),
    ],
)
def execute_openai_image_edit(params: dict, inputs: list[dict]) -> dict:
    client, err = _get_client(params)
    if err:
        return {"output": "", "error": err}
    prompt = params.get("prompt", "")
    image_path = params.get("image", "")
    if not prompt or not image_path:
        return {"output": "", "error": "Need both prompt and image path"}
    try:
        with open(image_path, "rb") as f:
            resp = client.images.edit(model="dall-e-2", image=f, prompt=prompt, n=1)
        return {"output": resp.data[0].url, "image_url": resp.data[0].url}
    except Exception as e:
        return {"output": "", "error": str(e)}


# ── Audio ──────────────────────────────────────────────────────────────

@register_node("openai-audio-transcription",
    category="openai", sub_category="Audio",
    label="Audio Transcription",
    inputs=[PortSchema(name="audio", data_type="audio", description="Audio file")],
    outputs=[PortSchema(name="text", data_type="text", description="Transcribed text")],
    params=[
        ParamSchema(name="apiKey", type="text", description="OpenAI API key"),
        ParamSchema(name="model", type="text", default="whisper-1", description="Transcription model"),
        ParamSchema(name="filePath", type="text", description="Audio file path"),
        ParamSchema(name="language", type="text", description="Language hint (e.g. en, zh)"),
    ],
)
def execute_openai_audio_transcription(params: dict, inputs: list[dict]) -> dict:
    client, err = _get_client(params)
    if err:
        return {"output": "", "error": err}
    file_path = params.get("filePath", "")
    if not file_path:
        return {"output": "", "error": "No audio file path provided"}
    try:
        with open(file_path, "rb") as f:
            kwargs: dict[str, Any] = {"model": _get_model(params, "whisper-1"), "file": f}
            lang = params.get("language", "")
            if lang:
                kwargs["language"] = lang
            resp = client.audio.transcriptions.create(**kwargs)
        return {"output": resp.text}
    except Exception as e:
        return {"output": "", "error": str(e)}


@register_node("openai-audio-translation",
    category="openai", sub_category="Audio",
    label="Audio Translation",
    inputs=[PortSchema(name="audio", data_type="audio", description="Audio file")],
    outputs=[PortSchema(name="text", data_type="text", description="Translated text (English)")],
    params=[
        ParamSchema(name="apiKey", type="text", description="OpenAI API key"),
        ParamSchema(name="model", type="text", default="whisper-1", description="Translation model"),
        ParamSchema(name="filePath", type="text", description="Audio file path"),
    ],
)
def execute_openai_audio_translation(params: dict, inputs: list[dict]) -> dict:
    client, err = _get_client(params)
    if err:
        return {"output": "", "error": err}
    file_path = params.get("filePath", "")
    if not file_path:
        return {"output": "", "error": "No audio file path provided"}
    try:
        with open(file_path, "rb") as f:
            resp = client.audio.translations.create(model=_get_model(params, "whisper-1"), file=f)
        return {"output": resp.text}
    except Exception as e:
        return {"output": "", "error": str(e)}


@register_node("openai-text-to-speech",
    category="openai", sub_category="Audio",
    label="Text to Speech",
    inputs=[PortSchema(name="text", data_type="text", description="Text to speak")],
    outputs=[PortSchema(name="audio", data_type="audio", description="Generated audio")],
    params=[
        ParamSchema(name="apiKey", type="text", description="OpenAI API key"),
        ParamSchema(name="model", type="text", default="tts-1", description="TTS model"),
        ParamSchema(name="text", type="textarea", description="Text to speak"),
        ParamSchema(name="voice", type="select", options=["alloy", "echo", "fable", "onyx", "nova", "shimmer"], default="alloy", description="Voice"),
        ParamSchema(name="outputPath", type="text", description="Output file path"),
    ],
)
def execute_openai_text_to_speech(params: dict, inputs: list[dict]) -> dict:
    client, err = _get_client(params)
    if err:
        return {"output": "", "error": err}
    inp = _first_input(inputs)
    text = params.get("text", "") or (str(inp.get("output", "")) if inp else "")
    if not text:
        return {"output": "", "error": "No text provided"}
    output_path = params.get("outputPath", "")
    try:
        resp = client.audio.speech.create(model=_get_model(params, "tts-1"), voice=params.get("voice", "alloy"), input=text)
        if output_path:
            with open(output_path, "wb") as f:
                f.write(resp.content)
            return {"output": f"Saved to {output_path}"}
        return {"output": f"Audio generated ({len(resp.content)} bytes)"}
    except Exception as e:
        return {"output": "", "error": str(e)}


# ── Structured ─────────────────────────────────────────────────────────

@register_node("openai-structured-output",
    category="openai", sub_category="Structured",
    label="Structured Output",
    inputs=[PortSchema(name="prompt", data_type="text", description="Prompt text")],
    outputs=[PortSchema(name="data", data_type="dict", description="Structured data")],
    params=[
        ParamSchema(name="apiKey", type="text", description="OpenAI API key"),
        ParamSchema(name="model", type="text", default="gpt-4o-mini", description="Model name"),
        ParamSchema(name="prompt", type="textarea", description="Prompt text"),
        ParamSchema(name="schema", type="textarea", description="JSON Schema for output"),
    ],
)
def execute_openai_structured_output(params: dict, inputs: list[dict]) -> dict:
    client, err = _get_client(params)
    if err:
        return {"output": {}, "error": err}
    inp = _first_input(inputs)
    prompt = params.get("prompt", "") or (str(inp.get("output", "")) if inp else "")
    schema_str = params.get("schema", "")
    if not schema_str:
        return {"output": {}, "error": "No JSON schema provided"}
    try:
        json_schema = json.loads(schema_str)
        resp = client.chat.completions.create(
            model=_get_model(params),
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_schema", "json_schema": {"name": "output", "schema": json_schema}},
        )
        data = json.loads(resp.choices[0].message.content)
        return {"output": data}
    except Exception as e:
        return {"output": {}, "error": str(e)}


@register_node("openai-json-schema-parse",
    category="openai", sub_category="Structured",
    label="JSON Schema Parse",
    inputs=[PortSchema(name="text", data_type="text", description="Text to parse")],
    outputs=[PortSchema(name="data", data_type="dict", description="Parsed JSON data")],
    params=[
        ParamSchema(name="apiKey", type="text", description="OpenAI API key"),
        ParamSchema(name="model", type="text", default="gpt-4o-mini", description="Model name"),
        ParamSchema(name="text", type="textarea", description="Text to parse into JSON"),
        ParamSchema(name="schema", type="textarea", description="Target JSON Schema"),
    ],
)
def execute_openai_json_schema_parse(params: dict, inputs: list[dict]) -> dict:
    client, err = _get_client(params)
    if err:
        return {"output": {}, "error": err}
    inp = _first_input(inputs)
    text = params.get("text", "") or (str(inp.get("output", "")) if inp else "")
    schema_str = params.get("schema", "")
    if not schema_str:
        return {"output": {}, "error": "No JSON schema provided"}
    try:
        json_schema = json.loads(schema_str)
        prompt = f"Parse the following text into the specified JSON schema:\n\nText: {text}"
        resp = client.chat.completions.create(
            model=_get_model(params),
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_schema", "json_schema": {"name": "parsed", "schema": json_schema}},
        )
        data = json.loads(resp.choices[0].message.content)
        return {"output": data}
    except Exception as e:
        return {"output": {}, "error": str(e)}


# ── NLP ────────────────────────────────────────────────────────────────

def _simple_nlp_call(params: dict, inputs: list[dict], task: str, extra: str = "") -> dict:
    client, err = _get_client(params)
    if err:
        return {"output": "", "error": err}
    inp = _first_input(inputs)
    text = params.get("text", "") or (str(inp.get("output", "")) if inp else "")
    if not text:
        return {"output": "", "error": "No text provided"}
    prompt = f"{task} the following text{extra}:\n\n{text}"
    try:
        resp = client.chat.completions.create(model=_get_model(params), messages=[{"role": "user", "content": prompt}], temperature=0.3, max_tokens=1024)
        return {"output": resp.choices[0].message.content}
    except Exception as e:
        return {"output": "", "error": str(e)}


@register_node("openai-classify-text",
    category="openai", sub_category="NLP",
    label="Classify Text",
    inputs=[PortSchema(name="text", data_type="text", description="Text to classify")],
    outputs=[PortSchema(name="label", data_type="text", description="Classification label")],
    params=[
        ParamSchema(name="apiKey", type="text", description="OpenAI API key"),
        ParamSchema(name="model", type="text", default="gpt-4o-mini", description="Model name"),
        ParamSchema(name="text", type="textarea", description="Text to classify"),
        ParamSchema(name="categories", type="text", description="Categories (comma-separated)"),
    ],
)
def execute_openai_classify_text(params: dict, inputs: list[dict]) -> dict:
    categories = params.get("categories", "")
    extra = f" into one of: [{categories}]" if categories else ""
    return _simple_nlp_call(params, inputs, "Classify", extra)


@register_node("openai-extract-fields",
    category="openai", sub_category="NLP",
    label="Extract Fields",
    inputs=[PortSchema(name="text", data_type="text", description="Text to extract from")],
    outputs=[PortSchema(name="data", data_type="dict", description="Extracted fields")],
    params=[
        ParamSchema(name="apiKey", type="text", description="OpenAI API key"),
        ParamSchema(name="model", type="text", default="gpt-4o-mini", description="Model name"),
        ParamSchema(name="text", type="textarea", description="Text to extract from"),
        ParamSchema(name="fields", type="text", description="Fields to extract (comma-separated)"),
    ],
)
def execute_openai_extract_fields(params: dict, inputs: list[dict]) -> dict:
    client, err = _get_client(params)
    if err:
        return {"output": {}, "error": err}
    inp = _first_input(inputs)
    text = params.get("text", "") or (str(inp.get("output", "")) if inp else "")
    fields = params.get("fields", "")
    if not text:
        return {"output": {}, "error": "No text provided"}
    prompt = f"Extract the following fields [{fields}] from the text as JSON:\n\n{text}"
    try:
        resp = client.chat.completions.create(model=_get_model(params), messages=[{"role": "user", "content": prompt}], response_format={"type": "json_object"}, temperature=0.1)
        data = json.loads(resp.choices[0].message.content)
        return {"output": data}
    except Exception as e:
        return {"output": {}, "error": str(e)}


@register_node("openai-summarize-text",
    category="openai", sub_category="NLP",
    label="Summarize Text",
    inputs=[PortSchema(name="text", data_type="text", description="Text to summarize")],
    outputs=[PortSchema(name="summary", data_type="text", description="Summary")],
    params=[
        ParamSchema(name="apiKey", type="text", description="OpenAI API key"),
        ParamSchema(name="model", type="text", default="gpt-4o-mini", description="Model name"),
        ParamSchema(name="text", type="textarea", description="Text to summarize"),
        ParamSchema(name="maxWords", type="number", default=100, description="Max words in summary"),
    ],
)
def execute_openai_summarize_text(params: dict, inputs: list[dict]) -> dict:
    max_words = params.get("maxWords", 100)
    return _simple_nlp_call(params, inputs, f"Summarize in at most {max_words} words")


@register_node("openai-rewrite-text",
    category="openai", sub_category="NLP",
    label="Rewrite Text",
    inputs=[PortSchema(name="text", data_type="text", description="Text to rewrite")],
    outputs=[PortSchema(name="rewritten", data_type="text", description="Rewritten text")],
    params=[
        ParamSchema(name="apiKey", type="text", description="OpenAI API key"),
        ParamSchema(name="model", type="text", default="gpt-4o-mini", description="Model name"),
        ParamSchema(name="text", type="textarea", description="Text to rewrite"),
        ParamSchema(name="style", type="select", options=["formal", "casual", "concise", "detailed", "academic"], default="formal", description="Rewrite style"),
    ],
)
def execute_openai_rewrite_text(params: dict, inputs: list[dict]) -> dict:
    style = params.get("style", "formal")
    return _simple_nlp_call(params, inputs, f"Rewrite in a {style} style")


@register_node("openai-translate-text",
    category="openai", sub_category="NLP",
    label="Translate Text",
    inputs=[PortSchema(name="text", data_type="text", description="Text to translate")],
    outputs=[PortSchema(name="translation", data_type="text", description="Translated text")],
    params=[
        ParamSchema(name="apiKey", type="text", description="OpenAI API key"),
        ParamSchema(name="model", type="text", default="gpt-4o-mini", description="Model name"),
        ParamSchema(name="text", type="textarea", description="Text to translate"),
        ParamSchema(name="targetLanguage", type="text", default="English", description="Target language"),
    ],
)
def execute_openai_translate_text(params: dict, inputs: list[dict]) -> dict:
    lang = params.get("targetLanguage", "English")
    return _simple_nlp_call(params, inputs, f"Translate to {lang}")


# ── Utility ────────────────────────────────────────────────────────────

@register_node("openai-rerank-like-score",
    category="openai", sub_category="Utility",
    label="Rerank / Score",
    inputs=[PortSchema(name="query", data_type="text", description="Query text")],
    outputs=[PortSchema(name="scores", data_type="dict", description="Relevance scores")],
    params=[
        ParamSchema(name="apiKey", type="text", description="OpenAI API key"),
        ParamSchema(name="model", type="text", default="gpt-4o-mini", description="Model name"),
        ParamSchema(name="query", type="text", description="Query text"),
        ParamSchema(name="documents", type="textarea", description="Documents to score (one per line)"),
    ],
)
def execute_openai_rerank_like_score(params: dict, inputs: list[dict]) -> dict:
    client, err = _get_client(params)
    if err:
        return {"output": {}, "error": err}
    query = params.get("query", "")
    docs = [d.strip() for d in params.get("documents", "").split("\n") if d.strip()]
    if not query or not docs:
        return {"output": {}, "error": "Need query and documents"}
    prompt = f"Rate the relevance of each document to the query on a scale of 0-10. Return as JSON: {{\"scores\": [{{\"doc_index\": 0, \"score\": 8.5}}, ...]}}\n\nQuery: {query}\n\nDocuments:\n" + "\n".join(f"[{i}] {d}" for i, d in enumerate(docs))
    try:
        resp = client.chat.completions.create(model=_get_model(params), messages=[{"role": "user", "content": prompt}], response_format={"type": "json_object"}, temperature=0.1)
        data = json.loads(resp.choices[0].message.content)
        return {"output": data}
    except Exception as e:
        return {"output": {}, "error": str(e)}


@register_node("openai-prompt-template",
    category="openai", sub_category="Utility",
    label="Prompt Template",
    inputs=[PortSchema(name="variables", data_type="any", description="Template variables")],
    outputs=[PortSchema(name="prompt", data_type="text", description="Rendered prompt")],
    params=[
        ParamSchema(name="template", type="textarea", description="Prompt template (use {variable} syntax)"),
        ParamSchema(name="variables", type="textarea", description="Variables as key:value per line"),
    ],
)
def execute_openai_prompt_template(params: dict, inputs: list[dict]) -> dict:
    template = params.get("template", "")
    variables_str = params.get("variables", "")
    variables: dict[str, str] = {}
    if variables_str:
        for line in variables_str.strip().split("\n"):
            if ":" in line:
                k, v = line.split(":", 1)
                variables[k.strip()] = v.strip()
    inp = _first_input(inputs)
    if inp and not variables:
        data = inp.get("output", inp)
        if isinstance(data, dict):
            variables = {str(k): str(v) for k, v in data.items()}
        else:
            variables = {"data": str(data)}
    try:
        class SafeVariables(dict):
            def __missing__(self, key):
                return ""

        rendered = template.format_map(SafeVariables(variables))
        return {"output": rendered}
    except Exception as e:
        return {"output": template, "error": str(e)}
