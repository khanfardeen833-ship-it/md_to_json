# AI-Powered Presentation Generator

An intelligent multi-agent system that automatically generates PowerPoint presentations from simple text prompts. Uses AI to classify presentation type, research content, and create professional slides.

## Features

### Intelligent Generation
- **Smart Classification**: Automatically detects presentation type (business, marketing, education, technical, etc.)
- **Web Research**: Gathers relevant information from the web and PDFs
- **Auto-Outline**: Generates type-specific outlines with 8+ presentation templates
- **Content Creation**: AI-powered or template-based content generation
- **PowerPoint Output**: Creates actual .pptx files you can open in PowerPoint

### Advanced Markdown Support
- **Task Lists**: Checkboxes for to-do items
- **Tables**: With alignment support (left, center, right)
- **Blockquotes**: Multi-level quote formatting
- **Code Blocks**: Syntax highlighting for multiple languages
- **Math Equations**: LaTeX support for formulas
- **Mermaid Diagrams**: Flowcharts, sequence diagrams, and more
- **Emojis**: Unicode emoji support
- **Footnotes**: Reference notes and citations

### Multi-Agent Architecture (CrewAI)
- **CrewAI Framework**: Orchestrated agent collaboration
- **Research Agent**: Real-time web search with OpenRouter API
- **Content Writer Agent**: Creates structured presentation content
- **PowerPoint Formatter Agent**: Converts to PowerPoint JSON
- **Classifier Agent**: Analyzes prompts and determines presentation type
- **Content Generator**: Generates detailed content (AI or template-based)
- **PPTX Generator**: Creates actual PowerPoint files

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

This installs:
- CrewAI (multi-agent framework)
- python-pptx (PowerPoint generation)
- PyPDF2/pdfplumber (PDF parsing)
- Markdown libraries
- And more...

### 2. Generate Your First Presentation

```bash
# Windows - Use the batch file
generate_ppt.bat "Create a marketing presentation for AI product" -o presentation.pptx --no-llm

# Linux/Mac - Set encoding first
python generate_presentation.py "Create a marketing presentation for AI product" -o presentation.pptx --no-llm
```

### 3. Open in PowerPoint

Simply open `presentation.pptx` in Microsoft PowerPoint, Google Slides, or any PowerPoint-compatible software!

## Two Generation Modes

### 1. Template-Based (Fast, No API Key) - RECOMMENDED

```bash
generate_ppt.bat "Your presentation idea" -o output.pptx --no-llm
```

- No API key required
- Instant generation
- Uses smart templates
- Perfect for quick drafts

### 2. AI-Powered (Intelligent, Requires API Key)

Create a `.env` file:
```
OPENROUTER_API_KEY=your_api_key_here
OPENROUTER_MODEL=openai/gpt-4o-mini
```

Then generate:
```bash
generate_ppt.bat "Your presentation idea" -o output.pptx
```

- Uses AI for intelligent content
- More creative and detailed
- Requires OpenRouter API key

## Usage Examples

### 1. Business Presentation

```bash
generate_ppt.bat "Q4 financial results for investors" -o q4_results.pptx --no-llm
```

**Generates 8 slides:**
- Executive Summary
- Problem Statement
- Our Solution
- Market Analysis
- Business Model
- Financial Projections
- Team & Execution
- Call to Action

### 2. Marketing Campaign

```bash
generate_ppt.bat "Product launch for new AI email tool targeting SMBs" -o launch.pptx --no-llm
```

**Generates 8 slides:**
- The Hook
- The Problem
- Introducing Our Solution
- Key Features
- Benefits & Value
- Social Proof
- How It Works
- Call to Action

### 3. Educational Course

```bash
generate_ppt.bat "Python programming for beginners" -o python_course.pptx --no-llm
```

**Generates 8 slides:**
- Course Introduction
- Learning Objectives
- Module 1: Fundamentals
- Practical Examples
- Hands-on Exercise
- Advanced Topics
- Summary & Review
- Resources & Next Steps

### 4. Technical Architecture

```bash
generate_ppt.bat "Microservices architecture overview" -o architecture.pptx --no-llm
```

### 5. With PDF Research

```bash
generate_ppt.bat "Product presentation" -o output.pptx --pdf whitepaper.pdf --pdf case_study.pdf --no-llm
```

### 6. Interactive Mode

```bash
generate_ppt.bat --interactive
```

This will guide you through:
- Entering your prompt
- Selecting presentation type
- Adding PDFs
- Choosing output format

## Programmatic Usage

```python
from agents.presentation_crew import PresentationCrew

# Initialize CrewAI crew
crew = PresentationCrew()

# Generate presentation with research agents
result = crew.generate_presentation(
    "AI trends in healthcare 2025",
    "healthcare_presentation.json"
)

# Result includes real web-sourced data with citations
print(f"Generated {result['presentation_json']['metadata']['total_slides']} slides")
print(f"Sources: {result['presentation_json']['sources']}")
```

