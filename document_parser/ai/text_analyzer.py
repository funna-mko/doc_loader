"""Enhanced text analysis utilities for document processing with improved semantic extraction."""

import re
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
import logging

from ..models.document import TextContent, SemanticRole
from ..models.analysis import SemanticInfo, ParameterInfo, ElementReference
from .nlp_pipeline import NLPPipeline, NLPConfig


logger = logging.getLogger(__name__)


@dataclass
class TextAnalysisConfig:
    """Configuration for text analysis."""
    min_title_confidence: float = 0.8
    min_heading_confidence: float = 0.7
    min_parameter_confidence: float = 0.6
    enable_japanese_analysis: bool = True
    enable_english_analysis: bool = True


class TextAnalyzer:
    """Advanced text analyzer for extracting semantic information."""
    
    def __init__(self, config: Optional[TextAnalysisConfig] = None):
        """Initialize the text analyzer.
        
        Args:
            config: Configuration for text analysis
        """
        self.config = config or TextAnalysisConfig()
        self.nlp_pipeline = NLPPipeline()
        
    def extract_document_title(self, text_content: List[TextContent]) -> Optional[str]:
        """Extract document title from text content.
        
        Implements Requirement 2.2: Document title identification and extraction.
        
        Args:
            text_content: List of text content elements
            
        Returns:
            Extracted document title or None
        """
        logger.info("Starting document title extraction")
        
        # Process text through NLP pipeline
        nlp_results = self.nlp_pipeline.process_document_text(text_content)
        structured_content = nlp_results["structured_content"]
        
        # Strategy 1: Look for explicit titles first
        titles = structured_content.get("titles", [])
        if titles:
            title = titles[0].text.strip()
            logger.info(f"Found title from structured content: {title}")
            return title
        
        # Strategy 2: Look for elements with title semantic role
        for element in text_content:
            if element.semantic_role == SemanticRole.TITLE:
                title = element.text.strip()
                logger.info(f"Found title from semantic role: {title}")
                return title
        
        # Strategy 3: Look for formatting-based titles (large, bold text)
        for element in text_content:
            if self._is_likely_title_by_formatting(element):
                title = element.text.strip()
                logger.info(f"Found title from formatting: {title}")
                return title
        
        # Strategy 4: Look for title patterns in text content
        title_patterns = [
            r'^(.+?)(?:仕様書|マニュアル|ガイド|手順書|設計書|説明書)$',
            r'^(.+?)(?:specification|manual|guide|design|document)$',
            r'^(?:タイトル|題名|件名)[:：]\s*(.+)$',
            r'^(?:title|subject)[:：]\s*(.+)$'
        ]
        
        for element in text_content:
            text = element.text.strip()
            for pattern in title_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    title = match.group(1).strip()
                    if len(title) > 3:  # Ensure substantial title
                        logger.info(f"Found title from pattern: {title}")
                        return title
        
        # Strategy 5: Fallback to first heading if no title found
        headings = structured_content.get("headings", [])
        if headings:
            title = headings[0].text.strip()
            logger.info(f"Using first heading as title: {title}")
            return title
        
        # Strategy 6: Look for document type indicators
        for element in text_content:
            if self._is_likely_title(element):
                title = element.text.strip()
                logger.info(f"Found title from content analysis: {title}")
                return title
        
        logger.warning("No document title found")
        return None
    
    def extract_document_purpose(self, text_content: List[TextContent]) -> Optional[str]:
        """Extract document purpose from text content.
        
        Implements Requirement 4.2: Document purpose identification and extraction.
        
        Args:
            text_content: List of text content elements
            
        Returns:
            Extracted document purpose or None
        """
        logger.info("Starting document purpose extraction")
        
        # Enhanced purpose patterns with more comprehensive coverage
        purpose_patterns = [
            # Japanese patterns
            r"目的[:：]\s*(.+)",
            r"概要[:：]\s*(.+)", 
            r"はじめに[:：]\s*(.+)",
            r"背景[:：]\s*(.+)",
            r"この(?:文書|ドキュメント|資料|システム)(?:は|の目的は|について)(.+)",
            r"(?:本|当)(?:文書|ドキュメント|資料|システム)(?:は|の目的は)(.+)",
            r"(?:目標|狙い)[:：]\s*(.+)",
            
            # English patterns
            r"purpose[:：]\s*(.+)",
            r"objective[:：]\s*(.+)",
            r"overview[:：]\s*(.+)",
            r"introduction[:：]\s*(.+)",
            r"this\s+(?:document|system|manual)\s+(?:is|aims|provides)(.+)",
            r"the\s+purpose\s+of\s+this\s+(?:document|system)\s+is(.+)",
        ]
        
        # Strategy 1: Look for explicit purpose sections
        for element in text_content:
            text = element.text
            for pattern in purpose_patterns:
                match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
                if match:
                    purpose = match.group(1).strip()
                    # Clean up the extracted purpose
                    purpose = re.sub(r'[。．\.].*', '', purpose)  # Remove everything after first period
                    purpose = re.sub(r'\n.*', '', purpose)  # Remove everything after first newline
                    purpose = purpose.strip('。．.、,')  # Remove trailing punctuation
                    
                    if len(purpose) > 10:  # Ensure it's substantial
                        logger.info(f"Found purpose from pattern: {purpose}")
                        return purpose
        
        # Strategy 2: Look for introductory paragraphs
        for i, element in enumerate(text_content):
            # Skip titles and headings, look at early body text
            if (element.semantic_role in [SemanticRole.BODY] and 
                i < min(5, len(text_content))):  # Look at first 5 elements
                
                text = element.text.strip()
                
                # Check if this looks like a purpose statement
                purpose_indicators = [
                    "目的", "概要", "狙い", "目標", "について", "説明",
                    "purpose", "objective", "overview", "aims", "provides", "describes"
                ]
                
                if (len(text) > 20 and len(text) < 300 and  # Reasonable length
                    any(indicator in text.lower() for indicator in purpose_indicators)):
                    
                    # Extract the main sentence
                    sentences = re.split(r'[。．\.]', text)
                    if sentences and len(sentences[0]) > 15:
                        purpose = sentences[0].strip()
                        logger.info(f"Found purpose from introductory text: {purpose}")
                        return purpose
        
        # Strategy 3: Use NLP to identify purpose-related content
        nlp_results = self.nlp_pipeline.process_document_text(text_content)
        
        # Look for sentences with high purpose-related keywords
        if "semantic_classification" in nlp_results:
            main_topics = nlp_results["semantic_classification"].get("main_topics", [])
            for topic in main_topics[:3]:  # Check first 3 main topics
                if len(topic) > 15 and len(topic) < 200:
                    # Check if it contains purpose-related language
                    purpose_words = ["目的", "概要", "について", "説明", "システム", "機能"]
                    if any(word in topic for word in purpose_words):
                        logger.info(f"Found purpose from NLP topics: {topic}")
                        return topic
        
        logger.warning("No document purpose found")
        return None
    
    def extract_functional_overview(self, text_content: List[TextContent]) -> List[str]:
        """Extract functional overview from text content.
        
        Implements Requirement 2.3: Functional overview identification and extraction.
        
        Args:
            text_content: List of text content elements
            
        Returns:
            List of functional overview items
        """
        logger.info("Starting functional overview extraction")
        
        nlp_results = self.nlp_pipeline.process_document_text(text_content)
        
        # Get main topics from NLP analysis
        main_topics = nlp_results["semantic_classification"]["main_topics"]
        
        # Extract function-related content
        functional_items = []
        
        # Enhanced function keywords for better detection
        function_keywords = [
            # Japanese
            "機能", "処理", "操作", "動作", "実行", "実装", "提供", "対応", "サポート",
            "管理", "制御", "監視", "解析", "変換", "生成", "作成", "削除", "更新",
            
            # English
            "function", "feature", "process", "operation", "execute", "implement",
            "provide", "support", "manage", "control", "monitor", "analyze",
            "convert", "generate", "create", "delete", "update"
        ]
        
        # Strategy 1: Look for explicit function sections
        function_section_patterns = [
            r"機能[:：]\s*(.+)",
            r"機能一覧[:：]\s*(.+)",
            r"主な機能[:：]\s*(.+)",
            r"functions?[:：]\s*(.+)",
            r"features?[:：]\s*(.+)",
            r"capabilities[:：]\s*(.+)"
        ]
        
        for element in text_content:
            text = element.text
            for pattern in function_section_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    function_text = match.group(1).strip()
                    # Split into individual functions
                    functions = re.split(r'[、,\n]', function_text)
                    for func in functions:
                        func = func.strip()
                        if len(func) > 5:
                            functional_items.append(func)
        
        # Strategy 2: Look for bulleted or numbered lists describing functions
        for element in text_content:
            text = element.text
            
            if self._contains_function_keywords(text, function_keywords):
                # Look for list patterns
                list_patterns = [
                    r'[•・*-]\s*(.+)',  # Bullet points
                    r'\d+[.)]\s*(.+)',  # Numbered lists
                    r'[①②③④⑤⑥⑦⑧⑨⑩]\s*(.+)'  # Circled numbers
                ]
                
                for pattern in list_patterns:
                    matches = re.findall(pattern, text)
                    for match in matches:
                        item = match.strip()
                        if (len(item) > 10 and 
                            any(keyword in item for keyword in function_keywords)):
                            functional_items.append(item)
                
                # Also split by sentences and extract relevant ones
                sentences = re.split(r'[。．\n]', text)
                for sentence in sentences:
                    sentence = sentence.strip()
                    if (len(sentence) > 10 and 
                        any(keyword in sentence for keyword in function_keywords)):
                        functional_items.append(sentence)
        
        # Strategy 3: Look for verb-based function descriptions
        verb_patterns = [
            r'(.{5,50}?)(?:する|できる|可能|対応)',
            r'(.{5,50}?)(?:を|の)(?:実行|処理|管理|制御)',
            r'(?:can|will|shall)\s+(.{5,50})',
            r'(?:provides?|supports?|enables?)\s+(.{5,50})'
        ]
        
        for element in text_content:
            text = element.text
            for pattern in verb_patterns:
                matches = re.findall(pattern, text, re.IGNORECASE)
                for match in matches:
                    func_desc = match.strip()
                    if (len(func_desc) > 8 and len(func_desc) < 100 and
                        any(keyword in func_desc for keyword in function_keywords)):
                        functional_items.append(func_desc)
        
        # Combine with main topics
        all_items = main_topics + functional_items
        
        # Remove duplicates and filter by relevance
        unique_items = []
        seen = set()
        
        for item in all_items:
            item_clean = item.strip().lower()
            if (item_clean not in seen and 
                len(item) > 8 and len(item) < 200 and
                any(keyword in item_clean for keyword in function_keywords)):
                unique_items.append(item)
                seen.add(item_clean)
        
        # Return top items, prioritizing those with more function keywords
        unique_items.sort(key=lambda x: sum(1 for kw in function_keywords if kw in x.lower()), reverse=True)
        
        logger.info(f"Found {len(unique_items)} functional overview items")
        return unique_items[:15]  # Return top 15 items
    
    def extract_parameters(self, text_content: List[TextContent]) -> List[ParameterInfo]:
        """Extract parameter information from text content.
        
        Implements Requirement 2.4: Parameter list identification and extraction.
        
        Args:
            text_content: List of text content elements
            
        Returns:
            List of extracted parameter information
        """
        logger.info("Starting parameter extraction")
        
        parameters = []
        
        for element in text_content:
            # Look for table-like structures or parameter lists
            param_matches = self._find_parameter_patterns(element)
            
            for match in param_matches:
                param_info = ParameterInfo(
                    name=match["name"],
                    type=match.get("type", "string"),
                    description=match.get("description", ""),
                    default_value=match.get("default_value"),
                    constraints=match.get("constraints"),
                    source=ElementReference(
                        element_id=element.id,
                        element_type="text",
                        position=element.position,
                        source_document=""
                    )
                )
                parameters.append(param_info)
        
        logger.info(f"Found {len(parameters)} parameters")
        return parameters
    
    def generate_document_summary(
        self, 
        title: Optional[str] = None,
        purpose: Optional[str] = None,
        functional_overview: Optional[List[str]] = None,
        parameters: Optional[List[ParameterInfo]] = None,
        text_content: Optional[List[TextContent]] = None
    ) -> Optional[str]:
        """Generate a comprehensive document summary.
        
        Implements Requirement 4.2: Document summary generation.
        
        Args:
            title: Document title (if already extracted)
            purpose: Document purpose (if already extracted)
            functional_overview: Functional overview (if already extracted)
            parameters: Parameters (if already extracted)
            text_content: List of text content elements (for fallback extraction)
            
        Returns:
            Generated document summary or None
        """
        logger.info("Starting document summary generation")
        
        # Use provided components or extract if not provided
        if not title and text_content:
            title = self.extract_document_title(text_content)
        if not purpose and text_content:
            purpose = self.extract_document_purpose(text_content)
        if not functional_overview and text_content:
            functional_overview = self.extract_functional_overview(text_content)
        if not parameters and text_content:
            parameters = self.extract_parameters(text_content)
        
        # Build summary from components
        summary_parts = []
        
        if title:
            summary_parts.append(f"Document: {title}")
        
        if purpose:
            # Truncate long purpose statements
            purpose_short = purpose[:100] + "..." if len(purpose) > 100 else purpose
            summary_parts.append(f"Purpose: {purpose_short}")
        
        if functional_overview:
            top_functions = functional_overview[:3]  # Top 3 functions
            # Clean up function descriptions for summary
            clean_functions = []
            for func in top_functions:
                clean_func = func.strip()
                if len(clean_func) > 50:
                    clean_func = clean_func[:50] + "..."
                clean_functions.append(clean_func)
            summary_parts.append(f"Key functions: {', '.join(clean_functions)}")
        
        if parameters:
            summary_parts.append(f"Contains {len(parameters)} configuration parameters")
        
        # Add document characteristics if text_content is available
        if text_content:
            nlp_results = self.nlp_pipeline.process_document_text(text_content)
            if "semantic_classification" in nlp_results:
                doc_type = nlp_results["semantic_classification"].get("document_type")
                if doc_type and doc_type != "unknown":
                    summary_parts.append(f"Document type: {doc_type}")
        
        if summary_parts:
            summary = ". ".join(summary_parts) + "."
            logger.info(f"Generated summary: {summary[:100]}...")
            return summary
        
        logger.warning(f"Could not generate document summary. Components: title={bool(title)}, purpose={bool(purpose)}, functions={bool(functional_overview)}, params={bool(parameters)}")
        return None
    
    def _is_likely_title_by_formatting(self, element: TextContent) -> bool:
        """Check if a text element is likely a title based on formatting."""
        formatting = element.formatting
        text = element.text.strip()
        
        # Check formatting clues
        if formatting.font_size and formatting.font_size > 16:
            return True
        
        if formatting.is_bold and len(text) < 150 and len(text) > 5:
            return True
        
        # Check if it's at the top of the document (position-based)
        if element.position.y < 100 and len(text) < 100:
            return True
        
        return False
    
    def _is_likely_title(self, element: TextContent) -> bool:
        """Check if a text element is likely a document title."""
        text = element.text.strip()
        formatting = element.formatting
        
        # Check formatting clues
        if formatting.font_size and formatting.font_size > 18:
            return True
        
        if formatting.is_bold and len(text) < 100:
            return True
        
        # Check content patterns
        title_indicators = [
            "仕様書", "マニュアル", "ガイド", "手順書", "設計書", "説明書",
            "specification", "manual", "guide", "design", "document", "report"
        ]
        
        return any(indicator in text.lower() for indicator in title_indicators)
    
    def _contains_function_keywords(self, text: str, keywords: List[str]) -> bool:
        """Check if text contains function-related keywords."""
        text_lower = text.lower()
        return any(keyword in text_lower for keyword in keywords)
    
    def _find_parameter_patterns(self, element: TextContent) -> List[Dict[str, Any]]:
        """Find parameter patterns in text element with enhanced detection."""
        text = element.text
        parameters = []
        
        # Pattern 1: Table-like format (Name | Type | Description)
        table_pattern = r'(\w+)\s*[|｜]\s*(\w+)\s*[|｜]\s*(.+)'
        matches = re.findall(table_pattern, text)
        for match in matches:
            parameters.append({
                "name": match[0].strip(),
                "type": match[1].strip(),
                "description": match[2].strip()
            })
        
        # Pattern 2: Colon-separated format (Name: Description)
        # Fixed pattern to handle multi-line descriptions better
        colon_pattern = r'(\w+)[:：]\s*(.+?)(?=\n\s*\w+[:：]|\n\s*$|$)'
        matches = re.findall(colon_pattern, text, re.MULTILINE | re.DOTALL)
        for match in matches:
            name = match[0].strip()
            desc = match[1].strip()
            
            # Try to extract type and default value from description
            type_match = re.search(r'\((\w+)\)', desc)
            param_type = type_match.group(1) if type_match else "string"
            
            # Look for default value patterns
            default_match = re.search(r'デフォルト[:：]\s*([^\s\n]+)', desc)
            if not default_match:
                default_match = re.search(r'default[:：]\s*([^\s\n]+)', desc, re.IGNORECASE)
            
            default_value = default_match.group(1).strip() if default_match else None
            
            parameters.append({
                "name": name,
                "type": param_type,
                "description": desc,
                "default_value": default_value
            })
        
        # Pattern 3: Bullet points with parameter names
        bullet_pattern = r'[•・*-]\s*(\w+)[:：]?\s*(.+)'
        matches = re.findall(bullet_pattern, text)
        for match in matches:
            if len(match[0]) > 1:  # Avoid single character matches
                parameters.append({
                    "name": match[0].strip(),
                    "description": match[1].strip()
                })
        
        # Pattern 4: Configuration-style parameters
        config_pattern = r'(\w+)\s*=\s*(.+?)(?=\n|\w+\s*=|$)'
        matches = re.findall(config_pattern, text, re.MULTILINE)
        for match in matches:
            name = match[0].strip()
            value = match[1].strip()
            
            # Determine type from value
            param_type = "string"
            if value.isdigit():
                param_type = "number"
            elif value.lower() in ["true", "false"]:
                param_type = "boolean"
            
            parameters.append({
                "name": name,
                "type": param_type,
                "description": f"Configuration parameter with value: {value}",
                "default_value": value
            })
        
        return parameters
    
    def analyze_document_structure(self, text_content: List[TextContent]) -> Dict[str, Any]:
        """Analyze the overall structure of the document.
        
        Args:
            text_content: List of text content elements
            
        Returns:
            Document structure analysis
        """
        nlp_results = self.nlp_pipeline.process_document_text(text_content)
        
        structure_analysis = {
            "total_elements": len(text_content),
            "element_distribution": {
                "titles": len(nlp_results["structured_content"]["titles"]),
                "headings": len(nlp_results["structured_content"]["headings"]),
                "body": len(nlp_results["structured_content"]["body"]),
                "captions": len(nlp_results["structured_content"]["captions"]),
                "labels": len(nlp_results["structured_content"]["labels"])
            },
            "document_type": nlp_results["semantic_classification"]["document_type"],
            "complexity_score": self._calculate_complexity_score(nlp_results),
            "readability_score": self._calculate_readability_score(text_content),
            "keyword_density": len(nlp_results["keywords"]) / len(text_content) if text_content else 0
        }
        
        return structure_analysis
    
    def _calculate_complexity_score(self, nlp_results: Dict[str, Any]) -> float:
        """Calculate document complexity score based on various factors."""
        # Factors: number of technical terms, sentence length, vocabulary diversity
        technical_terms = len(nlp_results["semantic_classification"]["technical_terms"])
        total_keywords = len(nlp_results["keywords"])
        
        # Simple complexity calculation
        complexity = min(1.0, (technical_terms * 0.1 + total_keywords * 0.05))
        return round(complexity, 2)
    
    def _calculate_readability_score(self, text_content: List[TextContent]) -> float:
        """Calculate readability score based on text characteristics."""
        if not text_content:
            return 0.0
        
        total_chars = sum(len(element.text) for element in text_content)
        total_elements = len(text_content)
        avg_length = total_chars / total_elements
        
        # Simple readability based on average text length
        # Shorter elements generally indicate better structure
        readability = max(0.0, min(1.0, 1.0 - (avg_length - 50) / 200))
        return round(readability, 2)
    
    def extract_semantic_information(self, text_content: List[TextContent]) -> SemanticInfo:
        """Extract comprehensive semantic information from text content.
        
        Enhanced implementation for Requirements 2.2, 2.3, 2.4, and 4.2.
        
        Args:
            text_content: List of text content elements
            
        Returns:
            Extracted semantic information
        """
        logger.info(f"Extracting semantic information from {len(text_content)} text elements")
        
        # Extract individual components with enhanced methods
        title = self.extract_document_title(text_content)
        purpose = self.extract_document_purpose(text_content)
        functional_overview = self.extract_functional_overview(text_content)
        parameters = self.extract_parameters(text_content)
        
        # Generate summary using extracted components
        summary = self.generate_document_summary(
            title=title,
            purpose=purpose,
            functional_overview=functional_overview,
            parameters=parameters,
            text_content=text_content
        )
        
        semantic_info = SemanticInfo(
            document_title=title,
            document_purpose=purpose,
            document_summary=summary,
            functional_overview=functional_overview,
            parameters=parameters,
            custom_fields={}
        )
        
        logger.info(f"Semantic extraction completed: title={'Yes' if title else 'No'}, "
                   f"purpose={'Yes' if purpose else 'No'}, "
                   f"functions={len(functional_overview) if functional_overview else 0}, "
                   f"parameters={len(parameters) if parameters else 0}")
        
        return semantic_info