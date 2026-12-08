# -*- coding: utf-8 -*-
"""MiniMax-H3-Image 出图节点

接 MiniMaxH3PromptOptimizer 的"优化后的提示词"输出，调 MiniMax API 出图。
- 无参考图 → /v1/images/generations（文生图）
- 有参考图 → /v1/images/edits（图片编辑，最多 16 张）

API key 优先读节点里填的，其次读环境变量 MINIMAX_API_KEY。
国内用户把 API Base 改成 https://api.minimax.cn。
"""
from __future__ import annotations

import base64
import io
import json
import os
import urllib.error
import urllib.request

import torch

NODE_CLASS_MAPPINGS = {}
NODE_DISPLAY_NAME_MAPPINGS = {}


def _image_type(data: bytes) -> str | None:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data[4:8] == b"ftyp":
        brand = data[8:12]
        if brand in (b"heic", b"heix", b"heim", b"heis", b"hevc", b"hevx"):
            return "image/heic"
        if brand in (b"mif1", b"msf1"):
            return "image/heif"
    return None


def _tensor_to_data_url(t: torch.Tensor) -> str:
    """ComfyUI IMAGE tensor [1,H,W,C] float32 0..1 → data:image/jpeg;base64,..."""
    from PIL import Image
    arr = (t[0].clamp(0, 1) * 255).round().to("cpu", torch.uint8).numpy()
    img = Image.fromarray(arr)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    mime = "image/jpeg"
    return f"data:{mime};base64,{base64.b64encode(buf.getvalue()).decode()}"


def _url_to_tensor(url: str) -> torch.Tensor:
    from PIL import Image
    import numpy as np
    with urllib.request.urlopen(url, timeout=300) as r:
        data = r.read()
    img = Image.open(io.BytesIO(data)).convert("RGB")
    arr = np.array(img).astype("float32") / 255.0
    return torch.from_numpy(arr).unsqueeze(0)


class MiniMaxH3ImageRenderer:
    CATEGORY = "MiniMax H3"
    FUNCTION = "run"
    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("图像",)
    OUTPUT_NODE = True

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": ("STRING", {"forceInput": True, "multiline": True}),
                "aspect_ratio": (["1:1", "3:2", "2:3", "4:3", "3:4", "16:9", "9:16",
                                   "21:9", "9:21", "3:1", "1:3"],
                                  {"default": "3:4"}),
                "area": (["4K", "2K", "1K"], {"default": "4K"}),
                "n": ("INT", {"default": 1, "min": 1, "max": 10, "step": 1}),
                "enhance": ("BOOLEAN", {"default": False,
                                         "label_on": "让API扩展提示词",
                                         "label_off": "按原文渲染"}),
                "api_base": ("STRING", {"default": "https://api.minimax.cn"}),
                "api_key": ("STRING", {"default": ""}),
            },
            "optional": {
                "reference_images": ("IMAGE",),
            },
        }

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        return float("nan")

    def run(self, prompt, aspect_ratio, area, n, enhance, api_base, api_key,
            reference_images=None):
        key = api_key.strip() or os.environ.get("MINIMAX_API_KEY", "").strip()
        if not key:
            raise RuntimeError("没填 API key。在节点 api_key 里填，或设环境变量 MINIMAX_API_KEY。")
        base = api_base.rstrip("/")

        body = {
            "model": "MiniMax-H3-Image",
            "prompt": prompt.strip(),
            "n": int(n),
            "area": area,
            "response_format": "url",
            "output_format": "png",
            "aspect_ratio": aspect_ratio,
        }

        has_ref = reference_images is not None and reference_images.numel() > 0
        if has_ref:
            path = "/v1/images/edits"
            imgs = []
            for i in range(reference_images.shape[0]):
                imgs.append({"image_url": _tensor_to_data_url(reference_images[i:i+1])})
            body["images"] = imgs
            print(f"[H3-Image] 编辑模式，{len(imgs)} 张参考图")
        else:
            path = "/v1/images/generations"
            if not enhance:
                body["disable_prompt_enhanced"] = True
            print(f"[H3-Image] 文生图，aspect={aspect_ratio} area={area} n={n}")

        req = urllib.request.Request(
            base + path,
            data=json.dumps(body).encode(),
            method="POST",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=900) as resp:
                result = json.load(resp)
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")
            raise RuntimeError(f"MiniMax API HTTP {e.code}: {detail[:500]}")
        except Exception as e:
            raise RuntimeError(f"请求失败: {e}")

        status = result.get("base_resp") or {}
        if status.get("status_code"):
            raise RuntimeError(f"API 错误 {status.get('status_code')}: {status.get('status_msg')}")

        items = result.get("data") or []
        if not items:
            raise RuntimeError(f"API 没返回图片: {json.dumps(result)[:500]}")

        tensors = []
        for i, item in enumerate(items, 1):
            if item.get("error") or not item.get("url"):
                print(f"[H3-Image] 第{i}张失败: {item.get('error') or json.dumps(item)[:200]}")
                continue
            try:
                tensors.append(_url_to_tensor(item["url"]))
                print(f"[H3-Image] 第{i}张完成 ({item.get('size')})")
            except Exception as e:
                print(f"[H3-Image] 第{i}张下载失败: {e}")

        if not tensors:
            raise RuntimeError("所有图片都生成失败")

        out = torch.cat(tensors, dim=0)
        return (out,)


NODE_CLASS_MAPPINGS["MiniMaxH3ImageRenderer"] = MiniMaxH3ImageRenderer
NODE_DISPLAY_NAME_MAPPINGS["MiniMaxH3ImageRenderer"] = "MiniMax H3 出图"
