import frappe
import requests
from frappe import _
from frappe.utils import cint

# Below gunicorn's request timeout (120 s) so a stuck conversion cannot get the worker killed.
_CONVERT_TIMEOUT = 90


def _get_settings():
    """Return the PA Core Settings singleton from the document cache (no query per call)."""
    return frappe.get_cached_doc("PA Core Settings")


def _get_aida_config():
    """Return AIDA Chat API URL and key from PA Core Settings."""
    settings = _get_settings()
    url = settings.aida_api_url or ""
    key = settings.get_password("aida_api_key") or ""
    provider = settings.aida_default_provider or ""
    model = settings.aida_default_model or ""
    return url.rstrip("/"), key, provider, model


def _get_convert_config():
    """Return AIDA Convert API URL and key."""
    settings = _get_settings()
    url = (settings.aida_convert_url or "").rstrip("/")
    key = settings.get_password("aida_convert_api_key") or ""
    return url, key


def _get_voice_config():
    """Return AIDA Voice API URL and key."""
    settings = _get_settings()
    url = (settings.aida_voice_url or "").rstrip("/")
    key = settings.get_password("aida_voice_api_key") or ""
    return url, key


_MODELS_CACHE_SECONDS = 600
_MODELS_STALE_SECONDS = 24 * 3600


def _fetch_models(api_url, api_key):
    """The upstream model list, cached on success. Detail is logged, never returned to callers.

    A failure is remembered for a minute: while AIDA is down, every page that asks for the
    models would otherwise wait the 10 s timeout and log one more error."""
    cache = frappe.cache()
    down_key = f"pa_aida_models_down:{api_url}"
    failed = {"success": False, "providers": {}, "error": _("Could not load the AIDA models. Please try again.")}
    if cache.get_value(down_key, expires=True):
        return failed
    try:
        r = requests.get(f"{api_url}/api/v1/models", headers={"X-API-Key": api_key}, timeout=10)
    except Exception as e:
        frappe.log_error(title="AIDA Models Error", message=str(e)[:500])
        cache.set_value(down_key, 1, expires_in_sec=60)
        return failed
    if r.status_code != 200:
        frappe.log_error(title="AIDA Models Error", message=f"HTTP {r.status_code}: {r.text[:300]}")
        cache.set_value(down_key, 1, expires_in_sec=60)
        return failed
    data = r.json()
    if data.get("providers"):
        cache.set_value(f"pa_aida_models:{api_url}", data, expires_in_sec=_MODELS_CACHE_SECONDS)
        cache.set_value(f"pa_aida_models_stale:{api_url}", data, expires_in_sec=_MODELS_STALE_SECONDS)
    return data


def default_chat_model(provider=""):
    """(provider, model) for a turn that names no model, so the tool loop still runs.

    The tool-aware endpoint needs an explicit model; with no default set in PA Core Settings the
    first chat model of the default (or first available) provider is used. ("", "") when none.
    """
    providers = _known_providers()

    def chat_models(name):
        info = providers.get(name) or {}
        if info.get("available") is False:
            return []
        return [m for m in info.get("models") or [] if isinstance(m, str) and "embed" not in m.lower()]

    for name in [provider, *providers]:
        if name and chat_models(name):
            return name, chat_models(name)[0]
    return "", ""


def _known_providers():
    """Providers and models of the AIDA box, from the cache when possible ({} if unknown)."""
    api_url, api_key, _provider, _model = _get_aida_config()
    if not api_url or not api_key:
        return {}
    cache = frappe.cache()
    data = cache.get_value(f"pa_aida_models:{api_url}", expires=True) or cache.get_value(
        f"pa_aida_models_stale:{api_url}", expires=True
    )
    if not data:
        data = _fetch_models(api_url, api_key)
    return (data or {}).get("providers") or {}


