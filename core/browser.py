from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

from playwright.sync_api import Browser, Error as PlaywrightError, Page, Playwright, sync_playwright

from core.config import RenderConfig


class BrowserSession:
    def __init__(self, config: RenderConfig, logger: logging.Logger) -> None:
        self.config = config
        self.logger = logger
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None

    def __enter__(self) -> BrowserSession:
        try:
            self._playwright = sync_playwright().start()
            self._browser = self._playwright.chromium.launch(headless=True)
        except Exception as exc:
            self.close()
            raise RuntimeError(
                "No se pudo iniciar Chromium. Instálalo con: "
                "python -m playwright install chromium"
            ) from exc
        return self

    def new_page(self) -> Page:
        if self._browser is None:
            raise RuntimeError("La sesión de Chromium no está iniciada.")
        context = self._browser.new_context(
            viewport={"width": self.config.width, "height": self.config.height},
            device_scale_factor=self.config.device_scale_factor,
            reduced_motion="no-preference",
        )
        page = context.new_page()
        page.set_default_timeout(self.config.resource_timeout_ms)
        page.on("pageerror", lambda exc: self.logger.error("Error JavaScript: %s", exc))
        page.on(
            "console",
            lambda message: self.logger.error("Console.error: %s", message.text)
            if message.type == "error"
            else None,
        )
        page.on(
            "requestfailed",
            lambda request: self.logger.warning(
                "Recurso no cargado (%s): %s", request.failure, request.url
            ),
        )
        page.on(
            "response",
            lambda response: self.logger.warning(
                "Recurso HTTP %s: %s", response.status, response.url
            )
            if response.status >= 400
            else None,
        )
        return page

    def load_html(self, page: Page, html_path: Path) -> None:
        page.clock.install(time=0)
        page.clock.pause_at(0)
        try:
            page.goto(html_path.resolve().as_uri(), wait_until="load")
            page.evaluate(
                """async () => {
                    await document.fonts.ready;
                    await Promise.all(Array.from(document.images, image =>
                        image.complete ? Promise.resolve() :
                        new Promise(resolve => {
                            image.addEventListener('load', resolve, {once: true});
                            image.addEventListener('error', resolve, {once: true});
                        })
                    ));
                }"""
            )
            if self.config.start_time:
                page.clock.run_for(self.config.start_time * 1000)
        except PlaywrightError as exc:
            raise RuntimeError(f"No se pudo cargar o preparar el HTML: {exc}") from exc

    def close(self) -> None:
        if self._browser is not None:
            self._browser.close()
            self._browser = None
        if self._playwright is not None:
            self._playwright.stop()
            self._playwright = None

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.close()
