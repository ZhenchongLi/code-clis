from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import httpx
from selectolax.parser import HTMLParser

from ...shared.ai_client import AIClient
from ...shared.config import config_manager
from ...shared.utils import CLIContext


class ProcessorError(Exception):
    """Custom exception for URL processing errors"""
    pass


class Url2mdProcessor:
    """Process URLs and convert them to Markdown using AI"""

    def __init__(self, cli_ctx: CLIContext):
        self.cli_ctx = cli_ctx
        self.ai_client = AIClient(config_manager)
        self._playwright_available = self._check_playwright()

    def _check_playwright(self) -> bool:
        """Check if Playwright is available"""
        try:
            from playwright.async_api import async_playwright
            return True
        except ImportError:
            return False

    async def convert_url(
        self,
        url: str,
        output_file: Path | None = None,
        ai_provider: str | None = None,
        style: str = "technical",
        use_playwright: bool = False,
        cookies_file: Path | None = None,
        wait_time: int = 3,
        user_agent: str | None = None,
        clean_content: bool = True,
    ) -> Path:
        """Convert a single URL to Markdown"""
        if use_playwright and not self._playwright_available:
            raise ProcessorError("Playwright is not installed. Run: uv add playwright")

        self.cli_ctx.info(f"🌐 Fetching content from: {url}")

        # Extract content
        if use_playwright:
            content_data = await self._extract_with_playwright(
                url, cookies_file, wait_time, user_agent
            )
        else:
            content_data = await self._extract_with_httpx(url, user_agent)

        if not content_data.get("content"):
            raise ProcessorError("Failed to extract content from URL")

        # Generate output filename if not provided
        if output_file is None:
            title = content_data.get("title", "article")
            safe_title = re.sub(r'[^\w\s-]', '', title).strip()
            safe_title = re.sub(r'[-\s]+', '-', safe_title)
            output_file = Path(f"{safe_title[:50]}.md")

        # Convert to Markdown using AI
        if clean_content:
            self.cli_ctx.info("🤖 Converting to Markdown using AI...")
            markdown_content = await self._convert_to_markdown(
                content_data, ai_provider, style
            )
        else:
            # Simple HTML to Markdown without AI
            markdown_content = self._html_to_basic_markdown(content_data)

        # Write to file
        output_file.write_text(markdown_content, encoding="utf-8")
        return output_file

    async def batch_convert(
        self,
        urls_file: Path,
        output_dir: Path | None = None,
        ai_provider: str | None = None,
        style: str = "technical",
        use_playwright: bool = False,
        cookies_file: Path | None = None,
        max_concurrent: int = 3,
        delay: int = 1,
    ) -> List[Path]:
        """Convert multiple URLs to Markdown"""
        if output_dir is None:
            output_dir = Path.cwd()
        else:
            output_dir.mkdir(parents=True, exist_ok=True)

        # Read URLs from file
        urls = []
        for line in urls_file.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                urls.append(line)

        if not urls:
            raise ProcessorError("No valid URLs found in file")

        self.cli_ctx.info(f"📋 Processing {len(urls)} URLs...")

        # Process URLs with concurrency limit
        semaphore = asyncio.Semaphore(max_concurrent)
        results = []

        async def process_url(url: str) -> Path | None:
            async with semaphore:
                try:
                    result = await self.convert_url(
                        url=url,
                        output_file=None,  # Auto-generate filename
                        ai_provider=ai_provider,
                        style=style,
                        use_playwright=use_playwright,
                        cookies_file=cookies_file,
                    )
                    # Move to output directory
                    final_path = output_dir / result.name
                    if result != final_path:
                        result.rename(final_path)

                    self.cli_ctx.info(f"✅ {url} -> {final_path.name}")
                    await asyncio.sleep(delay)  # Be respectful with delays
                    return final_path
                except Exception as e:
                    self.cli_ctx.error(f"❌ Failed to process {url}: {e}")
                    return None

        # Execute all conversions
        tasks = [process_url(url) for url in urls]
        completed = await asyncio.gather(*tasks, return_exceptions=True)

        # Filter successful results
        for result in completed:
            if isinstance(result, Path):
                results.append(result)

        return results

    async def get_article_info(self, url: str) -> Dict[str, Any]:
        """Get article information without conversion"""
        content_data = await self._extract_with_httpx(url)

        return {
            "title": content_data.get("title", ""),
            "author": content_data.get("author", ""),
            "description": content_data.get("description", ""),
            "content_length": len(content_data.get("content", "")),
            "publish_date": content_data.get("publish_date", ""),
            "content": content_data.get("content", ""),
        }

    async def _extract_with_httpx(
        self, url: str, user_agent: str | None = None
    ) -> Dict[str, Any]:
        """Extract content using httpx (for regular sites)"""
        headers = {
            "User-Agent": user_agent or "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }

        # Special handling for WeChat articles
        if "mp.weixin.qq.com" in url:
            headers.update(self._get_wechat_headers())

        async with httpx.AsyncClient(follow_redirects=True, timeout=30.0) as client:
            try:
                response = await client.get(url, headers=headers)
                response.raise_for_status()

                # Handle different encodings
                content = response.text
                parser = HTMLParser(content)

                return self._parse_content(parser, url)

            except httpx.RequestError as e:
                raise ProcessorError(f"Failed to fetch URL: {e}")
            except httpx.HTTPStatusError as e:
                raise ProcessorError(f"HTTP error {e.response.status_code}: {e}")

    async def _extract_with_playwright(
        self,
        url: str,
        cookies_file: Path | None = None,
        wait_time: int = 3,
        user_agent: str | None = None,
    ) -> Dict[str, Any]:
        """Extract content using Playwright (for JS-heavy or anti-crawler sites)"""
        from playwright.async_api import async_playwright

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)

            # Create context with custom user agent
            context_options = {}
            if user_agent:
                context_options["user_agent"] = user_agent

            context = await browser.new_context(**context_options)

            # Load cookies if provided
            if cookies_file and cookies_file.exists():
                try:
                    cookies = json.loads(cookies_file.read_text())
                    await context.add_cookies(cookies)
                    self.cli_ctx.info("🍪 Loaded cookies for authentication")
                except Exception as e:
                    self.cli_ctx.warning(f"Failed to load cookies: {e}")

            page = await context.new_page()

            # Special handling for WeChat articles
            if "mp.weixin.qq.com" in url:
                await self._setup_wechat_page(page)

            try:
                await page.goto(url, wait_until="networkidle", timeout=30000)
                await asyncio.sleep(wait_time)  # Wait for JS to load

                # Get page content
                content = await page.content()
                parser = HTMLParser(content)

                result = self._parse_content(parser, url)

                await browser.close()
                return result

            except Exception as e:
                await browser.close()
                raise ProcessorError(f"Failed to extract with Playwright: {e}")

    def _get_wechat_headers(self) -> Dict[str, str]:
        """Get headers optimized for WeChat articles"""
        return {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Cache-Control": "max-age=0",
        }

    async def _setup_wechat_page(self, page) -> None:
        """Setup page for WeChat article extraction"""
        # Block images and other resources to speed up loading
        await page.route("**/*.{png,jpg,jpeg,gif,svg,css}", lambda route: route.abort())

        # Set viewport
        await page.set_viewport_size({"width": 1920, "height": 1080})

    def _parse_content(self, parser: HTMLParser, url: str) -> Dict[str, Any]:
        """Parse content from HTMLParser object"""
        # Determine the site type for specialized parsing
        if "mp.weixin.qq.com" in url:
            return self._parse_wechat_article(parser)
        else:
            return self._parse_general_article(parser)

    def _parse_wechat_article(self, parser: HTMLParser) -> Dict[str, Any]:
        """Parse WeChat public account article"""
        result = {}

        # Title
        title_elem = parser.css_first("h1.rich_media_title") or parser.css_first("h1")
        result["title"] = title_elem.text(strip=True) if title_elem else ""

        # Author
        author_elem = parser.css_first("a.rich_media_meta_link") or parser.css_first("span.rich_media_meta_text")
        result["author"] = author_elem.text(strip=True) if author_elem else ""

        # Publish date
        date_elem = parser.css_first("em#publish_time") or parser.css_first("span.rich_media_meta_text")
        result["publish_date"] = date_elem.text(strip=True) if date_elem else ""

        # Main content
        content_elem = parser.css_first("div.rich_media_content") or parser.css_first("div#js_content")
        if content_elem:
            # Remove unwanted elements
            for elem in content_elem.css("script, style, noscript"):
                elem.decompose()

            result["content"] = content_elem.html
        else:
            result["content"] = ""

        # Description (meta or first paragraph)
        desc_elem = parser.css_first("meta[property='og:description']")
        if desc_elem:
            result["description"] = desc_elem.attributes.get("content", "")
        else:
            first_p = parser.css_first("p")
            result["description"] = first_p.text(strip=True)[:200] if first_p else ""

        return result

    def _parse_general_article(self, parser: HTMLParser) -> Dict[str, Any]:
        """Parse general web article"""
        result = {}

        # Title - try multiple selectors
        title_selectors = [
            "h1",
            "[class*='title']",
            "[class*='headline']",
            "title",
            "meta[property='og:title']",
        ]

        for selector in title_selectors:
            elem = parser.css_first(selector)
            if elem:
                if elem.tag == "meta":
                    result["title"] = elem.attributes.get("content", "")
                else:
                    result["title"] = elem.text(strip=True)
                if result["title"]:
                    break

        # Author
        author_selectors = [
            "[class*='author']",
            "[class*='byline']",
            "[rel='author']",
            "meta[property='article:author']",
        ]

        for selector in author_selectors:
            elem = parser.css_first(selector)
            if elem:
                if elem.tag == "meta":
                    result["author"] = elem.attributes.get("content", "")
                else:
                    result["author"] = elem.text(strip=True)
                if result.get("author"):
                    break

        # Content - try to find main article content
        content_selectors = [
            "article",
            "[class*='content']",
            "[class*='article']",
            "[class*='post']",
            "main",
            ".entry-content",
            "#content",
        ]

        for selector in content_selectors:
            elem = parser.css_first(selector)
            if elem:
                # Remove unwanted elements
                for unwanted in elem.css("script, style, noscript, nav, aside"):
                    unwanted.decompose()

                content_text = elem.text(strip=True)
                if len(content_text) > 100:  # Must have substantial content
                    result["content"] = elem.html
                    break

        # Fallback: use body content
        if not result.get("content"):
            body = parser.css_first("body")
            if body:
                # Remove common non-content elements
                for elem in body.css("nav, header, footer, aside, script, style"):
                    elem.decompose()
                result["content"] = body.html

        # Description
        desc_elem = parser.css_first("meta[property='og:description']") or parser.css_first("meta[name='description']")
        if desc_elem:
            result["description"] = desc_elem.attributes.get("content", "")
        else:
            # Use first paragraph as description
            content_parser = HTMLParser(result.get("content", ""))
            first_p = content_parser.css_first("p")
            result["description"] = first_p.text(strip=True)[:200] if first_p else ""

        # Set defaults
        result.setdefault("title", "Untitled Article")
        result.setdefault("author", "Unknown Author")
        result.setdefault("publish_date", "")
        result.setdefault("description", "")
        result.setdefault("content", "")

        return result

    async def _convert_to_markdown(
        self, content_data: Dict[str, Any], ai_provider: str | None, style: str
    ) -> str:
        """Convert extracted content to clean Markdown using AI"""
        prompt = self._build_conversion_prompt(content_data, style)

        try:
            response = await self.ai_client.generate_async(
                prompt=prompt,
                provider_override=ai_provider,
            )
            return response.strip()
        except Exception as e:
            self.cli_ctx.warning(f"AI conversion failed: {e}")
            # Fallback to basic HTML to Markdown
            return self._html_to_basic_markdown(content_data)

    def _build_conversion_prompt(self, content_data: Dict[str, Any], style: str) -> str:
        """Build prompt for AI conversion"""
        title = content_data.get("title", "")
        author = content_data.get("author", "")
        content = content_data.get("content", "")

        return f"""Convert this web article to clean, well-structured Markdown format.

**Style**: {style}
**Title**: {title}
**Author**: {author}

**Raw HTML Content**:
{content}

**Instructions**:
1. Convert to clean Markdown format
2. Preserve the article structure and formatting
3. Remove any advertisements, navigation elements, or irrelevant content
4. Keep only the main article content
5. Use appropriate Markdown headings (##, ###, etc.)
6. Format lists, links, and emphasis properly
7. Include the title as an H1 heading
8. Include author information if available
9. Style should be {style} - adjust tone accordingly

**Output only the final Markdown content, no explanations.**"""

    def _html_to_basic_markdown(self, content_data: Dict[str, Any]) -> str:
        """Basic HTML to Markdown conversion (fallback)"""
        title = content_data.get("title", "")
        author = content_data.get("author", "")
        content = content_data.get("content", "")

        # Basic HTML parsing
        parser = HTMLParser(content)

        # Convert to text with some structure
        text_content = parser.text(separator="\n", strip=True)

        # Build basic Markdown
        markdown_lines = []

        if title:
            markdown_lines.append(f"# {title}")
            markdown_lines.append("")

        if author:
            markdown_lines.append(f"**Author**: {author}")
            markdown_lines.append("")

        # Add content with basic paragraph breaks
        paragraphs = [p.strip() for p in text_content.split("\n") if p.strip()]
        markdown_lines.extend(paragraphs)

        return "\n\n".join(markdown_lines)