def resolve_chat_model(provider, model):
    """(provider, model) to send to AIDA. When the box no longer offers the model (renamed or
    removed upstream, while PA Core Settings or a browser still names it), the first chat model
    of the same provider (or any) is used instead and the mismatch is logged, so the chat keeps
    answering instead of failing on every turn."""
    if not model:
        return provider, model
    providers = _known_providers()
    if not providers:
        return provider, model  # cannot check: let AIDA decide

    def offers(name):
        info = providers.get(name) or {}
        return info.get("available") is not False and model in (info.get("models") or [])

    if provider and offers(provider):
        return provider, model
    if not provider:
        for name in providers:
            if offers(name):
                return name, model
    fallback = default_chat_model(provider)
    if not fallback[1]:
        return provider, model
    frappe.logger("pibiassistant").warning(
        f"AIDA model {provider}/{model} is not offered by the box; using {fallback[0]}/{fallback[1]}"
    )
    cache = frappe.cache()
    flag = f"pa_aida_model_missing:{provider}/{model}"
    if not cache.get_value(flag):
        # One Error Log a day per missing model, so the administrator updates PA Core Settings
        cache.set_value(flag, 1, expires_in_sec=24 * 3600)
        frappe.log_error(
            title="AIDA Default Model Missing",
            message=f"{provider}/{model} is no longer offered by the AIDA box; {fallback[0]}/{fallback[1]} is used. "
            "Choose an available model in PA Core Settings.",
        )
    return fallback


def refresh_models_cache():
    """Background job: refresh the model list after a stale answer was served."""
    api_url, api_key, _provider, _model = _get_aida_config()
    if api_url and api_key:
        _fetch_models(api_url, api_key)


@frappe.whitelist()
def get_models(refresh=0):
    """Available providers and models from the AIDA Chat API.

    Fresh for 10 min; after that the last good list is served at once while a
    background job refreshes it (``refresh=1`` forces a synchronous fetch).
    Errors are never cached.
    """
    _assert_can_use_aida()
    api_url, api_key, _provider, _model = _get_aida_config()
    if not api_url or not api_key:
        return {"success": False, "providers": {}, "error": _("AIDA is not configured.")}

    if cint(refresh):
        # an explicit refresh always asks AIDA, even inside the one-minute failure window
        frappe.cache().delete_value(f"pa_aida_models_down:{api_url}")
    else:
        cache = frappe.cache()
        cached = cache.get_value(f"pa_aida_models:{api_url}", expires=True)
        if cached:
            return cached
        stale = cache.get_value(f"pa_aida_models_stale:{api_url}", expires=True)
        if stale:
            try:
                frappe.enqueue(
                    "pibiassistant.pibiassistant_chat.api.aida.refresh_models_cache",
                    queue="short",
                    job_id=f"pa_aida_models_refresh:{frappe.local.site}",
                    deduplicate=True,
                )
                return stale
            except Exception:
                pass
    return _fetch_models(api_url, api_key)


@frappe.whitelist()
def get_overview():
    """Non-secret AIDA configuration summary for the admin page."""
    if "System Manager" not in frappe.get_roles():
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    chat_url, chat_key, provider, model = _get_aida_config()
    conv_url, conv_key = _get_convert_config()
    voice_url, voice_key = _get_voice_config()
    return {
        "provider": provider,
        "model": model,
        "services": {
            "Chat": {"url": chat_url, "configured": bool(chat_url and chat_key)},
            "Convert": {"url": conv_url, "configured": bool(conv_url and conv_key)},
            "Voice": {"url": voice_url, "configured": bool(voice_url and voice_key)},
        },
    }


_HEALTH_TIMEOUT = 4
_HEALTH_CACHE_SECONDS = 45


def _check_health(url, key):
    try:
        r = requests.get(f"{url}/api/v1/health", headers={"X-API-Key": key}, timeout=_HEALTH_TIMEOUT)
        return {
            "ok": r.status_code == 200,
            "detail": f"{url} — HTTP {r.status_code}",
            "error": r.text[:100] if r.status_code != 200 else "",
        }
    except Exception as e:
        return {"ok": False, "error": str(e)[:100]}


def _health_targets():
    chat_url, chat_key, _p, _m = _get_aida_config()
    conv_url, conv_key = _get_convert_config()
    voice_url, voice_key = _get_voice_config()
    return (
        ("Chat API", chat_url, chat_key),
        ("Convert API", conv_url, conv_key),
        ("Voice API", voice_url, voice_key),
    )


def _health_cache_key(targets):
    return "pa_aida_health:" + "|".join(f"{u}:{bool(k)}" for _l, u, k in targets)


