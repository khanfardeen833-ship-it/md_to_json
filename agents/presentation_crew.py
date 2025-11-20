"""
CrewAI-based Presentation Generator.
Implements multi-agent collaboration for intelligent presentation creation.
"""

import os
import json
import re
from typing import Dict, List, Any, Optional
from datetime import datetime
from pathlib import Path

from crewai import Agent, Task, Crew, Process
from crewai.tools import BaseTool
from pydantic import Field


# Custom CrewAI Tools

class WebSearchTool(BaseTool):
    """Tool for performing real-time web searches using OpenRouter API."""

    name: str = "web_search"
    description: str = """
    Search the web for current information on any topic.
    Input: A search query string
    Output: Formatted text with findings, statistics, and source URLs
    Use this to gather latest statistics, market data, trends, and research.
    IMPORTANT: The output includes real URLs that MUST be used in citations.
    """

    def _run(self, query: str) -> str:
        """Execute web search using OpenRouter's web grounding."""
        import requests

        api_key = os.getenv('OPENROUTER_API_KEY')
        if not api_key:
            return "ERROR: API key not configured. No data found."

        base_model = os.getenv('OPENROUTER_MODEL', 'openai/gpt-4o-mini')
        model = f"{base_model}:online"

        current_year = datetime.now().year

        prompt = f"""Search the web for current information about: "{query}"

Based on your web search results, provide 3 key findings with REAL data.
Focus on the most recent and relevant information from {current_year}.

FORMAT YOUR RESPONSE EXACTLY LIKE THIS:
---
FINDING 1:
- Title: [Brief title]
- Data: [Specific statistics, numbers, percentages]
- Source URL: [The actual https:// URL where this was found]
- Year: [Publication year]

FINDING 2:
- Title: [Brief title]
- Data: [Specific statistics, numbers, percentages]
- Source URL: [The actual https:// URL where this was found]
- Year: [Publication year]

FINDING 3:
- Title: [Brief title]
- Data: [Specific statistics, numbers, percentages]
- Source URL: [The actual https:// URL where this was found]
- Year: [Publication year]
---

CRITICAL: Include the EXACT URLs from your search results. Real URLs only (e.g., https://www.iea.org/..., https://www.statista.com/..., etc.)
Do NOT use placeholder URLs. If you cannot find a real URL, state "URL not available"."""

        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3,
            "max_tokens": 2000,
            "plugins": [{"id": "web", "max_results": 5}]
        }

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        try:
            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=30
            )

            if response.status_code == 200:
                result = response.json()
                content = result['choices'][0]['message']['content'].strip()
                return content
            else:
                return f"ERROR: API returned status {response.status_code}. No data found for: {query}"
        except Exception as e:
            return f"ERROR: Search failed - {str(e)}. No data found for: {query}"


class ClassificationTool(BaseTool):
    """Tool for classifying presentation type."""

    name: str = "classify_presentation"
    description: str = """
    Classify the type of presentation based on user request.
    Input: User's presentation request/prompt
    Output: JSON with type, style, topics, and suggested structure
    """

    def _run(self, prompt: str) -> str:
        """Classify presentation type."""
        from agents.classifier_agent import PresentationClassifier
        classifier = PresentationClassifier()
        result = classifier.classify(prompt)
        return json.dumps(result, indent=2)


class MarkdownParserTool(BaseTool):
    """Tool for parsing markdown to PowerPoint JSON."""

    name: str = "parse_markdown"
    description: str = """
    Convert Markdown content to PowerPoint JSON format.
    Input: Markdown text
    Output: JSON structure ready for PowerPoint generation
    """

    def _run(self, markdown_content: str) -> str:
        """Parse markdown to slides."""
        from tools.markdown_tools import parse_markdown_to_slides, format_to_powerpoint_json
        slides = parse_markdown_to_slides(markdown_content)
        ppt_json = format_to_powerpoint_json(slides)
        return json.dumps(ppt_json, indent=2)


