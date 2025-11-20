"""
Presentation Type Classifier Agent.
Analyzes user prompts to determine presentation type and extract key information.
"""

from typing import Dict, List, Any
import re
from datetime import datetime


class PresentationClassifier:
    """
    Classifies presentation type based on user prompt.

    Categories:
    - Business: Corporate presentations, business plans, investor pitches
    - Education: Lectures, courses, tutorials, academic
    - Marketing: Product launches, campaigns, brand presentations
    - Technical: Architecture, documentation, technical reviews
    - Sales: Sales pitches, proposals, demonstrations
    - Research: Research findings, data analysis, scientific
    - Training: Employee training, workshops, skill development
    - Report: Status reports, quarterly reviews, analytics
    """

    PRESENTATION_TYPES = {
        'business': {
            'keywords': ['business', 'corporate', 'company', 'investor', 'pitch', 'strategy',
                        'executive', 'board', 'stakeholder', 'enterprise', 'quarterly'],
            'structure': ['executive_summary', 'problem', 'solution', 'market', 'financials', 'team', 'conclusion'],
            'style': 'professional',
            'focus': 'metrics and business value'
        },
        'education': {
            'keywords': ['education', 'learning', 'course', 'lecture', 'tutorial', 'teach',
                        'student', 'lesson', 'academic', 'classroom', 'university'],
            'structure': ['introduction', 'objectives', 'content', 'examples', 'practice', 'summary', 'resources'],
            'style': 'instructional',
            'focus': 'clear explanations and examples'
        },
        'marketing': {
            'keywords': ['marketing', 'product', 'launch', 'campaign', 'brand', 'customer',
                        'audience', 'promotion', 'market', 'consumer', 'advertising'],
            'structure': ['hook', 'problem', 'solution', 'features', 'benefits', 'testimonials', 'cta'],
            'style': 'engaging',
            'focus': 'emotional appeal and benefits'
        },
        'technical': {
            'keywords': ['technical', 'architecture', 'system', 'engineering', 'code', 'api',
                        'infrastructure', 'design', 'implementation', 'developer', 'software'],
            'structure': ['overview', 'architecture', 'components', 'technical_details', 'demo', 'qa'],
            'style': 'detailed',
            'focus': 'technical accuracy and depth'
        },
        'sales': {
            'keywords': ['sales', 'proposal', 'demo', 'client', 'prospect', 'deal', 'offer',
                        'pricing', 'roi', 'value proposition', 'contract'],
            'structure': ['introduction', 'needs', 'solution', 'demo', 'pricing', 'roi', 'next_steps'],
            'style': 'persuasive',
            'focus': 'value and ROI'
        },
        'research': {
            'keywords': ['research', 'study', 'analysis', 'findings', 'data', 'experiment',
                        'hypothesis', 'methodology', 'results', 'conclusion', 'scientific',
                        'market analysis', 'industry analysis', 'trend analysis', 'competitive analysis'],
            'structure': ['abstract', 'introduction', 'methodology', 'results', 'discussion', 'conclusion', 'references'],
            'style': 'academic',
            'focus': 'data and evidence'
        },
        'training': {
            'keywords': ['training', 'workshop', 'onboarding', 'skills', 'development', 'practice',
                        'exercise', 'hands-on', 'certification', 'learning path'],
            'structure': ['objectives', 'prerequisites', 'modules', 'exercises', 'assessment', 'resources'],
            'style': 'interactive',
            'focus': 'practical application'
        },
        'report': {
            'keywords': ['report', 'status', 'update', 'progress', 'metrics', 'kpi', 'analytics',
                        'dashboard', 'performance', 'review', 'summary'],
            'structure': ['overview', 'key_metrics', 'progress', 'challenges', 'achievements', 'next_steps'],
            'style': 'factual',
            'focus': 'data and metrics'
        }
    }

    def classify(self, prompt: str) -> Dict[str, Any]:
        """
        Classify the presentation type based on the user prompt.

        Args:
            prompt: User's presentation request

        Returns:
            Dictionary with classification results
        """
        prompt_lower = prompt.lower()

        # Score each presentation type
        scores = {}
        for ptype, config in self.PRESENTATION_TYPES.items():
            score = 0
            matched_keywords = []

            for keyword in config['keywords']:
                if keyword in prompt_lower:
                    score += 1
                    matched_keywords.append(keyword)

            scores[ptype] = {
                'score': score,
                'keywords': matched_keywords
            }

        # Get the type with highest score
        best_type = max(scores.items(), key=lambda x: x[1]['score'])

        # If no clear match, default to 'business'
        if best_type[1]['score'] == 0:
            presentation_type = 'business'
            confidence = 0.3
        else:
            presentation_type = best_type[0]
            # Calculate confidence based on score
            total_keywords = sum(s['score'] for s in scores.values())
            confidence = best_type[1]['score'] / max(total_keywords, 1)

        # Extract key topics
        topics = self._extract_topics(prompt)

        # Extract target audience if mentioned
        audience = self._extract_audience(prompt)

        # Get configuration for the determined type
        config = self.PRESENTATION_TYPES[presentation_type]

        return {
            'type': presentation_type,
            'confidence': confidence,
            'matched_keywords': scores[presentation_type]['keywords'],
            'topics': topics,
            'audience': audience,
            'suggested_structure': config['structure'],
            'style': config['style'],
            'focus': config['focus'],
            'all_scores': {k: v['score'] for k, v in scores.items()},
            'original_prompt': prompt  # Preserve original prompt for title generation
        }

    def _extract_topics(self, prompt: str) -> List[str]:
        """Extract key topics from the prompt."""
        # Remove common words
        common_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
                       'of', 'with', 'by', 'from', 'about', 'as', 'into', 'through', 'during',
                       'before', 'after', 'above', 'below', 'between', 'under', 'again', 'further',
                       'then', 'once', 'here', 'there', 'when', 'where', 'why', 'how', 'all',
                       'both', 'each', 'few', 'more', 'most', 'other', 'some', 'such', 'no', 'nor',
                       'not', 'only', 'own', 'same', 'so', 'than', 'too', 'very', 'can', 'will',
                       'just', 'should', 'now', 'presentation', 'ppt', 'slides', 'create', 'make',
                       'generate', 'build', 'prepare', 'need', 'want', 'would', 'like'}

        # Extract words (simple tokenization)
        words = re.findall(r'\b[a-zA-Z]{3,}\b', prompt.lower())

        # Filter out common words
        topics = [w for w in words if w not in common_words]

        # Remove duplicates while preserving order
        seen = set()
        unique_topics = []
        for topic in topics:
            if topic not in seen:
                seen.add(topic)
                unique_topics.append(topic)

        return unique_topics[:10]  # Return top 10 topics

    def _extract_audience(self, prompt: str) -> str:
        """Extract target audience from the prompt."""
        audience_patterns = [
            (r'for (investors?|stakeholders?)', 'investors'),
            (r'for (students?|learners?)', 'students'),
            (r'for (executives?|leadership|management)', 'executives'),
            (r'for (clients?|customers?)', 'clients'),
            (r'for (employees?|team|staff)', 'employees'),
            (r'for (developers?|engineers?)', 'technical team'),
            (r'for (general|public) audience', 'general audience'),
        ]

        prompt_lower = prompt.lower()
        for pattern, audience in audience_patterns:
            if re.search(pattern, prompt_lower):
                return audience

        return 'general'

    def generate_research_queries(self, classification: Dict[str, Any]) -> List[str]:
        """
        Generate web search queries based on classification.

        Args:
            classification: Classification result from classify()

        Returns:
            List of search queries
        """
        ptype = classification['type']
        topics = classification['topics']
        original_prompt = classification.get('original_prompt', '')
        current_year = datetime.now().year

        queries = []

        # Use original prompt as base for more relevant searches
        # Extract core subject from original prompt (remove common words)
        core_subject = self._extract_core_subject(original_prompt)

        # Base queries using the actual user request
        if core_subject:
            queries.append(f"{core_subject} latest statistics {current_year}")
            queries.append(f"{core_subject} trends {current_year}")
            queries.append(f"{core_subject} market size {current_year}")

        # Type-specific queries using core subject
        type_queries = {
            'business': [
                f"{core_subject} industry report {current_year}",
                f"{core_subject} market forecast {current_year}"
            ],
            'education': [
                f"{core_subject} learning resources {current_year}",
                f"{core_subject} best practices education"
            ],
            'marketing': [
                f"{core_subject} marketing case studies {current_year}",
                f"{core_subject} consumer trends {current_year}"
            ],
            'technical': [
                f"{core_subject} implementation guide {current_year}",
                f"{core_subject} technology stack {current_year}"
            ],
            'sales': [
                f"{core_subject} ROI statistics {current_year}",
                f"{core_subject} success metrics {current_year}"
            ],
            'research': [
                f"{core_subject} research papers {current_year}",
                f"{core_subject} scientific findings {current_year}"
            ],
            'training': [
                f"{core_subject} training best practices {current_year}",
                f"{core_subject} skill development {current_year}"
            ],
            'report': [
                f"{core_subject} performance metrics {current_year}",
                f"{core_subject} industry benchmarks {current_year}"
            ]
        }

        queries.extend(type_queries.get(ptype, []))

        # Limit to 5 most relevant queries
        return queries[:5]

    def _extract_core_subject(self, prompt: str) -> str:
        """Extract the core subject from the user prompt."""
        # Remove common presentation-related words
        remove_words = {
            'create', 'make', 'generate', 'build', 'prepare', 'presentation',
            'ppt', 'powerpoint', 'slides', 'slide', 'deck', 'need', 'want',
            'would', 'like', 'please', 'help', 'me', 'for', 'about', 'on',
            'the', 'a', 'an', 'and', 'or', 'with', 'my', 'our', 'in'
        }

        # Important short words to keep (technical terms)
        keep_short_words = {'ai', 'ml', 'it', 'ux', 'ui', 'ar', 'vr', 'iot', 'api', 'saas', 'b2b', 'b2c'}

        words = prompt.lower().split()
        core_words = []
        for w in words:
            if w in keep_short_words:
                core_words.append(w.upper())  # Capitalize acronyms
            elif w not in remove_words and len(w) > 2:
                core_words.append(w)

        # Return first 4-5 meaningful words as the core subject
        return ' '.join(core_words[:5])