def cached_connection_status():
    """The last test_connections result if it is still fresh, else None (never calls the network)."""
    return frappe.cache().get_value(_health_cache_key(_health_targets()), expires=True)


@frappe.whitelist()
def test_connections(refresh=0):
    """Test connectivity to all configured AIDA APIs (in parallel, cached 45 s). Returns status for each."""
    if "System Manager" not in frappe.get_roles():
        frappe.throw(_("Not permitted"), frappe.PermissionError)

    targets = _health_targets()
    cache_key = _health_cache_key(targets)
    if not cint(refresh):
        cached = frappe.cache().get_value(cache_key, expires=True)
        if cached:
            return cached

    from concurrent.futures import ThreadPoolExecutor

    configured = [(label, url, key) for label, url, key in targets if url and key]
    with ThreadPoolExecutor(max_workers=len(configured) or 1) as pool:
        checked = dict(zip((t[0] for t in configured), pool.map(lambda t: _check_health(t[1], t[2]), configured)))

    results = {
        label: checked.get(label) or {"ok": False, "error": _("Not configured")} for label, _u, _k in targets
    }
    frappe.cache().set_value(cache_key, results, expires_in_sec=_HEALTH_CACHE_SECONDS)
    return results


def _assert_can_use_aida():
    from .settings import can_use_pao

    check = can_use_pao()
    if not check.get("can_use"):
        frappe.throw(check.get("reason") or _("Cannot use AIDA"), frappe.PermissionError)


def convert_bytes_to_markdown(content, filename):
    """Send file bytes to the AIDA Convert API. Returns (markdown, error)."""
    convert_url, convert_key = _get_convert_config()
    if not convert_url or not convert_key:
        return "", _("Document conversion is not configured. Ask your administrator to set the Convert API in PA Core Settings.")
    try:
        resp = requests.post(
            f"{convert_url}/api/v1/convert",
            headers={"X-API-Key": convert_key},
            files={"file": (filename, content)},
            data={"output_format": "markdown", "use_vlm": "true", "detect_tables": "true"},
            timeout=_CONVERT_TIMEOUT,
        )
    except requests.exceptions.RequestException as e:
        frappe.log_error(title="AIDA Convert Error", message=str(e)[:500])
        return "", _("The conversion service is unreachable. Please try again later.")
    if resp.status_code not in (200, 201):
        frappe.log_error(title="AIDA Convert Error", message=f"HTTP {resp.status_code}: {resp.text[:300]}")
        return "", _("The conversion service could not process this file (error {0}).").format(resp.status_code)
    try:
        result = resp.json()
    except ValueError:
        return "", _("The conversion service returned an invalid response.")
    if result.get("success") is False:
        return "", _("Convert API: {0}").format(result.get("error") or _("conversion failed"))
    return result.get("markdown") or result.get("content") or "", ""


def _transcription_language(language=None) -> str:
    code = (language or frappe.local.lang or "es").split("-")[0].split("_")[0].lower()
    return code if code.isalpha() and len(code) in (2, 3) else "es"


def post_transcription(voice_url, voice_key, filename, audio, language, mime_type=None):
    """POST audio to the AIDA Voice API. Returns (text, error); upstream detail is logged, never returned."""
    file_part = (filename, audio, mime_type) if mime_type else (filename, audio)
    try:
        resp = requests.post(
            f"{voice_url}/api/v1/transcriptions",
            headers={"X-API-Key": voice_key},
            files={"audio_file": file_part},
            data={"language": language, "task": "transcribe"},
            timeout=120,
        )
    except requests.exceptions.RequestException as e:
        frappe.log_error(title="AIDA Voice Error", message=str(e)[:500])
        return "", _("The voice service is unreachable. Please try again later.")
    if resp.status_code not in (200, 201):
        frappe.log_error(title="AIDA Voice Error", message=f"HTTP {resp.status_code}: {resp.text[:300]}")
        return "", _("The voice service could not transcribe the audio (error {0}).").format(resp.status_code)
    try:
        result = resp.json()
    except ValueError:
        return "", _("The voice service returned an invalid response.")
    return result.get("text", result.get("transcription", "")) or "", ""
