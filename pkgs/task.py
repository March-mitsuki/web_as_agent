from playwright.sync_api import Page
from playwright.sync_api import BrowserContext
from loguru import logger


log = logger.bind(prefix="task")


class Task:
    def __init__(self, name: str):
        self.name = name

    def _is_empty_page(self, page: Page) -> bool:
        return page.locator(".conversation-container").is_visible(timeout=1000 * 5)

    def send(self, ctx: BrowserContext, prompt: str, attachments: List[str]):
        if len(ctx.pages) > 0:
            current_page = ctx.pages[0]
            if not self._is_empty_page(current_page):
                current_page = ctx.new_page()
                current_page.goto("https://gemini.google.com/app")
        else:
            current_page = ctx.new_page()
            current_page.goto("https://gemini.google.com/app")

        input_area = current_page.locator("input-area-v2")
        input_main_area = input_area.locator(".text-input-field-main-area")
        rich_text_area = input_main_area.locator("rich-textarea")
        rich_text_area_textbox = rich_text_area.locator('div[role="textbox"]')
        uploader = current_page.locator("uploader")

        elements = [
            input_area,
            input_main_area,
            rich_text_area,
            rich_text_area_textbox,
            uploader,
        ]
        for el in elements:
            el.wait_for(state="visible")
        log.debug("Input area and upload button found.")

        rich_text_area_textbox.fill(prompt)

        with current_page.expect_file_chooser() as fc_info:
            uploader.click()

            images_files_uploader = current_page.locator("images-files-uploader")
            images_files_uploader.wait_for(state="visible")

            uploader_btn = images_files_uploader.locator(
                'button[data-test-id="local-images-files-uploader-button"]'
            )
            uploader_btn.wait_for(state="visible")
            uploader_btn.click()

            file_chooser = fc_info.value
            file_chooser.set_files(attachments)
            log.info(f"Task {self.name} attachments selected: {attachments}")

        send_btn = current_page.locator(
            ".input-buttons-wrapper-bottom button.send-button.submit"
        )
        send_btn.wait_for(state="visible")

        wait_times = 1
        while True:
            wait_time_ms = min(100 * wait_times * wait_times, 5000)
            log.info(f"Waiting {wait_time_ms}ms for task {self.name} file upload...")
            current_page.wait_for_timeout(wait_time_ms)

            # 检查按钮是否不再被禁用
            if send_btn.get_attribute("aria-disabled") == "false":
                break
            wait_times += 1

        rich_text_area_textbox.click()
        current_page.keyboard.press("Enter")
        log.info(f"Task {self.name} sent.")
