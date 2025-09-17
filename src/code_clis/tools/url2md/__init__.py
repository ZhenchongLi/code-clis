"""URL to Markdown conversion tool

Convert web articles (especially WeChat public account articles) to clean Markdown format.
Supports anti-crawler measures using Playwright and cookie authentication.
"""

from .cli import url2md

__all__ = ["url2md"]