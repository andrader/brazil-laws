from markdownify import markdownify as md
import re

def convert_html_to_markdown(html_content):
    """
    Converts the Senate's HTML to a clean Markdown format.
    """
    # Configure markdownify to handle strikethrough (revoked text)
    # The Senate uses <strike> or <s> or a specific class for revoked text.
    
    markdown = md(html_content, heading_style="ATX", strip=['script', 'style', 'img'])
    
    # Cleanup repetitive links and noise
    lines = markdown.split('\n')
    cleaned_lines = []
    
    for line in lines:
        # Remove "Proposições em tramitação" noise
        if "Proposições em tramitação" in line:
            continue
        # Remove empty lines with just whitespace
        if line.strip() == "" and len(line) > 0:
            cleaned_lines.append("")
        else:
            cleaned_lines.append(line)
            
    markdown = '\n'.join(cleaned_lines)
    
    # Remove multiple consecutive blank lines
    markdown = re.sub(r'\n{3,}', '\n\n', markdown)
    
    return markdown

if __name__ == "__main__":
    import os
    if os.path.exists("constitution_1990.html"):
        with open("constitution_1990.html", "r", encoding="utf-8") as f:
            html = f.read()
        md_content = convert_html_to_markdown(html)
        with open("constitution_1990.md", "w", encoding="utf-8") as f:
            f.write(md_content)
        print("Converted to constitution_1990.md")
