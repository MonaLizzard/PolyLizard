"""No-API-key video generation through a self-hosted ComfyUI instance.

ComfyUI must be run by the server owner. The workflow is exported in API format
from the ComfyUI web interface and configured using environment variables.
"""
import asyncio
import copy
import json
import logging
import os
from pathlib import Path
from urllib.parse import urlencode


log = logging.getLogger("polylizard.video")

COMFYUI_URL = os.getenv("COMFYUI_URL", "").strip().rstrip("/")
VIDEO_WORKFLOW_FILE = Path(
    os.getenv("VIDEO_WORKFLOW_FILE", "/app/data/video_workflow_api.json")
)
VIDEO_PROMPT_NODE_ID = os.getenv("VIDEO_PROMPT_NODE_ID", "").strip()
VIDEO_PROMPT_INPUT = os.getenv("VIDEO_PROMPT_INPUT", "text").strip() or "text"
VIDEO_TIMEOUT_SECONDS = max(60, int(os.getenv("VIDEO_TIMEOUT_SECONDS", "900")))
VIDEO_MAX_BYTES = max(1_000_000, int(os.getenv("VIDEO_MAX_BYTES", str(24 * 1024 * 1024))))
VIDEO_POLL_SECONDS = max(1, float(os.getenv("VIDEO_POLL_SECONDS", "3")))

_generation_lock = asyncio.Lock()


class VideoGenerationError(RuntimeError):
    """Raised when ComfyUI cannot produce a downloadable video."""


def is_video_generation_configured():
    return bool(
        COMFYUI_URL
        and VIDEO_WORKFLOW_FILE.is_file()
        and VIDEO_PROMPT_NODE_ID
    )


def _load_workflow(prompt):
    try:
        data = json.loads(VIDEO_WORKFLOW_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise VideoGenerationError(
            "Не удалось прочитать workflow ComfyUI. Проверь VIDEO_WORKFLOW_FILE."
        ) from exc

    graph = data.get("prompt", data) if isinstance(data, dict) else None
    if not isinstance(graph, dict):
        raise VideoGenerationError("Workflow должен быть JSON в API-формате ComfyUI.")

    workflow = copy.deepcopy(graph)
    node = workflow.get(VIDEO_PROMPT_NODE_ID)
    if not isinstance(node, dict):
        raise VideoGenerationError(
            f"В workflow не найден узел {VIDEO_PROMPT_NODE_ID}."
        )
    inputs = node.get("inputs")
    if not isinstance(inputs, dict) or VIDEO_PROMPT_INPUT not in inputs:
        raise VideoGenerationError(
            "В указанном узле workflow не найдено поле "
            f"{VIDEO_PROMPT_INPUT!r}. Проверь VIDEO_PROMPT_INPUT."
        )
    inputs[VIDEO_PROMPT_INPUT] = prompt
    return workflow


def _find_video_file(history_item):
    outputs = history_item.get("outputs", {})
    if not isinstance(outputs, dict):
        return None
    for node_output in outputs.values():
        if not isinstance(node_output, dict):
            continue
        for key in ("videos", "gifs"):
            files = node_output.get(key, [])
            if not isinstance(files, list):
                continue
            for item in files:
                if isinstance(item, dict):
                    filename = item.get("filename")
                    if isinstance(filename, str) and filename.lower().endswith(
                        (".mp4", ".webm", ".mov", ".mkv")
                    ):
                        return item
    return None


async def generate_video(session, prompt):
    """Submit one configured ComfyUI workflow and return (bytes, filename)."""
    import aiohttp
    prompt = (prompt or "").strip()
    if not prompt:
        raise VideoGenerationError("Добавь описание видео.")
    if len(prompt) > 1000:
        raise VideoGenerationError("Описание видео должно быть не длиннее 1000 символов.")
    if not is_video_generation_configured():
        raise VideoGenerationError(
            "Видеогенератор пока не настроен. Администратору нужно подключить "
            "собственный ComfyUI и экспортировать workflow в API-формате."
        )

    workflow = _load_workflow(prompt)
    base = COMFYUI_URL
    timeout = aiohttp.ClientTimeout(total=30)

    async with _generation_lock:
        try:
            async with session.post(
                f"{base}/prompt",
                json={"prompt": workflow},
                timeout=timeout,
            ) as response:
                if response.status >= 400:
                    detail = (await response.text())[:300]
                    raise VideoGenerationError(
                        f"ComfyUI отклонил задачу (HTTP {response.status}): {detail}"
                    )
                queued = await response.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
            raise VideoGenerationError("Не удалось связаться с ComfyUI.") from exc

        prompt_id = queued.get("prompt_id") if isinstance(queued, dict) else None
        if not isinstance(prompt_id, str) or not prompt_id:
            raise VideoGenerationError("ComfyUI не вернул идентификатор задачи.")

        loop = asyncio.get_running_loop()
        deadline = loop.time() + VIDEO_TIMEOUT_SECONDS
        history_item = None
        while loop.time() < deadline:
            await asyncio.sleep(VIDEO_POLL_SECONDS)
            try:
                async with session.get(
                    f"{base}/history/{prompt_id}",
                    timeout=timeout,
                ) as response:
                    if response.status >= 400:
                        continue
                    history = await response.json(content_type=None)
            except (aiohttp.ClientError, asyncio.TimeoutError):
                continue

            if isinstance(history, dict):
                history_item = history.get(prompt_id)
                if isinstance(history_item, dict):
                    video_file = _find_video_file(history_item)
                    if video_file:
                        break
                    status = history_item.get("status", {})
                    if isinstance(status, dict) and status.get("status_str") == "error":
                        raise VideoGenerationError("ComfyUI завершил генерацию с ошибкой.")
        else:
            raise VideoGenerationError(
                "Генерация заняла слишком много времени. Попробуй более короткий запрос."
            )

        video_file = _find_video_file(history_item or {})
        if not video_file:
            raise VideoGenerationError(
                "Workflow завершился, но не вернул видео. Проверь выходной Video Combine узел."
            )

        query = urlencode({
            "filename": video_file["filename"],
            "subfolder": video_file.get("subfolder", ""),
            "type": video_file.get("type", "output"),
        })
        try:
            async with session.get(f"{base}/view?{query}", timeout=aiohttp.ClientTimeout(total=120)) as response:
                if response.status >= 400:
                    raise VideoGenerationError(
                        f"Не удалось скачать результат ComfyUI (HTTP {response.status})."
                    )
                length = response.content_length
                if length is not None and length > VIDEO_MAX_BYTES:
                    raise VideoGenerationError(
                        "Видео превышает лимит Discord для загрузки ботом."
                    )
                chunks = []
                total = 0
                async for chunk in response.content.iter_chunked(64 * 1024):
                    total += len(chunk)
                    if total > VIDEO_MAX_BYTES:
                        raise VideoGenerationError(
                            "Видео превышает лимит Discord для загрузки ботом."
                        )
                    chunks.append(chunk)
        except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
            raise VideoGenerationError("Не удалось скачать готовое видео.") from exc

        filename = Path(video_file["filename"]).name
        if not filename.lower().endswith((".mp4", ".webm", ".mov", ".mkv")):
            filename = "lizzard_ai_video.mp4"
        return b"".join(chunks), filename