### CLI Usage

```bash
# Direct module execution
python -m agents.presentation_crew "Your presentation topic" output.json
```

## Presentation Types

The system automatically detects and generates appropriate content for:

1. **Business** - Corporate presentations, investor pitches, business plans
2. **Education** - Courses, lectures, tutorials
3. **Marketing** - Product launches, campaigns, brand presentations
4. **Technical** - Architecture, documentation, technical reviews
5. **Sales** - Sales pitches, proposals, demos
6. **Research** - Research findings, data analysis, scientific
7. **Training** - Employee training, workshops, skill development
8. **Report** - Status reports, quarterly reviews, analytics

Each type has a custom template with appropriate slide structure.

## Output Formats

### PowerPoint (.pptx) - RECOMMENDED
```bash
generate_ppt.bat "Your idea" -o output.pptx --no-llm
```
- Actual PowerPoint file
- Opens in PowerPoint/Google Slides
- Fully editable
- Ready to present

### JSON Format
```bash
generate_ppt.bat "Your idea" -o output.json --no-llm
```
- Structured data
- Version control friendly
- Can be re-converted to PPTX later

### Markdown Format
```bash
generate_ppt.bat "Your idea" -o output.md --no-llm
```
- Human-readable
- Easy to manually edit
- Can be converted to JSON/PPTX later

## Command Options

```bash
generate_ppt.bat "YOUR PROMPT" -o OUTPUT.pptx [OPTIONS]
```

### Options

| Option | Description |
|--------|-------------|
| `-o, --output` | Output file (.pptx, .json, or .md) |
| `--no-llm` | Use template-based generation (fast, no API) |
| `--pdf FILE` | Add PDF for research (can use multiple times) |
| `--save-steps` | Save intermediate files for review/editing |
| `--type TYPE` | Force presentation type (business, marketing, etc.) |
| `--interactive` | Interactive mode with guided prompts |

## Advanced Features

### Save Intermediate Steps

```bash
generate_ppt.bat "Your idea" -o output.pptx --save-steps --no-llm
```

Creates:
- `01_classification.json` - Classification results
- `02_research.md` - Research summary
- `03_outline.md` - Generated outline
- `04_content.md` - Final content (you can edit this!)

### Edit and Regenerate

1. Generate with `--save-steps`
2. Edit `04_content.md` manually
3. Regenerate using the orchestrator

## Project Structure

```
md_to_jira_agent/
├── agents/
│   ├── presentation_crew.py          # CrewAI multi-agent system (main)
│   ├── classifier_agent.py           # Presentation type classifier
│   └── __init__.py
├── tools/
│   ├── markdown_tools.py             # Markdown to JSON parser
│   └── __init__.py
├── outputs/                          # Generated presentations
├── config.json                       # Configuration file
├── sample_input.md                   # Sample input template
└── requirements.txt                  # Dependencies
```

## Documentation

See `README.md` for complete documentation.

## Markdown Parsing Rules

When converting existing Markdown files:

1. **Slide Detection**:
   - H1 (#) = TITLE slide
   - H2 (##) = CONTENT slide
   - H3 (###) and below = bullet points
   - Horizontal rules (---) = slide break

2. **Content Extraction**:
   - Task lists with checkboxes
   - Tables with alignment
   - Code blocks with syntax highlighting
   - Math equations (LaTeX)
   - Mermaid diagrams
   - Blockquotes
   - Images with alt text
   - Lists (ordered/unordered)
   - Emojis and footnotes

## Troubleshooting

### Unicode Encoding Error (Windows)

**Problem:**
```
UnicodeEncodeError: 'charmap' codec can't encode character
```

**Solution:**
```bash
# Use the batch file (handles encoding automatically)
generate_ppt.bat "Your prompt" -o output.pptx --no-llm
```

### python-pptx Not Installed

**Problem:**
```
python-pptx is required
```

**Solution:**
```bash
pip install python-pptx
```

### Empty Slides

Generate with `--save-steps` and check `04_content.md`:
```bash
generate_ppt.bat "Your idea" -o output.pptx --save-steps --no-llm
```

## Tips for Best Results

1. **Be Specific**: Include target audience, objectives, and key topics in your prompt
2. **Use PDFs**: Add relevant PDFs with `--pdf` for domain-specific content
3. **Save Steps**: Use `--save-steps` to review and edit intermediate files
4. **Start with Templates**: Use `--no-llm` first (faster), then try AI mode later

## Contributing

Contributions welcome! To add new presentation types:

1. Add type to `PRESENTATION_TYPES` in `agents/classifier_agent.py`
2. Add structure instructions in `agents/presentation_crew.py` (`_get_structure_instructions`)
3. Add content templates in `agents/content_generator.py` (`_get_type_specific_instructions`)
4. Test with various prompts
5. Submit PR

