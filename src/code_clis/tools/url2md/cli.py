from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import click

from ...shared.config import config_manager
from ...shared.utils import CLIContext
from .processor import Url2mdProcessor, ProcessorError


@click.group(name="url2md")
@click.pass_context
def url2md(ctx: click.Context) -> None:
    """🌐 URL to Markdown converter

    Convert web articles (especially WeChat public account articles) to clean,
    well-structured Markdown using AI.

    **Supported sites:**
    - WeChat public account articles (mp.weixin.qq.com)
    - General web articles and blogs
    - News articles
    - Documentation pages

    **Examples:**
    ```bash
    # Convert WeChat article
    code-clis url2md convert "https://mp.weixin.qq.com/s/..."

    # Convert with custom output
    code-clis url2md convert "https://example.com/article" -o output.md

    # Use Playwright for anti-crawler sites
    code-clis url2md convert "https://example.com/article" --use-playwright

    # Use cookies for authentication
    code-clis url2md convert "https://example.com/article" --cookies cookies.json
    ```
    """
    pass


@url2md.command()
@click.argument("url", type=str)
@click.option(
    "-o",
    "--output",
    "output_file",
    type=click.Path(path_type=Path),
    help="Output file path (default: auto-generated from title)",
)
@click.option(
    "--ai-provider",
    type=click.Choice(["gemini", "ollama", "anthropic"]),
    help="AI provider to use (overrides config)",
)
@click.option(
    "--style",
    type=click.Choice(["technical", "academic", "business", "casual"]),
    default="technical",
    help="Output style",
)
@click.option(
    "--use-playwright",
    is_flag=True,
    help="Use Playwright browser for JS-heavy or anti-crawler sites",
)
@click.option(
    "--cookies",
    type=click.Path(exists=True, path_type=Path),
    help="Path to cookies JSON file for authentication",
)
@click.option(
    "--wait-time",
    type=int,
    default=3,
    help="Wait time in seconds for page load (when using Playwright)",
)
@click.option(
    "--user-agent",
    type=str,
    help="Custom user agent string",
)
@click.option(
    "--no-formatting",
    is_flag=True,
    help="Don't clean up the extracted content",
)
@click.pass_obj
def convert(
    cli_ctx: CLIContext,
    url: str,
    output_file: Path | None,
    ai_provider: str | None,
    style: str,
    use_playwright: bool,
    cookies: Path | None,
    wait_time: int,
    user_agent: str | None,
    no_formatting: bool,
) -> None:
    """🔄 Convert a web article to Markdown

    **URL**: The web article URL to convert

    The tool will fetch the article content and convert it to clean Markdown using AI.
    For sites with anti-crawler measures, use --use-playwright flag.
    """
    try:
        processor = Url2mdProcessor(cli_ctx)

        # Validate AI provider
        if ai_provider:
            if not processor.ai_client.test_provider(ai_provider):
                cli_ctx.error(f"AI provider '{ai_provider}' is not properly configured")
                cli_ctx.info("Run: code-clis config init")
                sys.exit(1)

        # Run conversion
        result_path = asyncio.run(
            processor.convert_url(
                url=url,
                output_file=output_file,
                ai_provider=ai_provider,
                style=style,
                use_playwright=use_playwright,
                cookies_file=cookies,
                wait_time=wait_time,
                user_agent=user_agent,
                clean_content=not no_formatting,
            )
        )

        cli_ctx.info(f"📝 Output saved to: {result_path}")

    except ProcessorError as e:
        cli_ctx.error(str(e))
        sys.exit(1)
    except KeyboardInterrupt:
        cli_ctx.warning("🛑 Conversion cancelled by user")
        sys.exit(1)
    except Exception as e:
        cli_ctx.error(f"Unexpected error: {str(e)}")
        if cli_ctx.verbose:
            import traceback

            traceback.print_exc()
        sys.exit(1)


