"""
Tools for CrewAI agents to parse Markdown and format JSON.
"""

import re
import json
from typing import Dict, List, Any
from pathlib import Path

try:
    from crewai_tools import BaseTool
except ImportError:
    # Fallback if crewai_tools not available
    class BaseTool:
        pass


class MarkdownParserTool(BaseTool):
    """Tool for parsing Markdown to slides."""
    
    name: str = "Markdown Parser Tool"
    description: str = """Parse Markdown content into slide structure following PowerPoint rules.
    
    Rules:
    - H1 (#) = TITLE slide
    - H2 (##) = CONTENT slide
    - H3+ (###, ####, etc.) = bullet points within current slide
    - Horizontal rules (---) = slide break
    
    Takes markdown content string and returns list of slide dictionaries."""
    
    def _run(self, content: str) -> List[Dict[str, Any]]:
        """Execute the tool."""
        return parse_markdown_to_slides(content)


class JSONFormatterTool(BaseTool):
    """Tool for formatting slides to JSON."""
    
    name: str = "JSON Formatter Tool"
    description: str = """Format parsed slides into structured JSON for PowerPoint presentation.
    
    Takes list of slide dictionaries and returns formatted JSON with metadata and slides array."""
    
    def _run(self, slides: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Execute the tool."""
        return format_to_powerpoint_json(slides)


def parse_markdown_to_slides(content: str) -> List[Dict[str, Any]]:
    """
    Parse Markdown content into slide structure following PowerPoint rules.

    Rules:
    - H1 (#) = TITLE slide
    - H2 (##) = CONTENT slide
    - H3+ (###, ####, etc.) = bullet points within current slide
    - Horizontal rules (---) = slide break

    Args:
        content: Markdown content string

    Returns:
        List of slide dictionaries
    """
    slides = []
    lines = content.split('\n')
    current_slide = None
    current_content = []
    i = 0

    # First pass: extract all footnote definitions
    footnote_defs = _extract_footnote_definitions(lines)
    
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # Skip footnote definition lines (they're already extracted)
        if re.match(r'^\[\^([a-zA-Z0-9_-]+)\]:\s+(.+)$', stripped):
            i += 1
            continue

        # Check for horizontal rule (slide break)
        if re.match(r'^[-*_]{3,}$', stripped):
            if current_slide is not None:
                if current_slide.get('type') == 'title':
                    slides.append(current_slide)
                else:
                    if current_content or current_slide.get('title'):
                        current_slide['content'] = current_content
                        slides.append(current_slide)
                current_content = []
            
            current_slide = {
                "type": "content",
                "title": "",
                "content": []
            }
            i += 1
            continue
        
        # Check for H1 heading (TITLE slide)
        if line.startswith('# ') and not line.startswith('##'):
            if current_slide is not None:
                if current_slide.get('type') == 'title':
                    pass
                else:
                    if current_content:
                        current_slide['content'] = current_content
                        slides.append(current_slide)
                    elif current_slide.get('title'):
                        current_slide['content'] = []
                        slides.append(current_slide)
                current_content = []
            
            title = line[2:].strip()
            current_slide = {
                "type": "title",
                "content": title
            }
            i += 1
            continue
        
        # Check for H2 heading (CONTENT slide)
        if line.startswith('## ') and not line.startswith('###'):
            if current_slide is not None:
                if current_slide.get('type') == 'title':
                    slides.append(current_slide)
                else:
                    if current_content or current_slide.get('title'):
                        current_slide['content'] = current_content
                        slides.append(current_slide)
                current_content = []
            
            title = line[3:].strip()
            current_slide = {
                "type": "content",
                "title": title,
                "content": []
            }
            i += 1
            continue
        
        # Check for H3+ headings (bullet points)
        h3_match = re.match(r'^(#{3,})\s+(.+)$', line)
        if h3_match:
            heading_text = h3_match.group(2).strip()
            if current_slide is None:
                current_slide = {
                    "type": "content",
                    "title": "",
                    "content": []
                }
            current_content.append({
                "type": "bullet",
                "level": len(h3_match.group(1)) - 2,
                "content": heading_text
            })
            i += 1
            continue
        
        if current_slide is None:
            i += 1
            continue

        # Check for math blocks ($$...$$)
        if stripped.startswith('$$'):
            math_block, i = _extract_math_block(lines, i)
            if math_block:
                current_content.append(math_block)
            continue

        # Check for code blocks
        if stripped.startswith('```'):
            code_block, i = _extract_code_block(lines, i)
            if code_block:
                current_content.append(code_block)
            continue
        
        # Check for images
        image_match = re.match(r'!\[([^\]]*)\]\(([^\)]+)\)', line)
        if image_match:
            alt_text = image_match.group(1)
            url = image_match.group(2)
            current_content.append({
                "type": "image",
                "url": url,
                "alt": alt_text
            })
            i += 1
            continue
        
        # Check for links (standalone)
        link_match = re.match(r'^\s*\[([^\]]+)\]\(([^\)]+)\)\s*$', line)
        if link_match:
            link_text = link_match.group(1)
            link_url = link_match.group(2)
            current_content.append({
                "type": "link",
                "text": link_text,
                "url": link_url
            })
            i += 1
            continue
        
        # Check for inline links in text
        if '](' in line and re.search(r'\[([^\]]+)\]\(([^\)]+)\)', line):
            links = re.findall(r'\[([^\]]+)\]\(([^\)]+)\)', line)
            text_without_links = re.sub(r'\[([^\]]+)\]\(([^\)]+)\)', r'\1', line)
            text_without_links = text_without_links.strip()
            if text_without_links:
                text_data = _parse_inline_formatting(text_without_links, footnote_defs)
                text_data["type"] = "text"
                text_data["links"] = [{"text": text, "url": url} for text, url in links]
                current_content.append(text_data)
            else:
                for link_text, link_url in links:
                    current_content.append({
                        "type": "link",
                        "text": link_text,
                        "url": link_url
                    })
            i += 1
            continue

        # Check for blockquotes
        if stripped.startswith('>'):
            blockquote, i = _extract_blockquote(lines, i)
            if blockquote:
                current_content.append(blockquote)
            continue

        # Check for tables
        if '|' in line and re.search(r'\|.*\|', line):
            table, i = _extract_table(lines, i)
            if table:
                current_content.append(table)
            continue
        
        # Check for lists (ordered and unordered) with optional checkboxes
        list_match = re.match(r'^(\s*)([-*+]|\d+\.)\s*(\[[ xX]\])?\s*(.+)$', line)
        if list_match:
            indent = len(list_match.group(1))
            marker = list_match.group(2)
            checkbox_marker = list_match.group(3)
            item_text = list_match.group(4).strip()

            is_ordered = marker.replace('.', '').isdigit()
            level = indent // 2

            # Prepare list item
            list_item = {
                "type": "list_item",
                "ordered": is_ordered,
                "level": level,
                "content": item_text
            }

            # Add checkbox information if present (task list support)
            if checkbox_marker:
                list_item["checkbox"] = True
                list_item["checked"] = checkbox_marker.strip().upper() == '[X]'

            current_content.append(list_item)
            i += 1
            continue
        
        # Regular text with inline formatting
        if stripped and stripped not in ['---', '***', '___']:
            text_data = _parse_inline_formatting(stripped, footnote_defs)
            text_data["type"] = "text"
            current_content.append(text_data)
        
        i += 1
    
    # Finalize last slide
    if current_slide is not None:
        if current_slide.get('type') == 'title':
            slides.append(current_slide)
        else:
            if current_content or current_slide.get('title'):
                current_slide['content'] = current_content
                slides.append(current_slide)
    
    # Post-process to combine consecutive list items
    for slide in slides:
        if slide.get('type') != 'title' and isinstance(slide.get('content'), list):
            slide['content'] = _combine_list_items(slide.get('content', []))
    
    return slides


def _extract_math_block(lines: List[str], start_idx: int) -> tuple:
    """Extract a LaTeX math block ($$...$$) from markdown."""
    line = lines[start_idx]

    # Check if it's a single-line math block
    single_line_match = re.match(r'^\$\$(.+)\$\$$', line.strip())
    if single_line_match:
        return {
            "type": "math",
            "format": "latex",
            "content": single_line_match.group(1).strip(),
            "inline": False
        }, start_idx + 1

    # Multi-line math block
    if line.strip() == '$$':
        math_lines = []
        i = start_idx + 1

        while i < len(lines):
            if lines[i].strip() == '$$':
                return {
                    "type": "math",
                    "format": "latex",
                    "content": '\n'.join(math_lines).strip(),
                    "inline": False
                }, i + 1
            math_lines.append(lines[i])
            i += 1

    return None, start_idx + 1


def _extract_code_block(lines: List[str], start_idx: int) -> tuple:
    """Extract a code block from markdown, with special handling for Mermaid diagrams."""
    line = lines[start_idx]
    language_match = re.match(r'^```(\w+)?', line)
    language = language_match.group(1) if language_match and language_match.group(1) else ""

    code_lines = []
    i = start_idx + 1

    while i < len(lines):
        if lines[i].strip().startswith('```'):
            break
        code_lines.append(lines[i])
        i += 1

    if i < len(lines):
        content = '\n'.join(code_lines).rstrip()

        # Special handling for Mermaid diagrams
        if language.lower() == 'mermaid':
            return {
                "type": "mermaid",
                "language": language,
                "content": content
            }, i + 1
        else:
            return {
                "type": "code",
                "language": language,
                "content": content
            }, i + 1

    return None, start_idx + 1


def _extract_table(lines: List[str], start_idx: int) -> tuple:
    """Extract a table from markdown with alignment support."""
    table_lines = []
    alignment = []
    i = start_idx

    while i < len(lines):
        line = lines[i].strip()
        if '|' not in line or not re.search(r'\|.*\|', line):
            break

        # Check for alignment separator row
        if re.match(r'^\|[\s\-:]+\|', line):
            # Parse alignment from separator (e.g., |:---|:---:|---:|)
            cells = [cell.strip() for cell in line.split('|')[1:-1]]
            for cell in cells:
                if cell.startswith(':') and cell.endswith(':'):
                    alignment.append('center')
                elif cell.endswith(':'):
                    alignment.append('right')
                elif cell.startswith(':'):
                    alignment.append('left')
                else:
                    alignment.append('left')  # default alignment
            i += 1
            continue

        table_lines.append(line)
        i += 1

    if len(table_lines) < 1:
        return None, start_idx + 1

    # Parse headers with alignment information
    header_cells = [cell.strip() for cell in table_lines[0].split('|')[1:-1]]

    # If alignment was detected, create header objects; otherwise use simple strings
    if alignment:
        headers = [
            {
                "text": header_cells[idx],
                "alignment": alignment[idx] if idx < len(alignment) else "left"
            }
            for idx in range(len(header_cells))
        ]
    else:
        headers = header_cells

    # Parse rows
    rows = []
    for table_line in table_lines[1:]:
        cells = [cell.strip() for cell in table_line.split('|')[1:-1]]
        rows.append(cells)

    return {
        "type": "table",
        "headers": headers,
        "rows": rows
    }, i


def _extract_blockquote(lines: List[str], start_idx: int) -> tuple:
    """Extract a blockquote block from markdown."""
    line = lines[start_idx]
    quote_match = re.match(r'^(>+)\s*(.*)$', line)

    if not quote_match:
        return None, start_idx + 1

    level = len(quote_match.group(1))
    quote_lines = []
    i = start_idx

    while i < len(lines):
        current_line = lines[i]
        if not current_line.strip().startswith('>'):
            break

        # Remove leading > markers and optional space
        cleaned = re.sub(r'^>+\s?', '', current_line)
        quote_lines.append(cleaned)
        i += 1

    return {
        "type": "blockquote",
        "level": level,
        "content": '\n'.join(quote_lines).strip()
    }, i


def _extract_footnote_definitions(lines: List[str]) -> Dict[str, str]:
    """
    Extract all footnote definitions from the markdown.

    Returns a dict mapping footnote IDs to their content.
    """
    footnotes = {}

    for line in lines:
        # Match footnote definitions: [^id]: content
        footnote_match = re.match(r'^\[\^([a-zA-Z0-9_-]+)\]:\s+(.+)$', line.strip())
        if footnote_match:
            footnote_id = footnote_match.group(1)
            footnote_content = footnote_match.group(2)
            footnotes[footnote_id] = footnote_content

    return footnotes


def _parse_inline_formatting(text: str, footnote_defs: Dict[str, str] = None) -> Dict[str, Any]:
    """
    Parse inline text formatting (strikethrough, superscript, subscript, emoji, inline math, footnotes).

    Args:
        text: The text to parse
        footnote_defs: Optional dict of footnote definitions {id: content}

    Returns a dict with the text and formatting metadata.
    """
    formatting = []
    emojis = []
    math_expressions = []
    footnotes = []

    if footnote_defs is None:
        footnote_defs = {}

    # Find inline math ($...$) - must not be $$
    for match in re.finditer(r'(?<!\$)\$([^\$\n]+)\$(?!\$)', text):
        math_expressions.append({
            "type": "math",
            "format": "latex",
            "content": match.group(1),
            "inline": True,
            "start": match.start(),
            "end": match.end()
        })

    # Find strikethrough (~~text~~)
    for match in re.finditer(r'~~([^~]+)~~', text):
        formatting.append({
            "type": "strikethrough",
            "text": match.group(1),
            "start": match.start(),
            "end": match.end()
        })

    # Find superscript (^text^)
    for match in re.finditer(r'\^([^\s^]+)\^', text):
        formatting.append({
            "type": "superscript",
            "text": match.group(1),
            "start": match.start(),
            "end": match.end()
        })

    # Find subscript (~text~) - but avoid matching strikethrough
    for match in re.finditer(r'(?<!~)~([^\s~]+)~(?!~)', text):
        formatting.append({
            "type": "subscript",
            "text": match.group(1),
            "start": match.start(),
            "end": match.end()
        })

    # Find named emojis (:emoji_name:)
    for match in re.finditer(r':([a-z0-9_+-]+):', text):
        emojis.append({
            "name": match.group(1),
            "position": match.start()
        })

    # Find footnote references ([^id])
    for match in re.finditer(r'\[\^([a-zA-Z0-9_-]+)\]', text):
        footnote_id = match.group(1)
        footnote_data = {
            "id": footnote_id,
            "position": match.start()
        }
        # Add content if definition exists
        if footnote_id in footnote_defs:
            footnote_data["content"] = footnote_defs[footnote_id]
        footnotes.append(footnote_data)

    result = {"content": text}

    if math_expressions:
        result["math"] = math_expressions
    if formatting:
        result["formatting"] = formatting
    if emojis:
        result["emojis"] = emojis
    if footnotes:
        result["footnotes"] = footnotes

    return result


def _combine_list_items(content: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Combine consecutive list items into a single list structure."""
    if not content:
        return content
    
    combined = []
    current_list = None
    
    for item in content:
        if item['type'] == 'list_item':
            if current_list is None:
                current_list = {
                    "type": "list",
                    "ordered": item['ordered'],
                    "items": []
                }
            
            if current_list['ordered'] == item['ordered']:
                list_item_data = {
                    "level": item['level'],
                    "content": item['content']
                }
                # Preserve checkbox fields if present
                if 'checkbox' in item:
                    list_item_data['checkbox'] = item['checkbox']
                    list_item_data['checked'] = item['checked']
                current_list['items'].append(list_item_data)
            else:
                combined.append(current_list)
                new_item_data = {
                    "level": item['level'],
                    "content": item['content']
                }
                # Preserve checkbox fields if present
                if 'checkbox' in item:
                    new_item_data['checkbox'] = item['checkbox']
                    new_item_data['checked'] = item['checked']
                current_list = {
                    "type": "list",
                    "ordered": item['ordered'],
                    "items": [new_item_data]
                }
        else:
            if current_list is not None:
                combined.append(current_list)
                current_list = None
            combined.append(item)
    
    if current_list is not None:
        combined.append(current_list)
    
    return combined


def format_to_powerpoint_json(slides: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Format parsed slides into structured JSON for PowerPoint presentation.
    
    Args:
        slides: List of slide dictionaries from parser
        
    Returns:
        Dictionary with metadata and slides array
    """
    return {
        "metadata": {
            "total_slides": len(slides),
            "version": "1.0"
        },
        "slides": slides
    }

