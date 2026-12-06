from __future__ import annotations

import json
import logging
import time
from typing import Optional
from urllib import error, request

from ..config import settings

logger = logging.getLogger(__name__)

TRANSIENT_HTTP_CODES = {429, 500, 502, 503, 504}


class GeminiServiceError(Exception):
    """Raised when Gemini cannot return a usable response."""

    def __init__(
        self,
        message: str,
        status_code: Optional[int] = None,
        error_type: str = 'gemini_error',
    ):
        super().__init__(message)
        self.status_code = status_code
        self.error_type = error_type


class GeminiService:
    def __init__(self, api_key: str | None = None, model: str | None = None):
        self.api_key = api_key or settings.gemini_api_key
        self.model = model or settings.gemini_model

    @property
    def available(self) -> bool:
        return bool(self.api_key)

    def generate(self, prompt: str, max_retries: int = 2) -> str:
        if not self.api_key:
            raise GeminiServiceError(
                'Gemini API key is not configured',
                status_code=503,
                error_type='missing_api_key',
            )

        endpoint = (
            f'https://generativelanguage.googleapis.com/v1beta/models/'
            f'{self.model}:generateContent?key={self.api_key}'
        )
        payload = json.dumps({'contents': [{'parts': [{'text': prompt}]}]}).encode('utf-8')

        last_exc: Optional[Exception] = None
        for attempt in range(max_retries + 1):
            request_data = request.Request(
                endpoint,
                data=payload,
                headers={'Content-Type': 'application/json'},
                method='POST',
            )
            try:
                with request.urlopen(request_data, timeout=30) as response:
                    body = json.loads(response.read().decode('utf-8'))
                try:
                    text = body['candidates'][0]['content']['parts'][0]['text'].strip()
                    if not text:
                        raise GeminiServiceError(
                            'Gemini returned an empty response',
                            error_type='empty_response',
                        )
                    return text
                except (KeyError, IndexError, TypeError, AttributeError) as exc:
                    raise GeminiServiceError(
                        'Gemini returned an incomplete response',
                        error_type='incomplete_response',
                    ) from exc

            except error.HTTPError as exc:
                code = exc.code
                last_exc = exc
                logger.warning(
                    'Gemini API HTTP %s for model=%s (attempt %s/%s)',
                    code,
                    self.model,
                    attempt + 1,
                    max_retries + 1,
                )
                if code in TRANSIENT_HTTP_CODES and attempt < max_retries:
                    time.sleep(1.0 * (2 ** attempt))
                    continue
                if code in (401, 403):
                    raise GeminiServiceError(
                        'Gemini authentication failed',
                        status_code=code,
                        error_type='auth_error',
                    ) from exc
                if code == 404:
                    raise GeminiServiceError(
                        f'Configured Gemini model "{self.model}" was not found',
                        status_code=code,
                        error_type='model_not_found',
                    ) from exc
                if code == 429:
                    raise GeminiServiceError(
                        'Gemini API quota or rate limit exceeded',
                        status_code=code,
                        error_type='quota_exhausted',
                    ) from exc
                if code == 400:
                    raise GeminiServiceError(
                        'Gemini rejected the request payload',
                        status_code=code,
                        error_type='bad_request',
                    ) from exc
                raise GeminiServiceError(
                    f'Gemini service unavailable (HTTP {code})',
                    status_code=code,
                    error_type='service_unavailable',
                ) from exc

            except TimeoutError as exc:
                last_exc = exc
                logger.warning(
                    'Gemini API timeout for model=%s (attempt %s/%s)',
                    self.model,
                    attempt + 1,
                    max_retries + 1,
                )
                if attempt < max_retries:
                    time.sleep(1.0 * (2 ** attempt))
                    continue
                raise GeminiServiceError(
                    'Gemini request timed out',
                    status_code=504,
                    error_type='timeout',
                ) from exc

            except (error.URLError, json.JSONDecodeError) as exc:
                last_exc = exc
                logger.warning('Gemini network/decode error for model=%s: %s', self.model, type(exc).__name__)
                raise GeminiServiceError(
                    'Unable to reach Gemini service',
                    status_code=503,
                    error_type='network_error',
                ) from exc

        raise GeminiServiceError('Gemini request failed', error_type='gemini_error') from last_exc
