import ipaddress
import re
import socket
from urllib.parse import urljoin, urlparse

import pymupdf
import requests
from bs4 import BeautifulSoup
from docx import Document as DocxDocument
from langchain_text_splitters import RecursiveCharacterTextSplitter
from playwright.sync_api import sync_playwright

ALLOWED_TYPES = {"pdf", "docx", "txt"}
MAX_FILE_SIZE = 10 * 1024 * 1024   # 10 MB
MAX_PAGE_SIZE = 5 * 1024 * 1024    # 5 MB for scraped pages

# about 375 tokens per chunk, about 16% overlap (characters, not tokens)
splitter = RecursiveCharacterTextSplitter(chunk_size=1500, chunk_overlap=250)

PAGE_NUMBER = re.compile(r"(page\s*)?\d+(\s*of\s*\d+)?", re.IGNORECASE)


def extract_text(uploaded_file, file_type):
    if file_type == "pdf":
        pdf = pymupdf.open(stream=uploaded_file.read(), filetype="pdf")#we say it open the file
        try:
            return "\n".join(page.get_text() for page in pdf)# extract the string only text page by page, join each page by \n
        finally:
            pdf.close()

        # In short: for a PDF, open it from the uploaded bytes, grab the text from every page, join it all together, then make sure to close the PDF afterward — and return that combined text.

    if file_type == "docx":
        doc = DocxDocument(uploaded_file)
        parts = [p.text for p in doc.paragraphs] #a list comprehension: for each paragraph p, grab just its text (p.text). This builds a list of strings, one per paragraph.
        for table in doc.tables: #loop through every table in the document.
            for row in table.rows: #loop through every row in that table.
                parts.append(" | ".join(cell.text for cell in row.cells))  #glue all the cells of that row together into one string, separated by " | " (so a row becomes something like "Name | Age | City").
        return "\n".join(parts)

    if file_type == "txt":
        return uploaded_file.read().decode("utf-8", errors="ignore")
    
    raise ValueError(f"Unsupported file type: {file_type}")


def clean_text(text):
    lines = [ln.rstrip() for ln in text.splitlines()]  # remove just extra spaces in lines, for that it convert each line to list element
    lines = [ln for ln in lines if not PAGE_NUMBER.fullmatch(ln.strip())]# just to remove the page number
    text = "\n".join(lines) #convert again from list to single big string adding\n like, "Hello World\nThis is page one.\n\n\n\nThanks for reading."
    text = re.sub(r"\n{3,}", "\n\n", text)# re.sub(pattern, replacement, text)
    return text.strip()


def split_text(text):
    return splitter.split_text(text)


def is_safe_url(url):
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False
    try:
        infos = socket.getaddrinfo(parsed.hostname, None)
    except socket.gaierror:
        return False
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            return False
    return True


# def scrape_url(url):
#     response = requests.get(url, timeout=10, headers={"User-Agent": "KBChatbotBot/1.0"})
#     response.raise_for_status()
#     if len(response.content) > MAX_PAGE_SIZE:
#         raise ValueError("page too large")
#     soup = BeautifulSoup(response.text, "html.parser")
#     for tag in soup(["script", "style", "nav", "header", "footer", "aside", "noscript"]):
#         tag.decompose()
#     return soup.get_text(separator="\n")




def _extract_clean_html_text(html):
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer", "aside", "noscript"]):
        tag.decompose()
    return soup.get_text(separator="\n")


def _scrape_static(url):
    current = url
    for _ in range(3):
        if not is_safe_url(current):
            raise ValueError("unsafe url")
        response = requests.get(
            current,
            timeout=10,
            headers={"User-Agent": "KBChatbotBot/1.0"},
            allow_redirects=False,
        )
        if response.is_redirect or response.is_permanent_redirect:
            location = response.headers.get("Location")
            if not location:
                raise ValueError("redirect without location")
            current = urljoin(current, location)
            continue
        response.raise_for_status()
        if len(response.content) > MAX_PAGE_SIZE:
            raise ValueError("page too large")
        return _extract_clean_html_text(response.text)
    raise ValueError("too many redirects")


def _scrape_with_playwright(url):
    current = url
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            context = browser.new_context(user_agent="KBChatbotBot/1.0")

            def handle_route(route):
                req = route.request
                if req.resource_type in ["image", "media", "font", "stylesheet"]:
                    route.abort()
                    return
                if req.is_navigation_request() and not is_safe_url(req.url):
                    route.abort()
                    return
                route.continue_()

            context.route("**/*", handle_route)
            page = context.new_page()
            response = page.goto(current, wait_until="networkidle", timeout=20000)
            current = page.url
            if not is_safe_url(current):
                raise ValueError("unsafe redirect")
            if response is not None and not response.ok:
                raise ValueError(f"page load failed: {response.status}")
            html = page.content()
        finally:
            browser.close()

    if len(html.encode("utf-8")) > MAX_PAGE_SIZE:
        raise ValueError("page too large")
    return _extract_clean_html_text(html)


def scrape_url(url):
    text = _scrape_static(url)
    cleaned = text.strip()
    if len(cleaned) < 150 or "enable javascript" in cleaned.lower():
        text = _scrape_with_playwright(url)
    return text