@url2md.command()
@click.argument("urls_file", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--output-dir",
    type=click.Path(path_type=Path),
    help="Output directory (default: current directory)",
)
@click.option(
    "--ai-provider",
    type=click.Choice(["gemini", "ollama", "anthropic"]),
    help="AI provider to use (overrides config)",
)
@click.option(
    "--style",
    type=click.Choice(["technical", "academic", "business", "casual"]),
    default="technical",
    help="Output style",
)
@click.option(
    "--use-playwright",
    is_flag=True,
    help="Use Playwright browser for all URLs",
)
@click.option(
    "--cookies",
    type=click.Path(exists=True, path_type=Path),
    help="Path to cookies JSON file for authentication",
)
@click.option(
    "--max-concurrent",
    type=int,
    default=3,
    help="Maximum concurrent conversions",
)
@click.option(
    "--delay",
    type=int,
    default=1,
    help="Delay between requests in seconds (to be respectful)",
)
@click.pass_obj
def batch(
    cli_ctx: CLIContext,
    urls_file: Path,
    output_dir: Path | None,
    ai_provider: str | None,
    style: str,
    use_playwright: bool,
    cookies: Path | None,
    max_concurrent: int,
    delay: int,
) -> None:
    """📁 Convert multiple URLs from a file

    **URLS_FILE**: Text file containing URLs (one per line)

    Converts all URLs in the file to Markdown. Empty lines and lines starting
    with # are ignored.
    """
    try:
        processor = Url2mdProcessor(cli_ctx)

        # Validate AI provider
        if ai_provider:
            if not processor.ai_client.test_provider(ai_provider):
                cli_ctx.error(f"AI provider '{ai_provider}' is not properly configured")
                cli_ctx.info("Run: code-clis config init")
                sys.exit(1)

        # Run batch conversion
        results = asyncio.run(
            processor.batch_convert(
                urls_file=urls_file,
                output_dir=output_dir,
                ai_provider=ai_provider,
                style=style,
                use_playwright=use_playwright,
                cookies_file=cookies,
                max_concurrent=max_concurrent,
                delay=delay,
            )
        )

        if results:
            cli_ctx.success(f"🎉 Successfully converted {len(results)} URLs")
            if cli_ctx.verbose:
                for path in results:
                    cli_ctx.info(f"   ✓ {path}")
        else:
            cli_ctx.warning("⚠️ No URLs were converted")

    except ProcessorError as e:
        cli_ctx.error(str(e))
        sys.exit(1)
    except KeyboardInterrupt:
        cli_ctx.warning("🛑 Batch conversion cancelled by user")
        sys.exit(1)
    except Exception as e:
        cli_ctx.error(f"Unexpected error: {str(e)}")
        if cli_ctx.verbose:
            import traceback

            traceback.print_exc()
        sys.exit(1)


@url2md.command()
@click.argument("url", type=str)
@click.pass_obj
def preview(cli_ctx: CLIContext, url: str) -> None:
    """👀 Preview article content without conversion

    **URL**: The web article URL to preview

    Shows the extracted article title, description, and content length
    without performing AI conversion.
    """
    try:
        processor = Url2mdProcessor(cli_ctx)

        # Get article info
        info = asyncio.run(processor.get_article_info(url))

        cli_ctx.info(f"🌐 Article Preview: {url}")
        cli_ctx.info(f"   Title: {info.get('title', 'Not found')}")
        cli_ctx.info(f"   Author: {info.get('author', 'Not found')}")
        cli_ctx.info(f"   Description: {info.get('description', 'Not found')[:100]}...")
        cli_ctx.info(f"   Content length: {info.get('content_length', 0):,} characters")
        cli_ctx.info(f"   Published: {info.get('publish_date', 'Not found')}")

        # Show first 200 characters of content
        content_preview = info.get('content', '')[:200]
        if content_preview:
            cli_ctx.info(f"   Preview: {content_preview}...")

    except Exception as e:
        cli_ctx.error(f"Failed to preview article: {str(e)}")
        sys.exit(1)


@url2md.command()
@click.pass_obj
def test(cli_ctx: CLIContext) -> None:
    """🧪 Test URL extraction and AI providers

    Tests the availability of required dependencies and AI provider configuration.
    """
    processor = Url2mdProcessor(cli_ctx)

    cli_ctx.info("🧪 Testing Code CLI Tools - url2md")

    # Test dependencies
    cli_ctx.info("\n📦 Dependencies:")

    # Test httpx
    try:
        import httpx
        cli_ctx.info("   httpx: ✅ Available")
    except ImportError:
        cli_ctx.info("   httpx: ❌ Not available")

    # Test selectolax
    try:
        from selectolax.parser import HTMLParser
        cli_ctx.info("   selectolax: ✅ Available")
    except ImportError:
        cli_ctx.info("   selectolax: ❌ Not available")

    # Test Playwright
    try:
        from playwright.async_api import async_playwright
        cli_ctx.info("   Playwright: ✅ Available")
    except ImportError:
        cli_ctx.info("   Playwright: ❌ Not available (optional)")

    # Test AI providers
    cli_ctx.info("\n🤖 AI Providers:")

    providers = processor.ai_client.get_available_providers()
    for provider in providers:
        try:
            is_configured = processor.ai_client.test_provider(provider)
            status = "✅ Configured" if is_configured else "❌ Not configured"
            cli_ctx.info(f"   {provider.title()}: {status}")
        except Exception as e:
            cli_ctx.info(f"   {provider.title()}: ❌ Error - {str(e)}")

    # Show current configuration
    current_provider = config_manager.get_ai_provider()
    cli_ctx.info(f"\n⚙️ Current AI Provider: {current_provider}")

    # Configuration tips
    cli_ctx.info("\n💡 Setup Tips:")
    cli_ctx.info("   • Install missing deps: uv add selectolax playwright")
    cli_ctx.info("   • Install Playwright browsers: playwright install")
    cli_ctx.info("   • Configure AI: code-clis config init")


if __name__ == "__main__":
    url2md()