# Example usage and testing
if __name__ == '__main__':
    classifier = PresentationClassifier()

    # Test cases
    test_prompts = [
        "Create a business presentation about our Q4 financial results for investors",
        "I need a marketing presentation for our new product launch targeting millennials",
        "Prepare an educational course on Python programming for students",
        "Build a technical presentation about microservices architecture for developers",
        "Generate a sales pitch for our SaaS platform showing ROI to potential clients"
    ]

    print("Presentation Type Classifier - Test Results")
    print("=" * 70)

    for prompt in test_prompts:
        print(f"\nPrompt: {prompt}")
        print("-" * 70)

        result = classifier.classify(prompt)

        print(f"Type: {result['type'].upper()}")
        print(f"Confidence: {result['confidence']:.2%}")
        print(f"Matched Keywords: {', '.join(result['matched_keywords'])}")
        print(f"Topics: {', '.join(result['topics'][:5])}")
        print(f"Audience: {result['audience']}")
        print(f"Style: {result['style']}")
        print(f"Focus: {result['focus']}")
        print(f"Structure: {' → '.join(result['suggested_structure'])}")

        queries = classifier.generate_research_queries(result)
        print(f"\nSuggested Research Queries:")
        for i, query in enumerate(queries, 1):
            print(f"  {i}. {query}")