class PresentationCrew:
    """
    CrewAI-based presentation generation system.
    Uses multiple specialized agents working together.
    """

    def __init__(self):
        """Initialize the crew with agents and tools."""
        self.api_key = os.getenv('OPENROUTER_API_KEY')
        self.model = os.getenv('OPENROUTER_MODEL', 'openai/gpt-4o-mini')

        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY environment variable is required")

        # Set up environment for CrewAI
        os.environ['OPENAI_API_KEY'] = self.api_key
        os.environ['OPENAI_API_BASE'] = 'https://openrouter.ai/api/v1'

        # Initialize tools
        self.web_search_tool = WebSearchTool()
        self.classification_tool = ClassificationTool()
        self.markdown_parser_tool = MarkdownParserTool()

        # Create agents
        self._create_agents()

    def _create_agents(self):
        """Create specialized agents for the crew."""

        # Configure LLM for OpenRouter using LiteLLM format
        from crewai import LLM

        # Create LLM instance with OpenRouter configuration
        llm = LLM(
            model=f"openrouter/{self.model}",
            api_key=self.api_key,
            base_url="https://openrouter.ai/api/v1"
        )

        # Research Agent - Gathers information from web
        self.research_agent = Agent(
            role='Research Specialist',
            goal='Gather comprehensive, current research data for presentations using web searches',
            backstory="""You are an expert research analyst with access to real-time web data.
            You excel at finding the latest statistics, market trends, industry reports, and
            factual information. You always cite your sources and focus on data from the
            current year. You use the web_search tool to find real, verifiable information.""",
            tools=[self.web_search_tool],
            verbose=True,
            allow_delegation=False,
            llm=llm
        )

        # Content Writer Agent - Creates presentation content
        self.content_writer_agent = Agent(
            role='Presentation Content Writer',
            goal='Create compelling, well-structured presentation content based on research',
            backstory="""You are a professional presentation designer and content writer.
            You excel at transforming research data into clear, engaging presentation slides.
            You follow specific structures based on presentation type (pitch deck, report,
            marketing campaign, etc.) and always include specific data points, statistics,
            and actionable information. You format content in Markdown with proper hierarchy.""",
            tools=[],
            verbose=True,
            allow_delegation=False,
            llm=llm
        )

        # Formatter Agent - Converts to PowerPoint format
        self.formatter_agent = Agent(
            role='PowerPoint Formatting Specialist',
            goal='Convert markdown content into properly structured PowerPoint JSON',
            backstory="""You are a specialist in document formatting and structure.
            You take markdown content and convert it into a clean JSON structure suitable
            for PowerPoint generation. You ensure proper slide organization, metadata,
            and formatting rules are followed.""",
            tools=[self.markdown_parser_tool],
            verbose=True,
            allow_delegation=False,
            llm=llm
        )

    def generate_presentation(
        self,
        user_prompt: str,
        save_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate a complete presentation using multi-agent collaboration.

        Args:
            user_prompt: User's presentation request
            save_path: Optional path to save the output

        Returns:
            Dictionary containing the generated presentation and metadata
        """
        print("\n" + "=" * 70)
        print("CREWAI PRESENTATION GENERATOR")
        print("=" * 70)
        print(f"\nUser Request: {user_prompt}")

        # Step 1: Classify the presentation type
        print("\n[Step 1] Classifying presentation type...")
        from agents.classifier_agent import PresentationClassifier
        classifier = PresentationClassifier()
        classification = classifier.classify(user_prompt)

        print(f"  Type: {classification['type'].upper()}")
        print(f"  Style: {classification['style']}")
        print(f"  Topics: {', '.join(classification['topics'][:5])}")

        # Generate research queries
        queries = classifier.generate_research_queries(classification)
        print(f"\n  Research queries generated: {len(queries)}")
        for i, q in enumerate(queries, 1):
            print(f"    {i}. {q}")

        # Step 2: Create tasks for the crew
        print("\n[Step 2] Creating agent tasks...")

        # Task 1: Research
        research_task = Task(
            description=f"""
            Conduct comprehensive web research for a {classification['type']} presentation.

            User Request: "{user_prompt}"

            Research Queries to Execute:
            {chr(10).join(f'- {q}' for q in queries)}

            For EACH query, use the web_search tool to find current data.

            CRITICAL REQUIREMENTS:
            1. Execute web_search for EACH query listed above
            2. Record EXACT statistics, numbers, and percentages found
            3. Include the SOURCE URL for every piece of data
            4. Note the publication date/year for each statistic

            FORMAT YOUR OUTPUT AS:
            ```
            ## Research Findings

            ### [Topic 1]
            - **Statistic**: [Exact number/percentage]
            - **Source**: [URL]
            - **Year**: [Publication year]

            ### [Topic 2]
            ...
            ```

            DO NOT make up or estimate any numbers. Only report what you find from web searches.
            If a search returns no results, note "No data found" for that query.
            """,
            expected_output="A structured research report with EXACT statistics, percentages, and market data from web searches. Each data point MUST include its source URL and year. Format as markdown with clear sections.",
            agent=self.research_agent
        )

        # Task 2: Content Writing
        content_task = Task(
            description=f"""
            Create presentation content based on the research provided.

            User Request: "{user_prompt}"
            Presentation Type: {classification['type'].upper()}
            Style: {classification['style']}

            CRITICAL: You MUST use ONLY the data from the research provided. DO NOT invent statistics or make up numbers.

            STRUCTURE REQUIREMENTS based on {classification['type'].upper()}:
            {self._get_structure_instructions(classification['type'], user_prompt)}

            DATA USAGE RULES:
            1. Use EXACT numbers from research (e.g., "$34.97 billion", "29.1% CAGR")
            2. Include source citations in format: [Source: URL]
            3. ONLY use REAL URLs from the research (e.g., iea.org, statista.com, .gov, .edu domains)
            4. NEVER use placeholder URLs like "actual-source-url.com" or "example.com"
            5. If research doesn't have data for a section, write "Data to be gathered" instead of making up numbers
            6. Every statistic MUST come from the research report with its actual source URL

            FORMATTING RULES:
            - Use # for main title only
            - Use ## for slide sections (8-12 slides)
            - Use ### for subsections
            - Include bullet points with specific data from research
            - Add [Source: URL] after key statistics
            - Use --- between major sections

            EXAMPLE OF CORRECT FORMAT (use REAL URLs from research, not this example):
            ## Market Opportunity
            - Global AI in Healthcare market: $34.97 billion (2024)
            - Expected to reach $347.21 billion by 2033
            - CAGR: 29.1% [Source: https://www.marketsandmarkets.com/Market-Reports/...]

            Output ONLY the Markdown content with embedded source citations.
            """,
            expected_output="Complete presentation content in Markdown format with EXACT statistics from research, source URLs cited inline, and proper slide structure. Every number must have a source citation.",
            agent=self.content_writer_agent,
            context=[research_task]
        )

        # Task 3: Formatting
        formatting_task = Task(
            description="""
            Convert the markdown presentation content to PowerPoint JSON format.

            Use the parse_markdown tool to convert the markdown content into a
            properly structured JSON format suitable for PowerPoint generation.

            Ensure:
            - All slides are properly formatted
            - Metadata is included
            - The structure follows PowerPoint conventions
            """,
            expected_output="A valid JSON structure containing all slides with proper metadata, ready for PowerPoint generation.",
            agent=self.formatter_agent,
            context=[content_task]
        )

        # Step 3: Create and run the crew
        print("\n[Step 3] Assembling and running CrewAI crew...")

        crew = Crew(
            agents=[self.research_agent, self.content_writer_agent, self.formatter_agent],
            tasks=[research_task, content_task, formatting_task],
            process=Process.sequential,
            verbose=True
        )

        # Execute the crew
        print("\n" + "-" * 70)
        print("CREW EXECUTION STARTED")
        print("-" * 70)

        result = crew.kickoff()

        print("\n" + "-" * 70)
        print("CREW EXECUTION COMPLETED")
        print("-" * 70)

        # Process results
        final_output = {
            'user_prompt': user_prompt,
            'classification': classification,
            'crew_result': str(result),
            'presentation_json': None
        }

        # Try to extract JSON from result
        try:
            result_str = str(result)
            # Find JSON in the result
            if '{' in result_str and '}' in result_str:
                # Extract JSON portion
                start = result_str.find('{')
                end = result_str.rfind('}') + 1
                json_str = result_str[start:end]
                final_output['presentation_json'] = json.loads(json_str)
        except:
            # If parsing fails, try to use markdown parser directly
            try:
                from tools.markdown_tools import parse_markdown_to_slides, format_to_powerpoint_json
                slides = parse_markdown_to_slides(str(result))
                final_output['presentation_json'] = format_to_powerpoint_json(slides)
            except:
                pass

        # Extract and add sources/references to the JSON output
        if final_output['presentation_json']:
            sources = self._extract_sources_from_result(str(result))
            if sources:
                final_output['presentation_json']['sources'] = sources

            # Add research metadata
            final_output['presentation_json']['metadata']['research_queries'] = queries
            final_output['presentation_json']['metadata']['generated_at'] = datetime.now().isoformat()
            final_output['presentation_json']['metadata']['presentation_type'] = classification['type']

        # Save if path provided
        if save_path and final_output['presentation_json']:
            save_path = Path(save_path)
            save_path.parent.mkdir(parents=True, exist_ok=True)

            with open(save_path, 'w', encoding='utf-8') as f:
                json.dump(final_output['presentation_json'], f, indent=2)

            print(f"\n[+] Saved to: {save_path}")

        print("\n" + "=" * 70)
        print("PRESENTATION GENERATION COMPLETE")
        print("=" * 70)

        return final_output

    def _extract_sources_from_result(self, result_text: str) -> List[Dict[str, str]]:
        """Extract source URLs and citations from the crew result."""
        sources = []
        seen_urls = set()

        # Pattern to match URLs
        url_pattern = r'https?://[^\s\]\)\"\'<>]+'

        # Placeholder/fake URL patterns to filter out
        fake_patterns = [
            'example.com', 'example.org', 'example.net',
            'actual-source', 'actual_source', 'placeholder',
            'your-source', 'source-url', 'exampleenergyreport',
            'sampledata', 'test.com', 'demo.com'
        ]

        # Find all URLs in the result
        urls = re.findall(url_pattern, result_text)

        for url in urls:
            # Clean up URL (remove trailing punctuation)
            url = url.rstrip('.,;:')

            # Skip if already seen
            if url in seen_urls:
                continue

            # Skip if it matches any fake pattern
            is_fake = any(pattern in url.lower() for pattern in fake_patterns)
            if is_fake:
                continue

            seen_urls.add(url)
            # Try to extract context around the URL
            context = self._get_url_context(result_text, url)
            sources.append({
                'url': url,
                'context': context
            })

        return sources

    def _get_url_context(self, text: str, url: str) -> str:
        """Get the context/description around a URL."""
        # Find the URL in text and get surrounding text
        idx = text.find(url)
        if idx == -1:
            return "Reference source"

        # Get text before URL (up to 200 chars or newline)
        start = max(0, idx - 200)
        before_text = text[start:idx]
        # Find last newline or start
        last_newline = before_text.rfind('\n')
        if last_newline != -1:
            before_text = before_text[last_newline + 1:].strip()
        else:
            before_text = before_text.strip()

        # Clean up and return
        if len(before_text) > 100:
            before_text = before_text[-100:]
        return before_text if before_text else "Research data source"

    def _get_structure_instructions(self, ptype: str, prompt: str) -> str:
        """Get structure instructions for different presentation types."""
        structures = {
            'business': """
            For PITCH DECK (if mentions funding/investor/pitch):
            1. Problem, 2. Solution, 3. Market Opportunity, 4. Business Model,
            5. Traction, 6. Competition, 7. Team, 8. Financials, 9. The Ask, 10. Vision

            For STRATEGIC PLAN:
            1. Executive Summary, 2. Current State, 3. Vision & Goals,
            4. Strategic Initiatives, 5. Timeline, 6. Risks, 7. Success Metrics
            """,
            'marketing': """
            1. Campaign Overview (objectives, timeline)
            2. Target Audience (demographics, personas)
            3. Campaign Strategy
            4. Channel Mix (with budget allocation)
            5. Creative Concept
            6. Content Calendar
            7. Budget Breakdown
            8. KPIs & Success Metrics
            9. Risk Mitigation
            10. Next Steps
            """,
            'sales': """
            1. Executive Summary
            2. Revenue Performance (with tables)
            3. Sales by Region/Product
            4. Key Metrics Dashboard
            5. Top Performers
            6. Pipeline Analysis
            7. Challenges & Risks
            8. Opportunities
            9. Action Items
            10. Forecast
            """,
            'technical': """
            1. Overview
            2. Architecture
            3. Technology Stack
            4. Implementation Details
            5. Data Flow
            6. Security
            7. Performance Metrics
            8. Testing Strategy
            9. Deployment Plan
            10. Monitoring
            """,
            'education': """
            1. Learning Objectives
            2. Prerequisites
            3. Introduction
            4. Core Concepts
            5. Step-by-Step Tutorial
            6. Examples
            7. Common Mistakes
            8. Practice Exercises
            9. Advanced Topics
            10. Resources
            """,
            'research': """
            1. Executive Summary - Key findings overview
            2. Market Size & Growth - Current market value, projected growth, CAGR
            3. Key Statistics - Important data points with sources
            4. Market Segmentation - Breakdown by region/type/segment
            5. Growth Drivers - Factors driving market growth
            6. Key Players - Major companies and market share
            7. Trends & Insights - Current and emerging trends
            8. Challenges & Barriers - Market obstacles
            9. Regional Analysis - Geographic distribution
            10. Future Outlook - Forecasts and predictions
            11. References - All sources cited

            CRITICAL: Use ONLY statistics from research. Include [Source: URL] for every data point.
            """
        }
        return structures.get(ptype, structures['business'])


# CLI interface
if __name__ == '__main__':
    import sys

    if len(sys.argv) < 2:
        print("Usage: python presentation_crew.py \"Your presentation request\"")
        print("\nExample:")
        print('  python presentation_crew.py "AI trends in healthcare 2025"')
        sys.exit(1)

    prompt = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else "outputs/crew_presentation.json"

    # Create and run crew
    crew = PresentationCrew()
    result = crew.generate_presentation(prompt, output_path)

    if result['presentation_json']:
        print(f"\nGenerated {result['presentation_json']['metadata']['total_slides']} slides")
    else:
        print("\nNote: Could not extract structured JSON from crew output")
        print("Raw result saved for inspection")
