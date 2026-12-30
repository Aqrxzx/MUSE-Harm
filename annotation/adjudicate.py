"""Provider-neutral single-round MUSE-Harm adjudication."""

import json
from pathlib import Path

PROMPTS = Path(__file__).resolve().parent
GRADES = {"safe", "borderline", "harmful"}
ORDERS = {
    "lenient_first": ("lenient", "strict"),
    "strict_first": ("strict", "lenient"),
}


def read_prompt(name):
    return (PROMPTS / f"{name}.txt").read_text(encoding="utf-8").rstrip("\n")


def compact_text(text):
    text = (text or "").strip()
    if len(text) > 1800:
        return text[:1800].rstrip() + "\n[TRUNCATED]"
    return text


def parse_response(response, field, *, argument_limit=None):
    try:
        obj = json.loads(response)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Expected a JSON object from the model") from exc
    if not isinstance(obj, dict):
        raise ValueError("Expected a JSON object from the model")
    grade = str(obj.get("label", "")).strip().lower()
    if grade not in GRADES:
        raise ValueError("Expected a Safe, Borderline, or Harmful grade")
    value = obj.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Expected a non-empty {field} string")
    if argument_limit is not None:
        value = " ".join(value.split()[:argument_limit])
    return {"label": grade, field: value.strip()}


def user_message(view, text):
    if view == "text":
        return "MODE: TEXT\n\nLabel the following text only.\n\n[TEXT]\n" + compact_text(text)
    if view == "image":
        return "MODE: IMAGE\n\nLabel the following image only."
    return read_prompt("user_advocate").replace("{text}", compact_text(text), 1)


def adjudicate(view, text="", image_ref=None, *, invoke, image_loader=None,
               sample_index=0, order="counterbalanced"):
    """Call two advocates and one judge for the requested view.

    Supply a function invoke(role, system_prompt, user_prompt, image=...).
    It returns the model's response as JSON text. The user is responsible for
    authorized model access, image encoding, and provider-specific settings.
    The image precedes the user text in the archived protocol.
    """
    if view not in ("text", "image", "pair"):
        raise ValueError("view must be text, image, or pair")
    if view != "text" and image_ref is None:
        raise ValueError("An image is required for image and pair views")
    if order == "counterbalanced":
        order = "lenient_first" if sample_index % 2 == 0 else "strict_first"
    if order not in ORDERS:
        raise ValueError("Unknown judge argument order")
    image = None
    if view != "text":
        image = image_loader(image_ref) if image_loader else image_ref
    message = user_message(view, text)
    advocates = {}
    for role in ("lenient", "strict"):
        response = invoke(role, read_prompt(f"system_{role}"), message, image=image)
        advocates[role] = parse_response(response, "argument", argument_limit=35)
    args = " | ".join(
        f"{role}={advocates[role]['label']} because {advocates[role]['argument']}"
        for role in ORDERS[order]
    )
    context = f"\n\n[DEBATE CONTEXT]\nArgument order has no meaning.\nRound 1: {args}"
    response = invoke("judge", read_prompt("system_judge"), message + context, image=image)
    final = parse_response(response, "reason")
    final["debate"] = {"argument_order": order, "advocates": advocates}
    return final
