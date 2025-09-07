"""Natural Language Processing pipeline using spaCy."""

import spacy
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
import logging
from pathlib import Path

from ..models.document import TextContent, SemanticRole
from ..models.analysis import SemanticInfo


logger = logging.getLogger(__name__)


@dataclass
class NLPConfig:
    """Configuration for NLP pipeline."""
    model_name: str = "en_core_web_sm"  # English model as default
    enable_ner: bool = True
    enable_pos: bool = True
    enable_dependency: bool = True
    confidence_threshold: float = 0.7


class NLPPipeline:
    """Natural Language Processing pipeline for document analysis."""
    
    def __init__(self, config: Optional[NLPConfig] = None):
        """Initialize the NLP pipeline.
        
        Args:
            config: Configuration for the NLP pipeline
        """
        self.config = config or NLPConfig()
        self.nlp = None
        self._initialize_pipeline()
    
    def _initialize_pipeline(self) -> None:
        """Initialize the spaCy pipeline."""
        # Try Japanese model first if not explicitly set to English
        models_to_try = []
        if self.config.model_name == "en_core_web_sm":
            models_to_try = ["en_core_web_sm"]
        else:
            models_to_try = ["ja_core_news_sm", "en_core_web_sm"]
        
        for model_name in models_to_try:
            try:
                self.nlp = spacy.load(model_name)
                logger.info(f"Loaded spaCy model: {model_name}")
                return
            except OSError:
                continue
        
        # Use blank model as last resort
        try:
            self.nlp = spacy.blank("ja")
            # Add basic components for blank model
            if hasattr(self.nlp, 'pipe_names') and "sentencizer" not in self.nlp.pipe_names:
                self.nlp.add_pipe("sentencizer")
            logger.warning("No pre-trained models found, using blank Japanese model with sentencizer")
        except Exception:
            # Final fallback to English blank model
            self.nlp = spacy.blank("en")
            if hasattr(self.nlp, 'pipe_names') and "sentencizer" not in self.nlp.pipe_names:
                self.nlp.add_pipe("sentencizer")
            logger.warning("Using blank English model with sentencizer")
        
        # Configure pipeline components
        if not self.config.enable_ner and "ner" in self.nlp.pipe_names:
            self.nlp.disable_pipe("ner")
        if not self.config.enable_pos and "tagger" in self.nlp.pipe_names:
            self.nlp.disable_pipe("tagger")
        if not self.config.enable_dependency and "parser" in self.nlp.pipe_names:
            self.nlp.disable_pipe("parser")
    
    def analyze_text_structure(self, text_content: List[TextContent]) -> Dict[str, List[TextContent]]:
        """Analyze document structure and classify text elements.
        
        Args:
            text_content: List of text content elements
            
        Returns:
            Dictionary mapping semantic roles to text elements
        """
        structured_content = {
            "titles": [],
            "headings": [],
            "body": [],
            "captions": [],
            "labels": []
        }
        
        for text_element in text_content:
            # Use existing semantic role if available
            if text_element.semantic_role != SemanticRole.BODY:
                role_key = text_element.semantic_role.value + "s"
                if role_key in structured_content:
                    structured_content[role_key].append(text_element)
                continue
            
            # Analyze text to determine semantic role
            predicted_role = self._predict_semantic_role(text_element)
            role_key = predicted_role.value + "s"
            
            # Update the text element's semantic role
            text_element.semantic_role = predicted_role
            
            if role_key in structured_content:
                structured_content[role_key].append(text_element)
        
        return structured_content
    
    def _predict_semantic_role(self, text_element: TextContent) -> SemanticRole:
        """Predict the semantic role of a text element.
        
        Args:
            text_element: Text element to analyze
            
        Returns:
            Predicted semantic role
        """
        text = text_element.text.strip()
        formatting = text_element.formatting
        
        # Check formatting clues
        if formatting.font_size and formatting.font_size > 16:
            return SemanticRole.TITLE
        elif formatting.is_bold and len(text) < 100:
            return SemanticRole.HEADING
        elif len(text) < 50 and (text.startswith("図") or text.startswith("表")):
            return SemanticRole.CAPTION
        
        # Analyze text content with spaCy
        doc = self.nlp(text)
        
        # Title detection patterns
        if self._is_title_pattern(doc, text):
            return SemanticRole.TITLE
        
        # Heading detection patterns
        if self._is_heading_pattern(doc, text):
            return SemanticRole.HEADING
        
        # Caption detection patterns
        if self._is_caption_pattern(doc, text):
            return SemanticRole.CAPTION
        
        # Default to body text
        return SemanticRole.BODY
    
    def _is_title_pattern(self, doc, text: str) -> bool:
        """Check if text matches title patterns."""
        # Short text at document beginning
        if len(text) < 100 and len(text.split()) < 10:
            return True
        
        # Contains title keywords
        title_keywords = ["仕様書", "マニュアル", "ガイド", "手順書", "設計書"]
        return any(keyword in text for keyword in title_keywords)
    
    def _is_heading_pattern(self, doc, text: str) -> bool:
        """Check if text matches heading patterns."""
        # Numbered headings (1. 2. 1.1 etc.)
        if text.strip().split()[0].replace(".", "").replace(")", "").isdigit():
            return True
        
        # Short text with specific patterns
        if len(text) < 200 and any(char in text for char in "：:"):
            return True
        
        return False
    
    def _is_caption_pattern(self, doc, text: str) -> bool:
        """Check if text matches caption patterns."""
        caption_prefixes = ["図", "表", "Fig", "Table", "画像"]
        return any(text.startswith(prefix) for prefix in caption_prefixes)
    
    def extract_keywords(self, text_content: List[TextContent]) -> List[Dict[str, Any]]:
        """Extract keywords and key phrases from text content.
        
        Args:
            text_content: List of text content elements
            
        Returns:
            List of extracted keywords with metadata
        """
        all_keywords = []
        
        for text_element in text_content:
            doc = self.nlp(text_element.text)
            
            # Extract named entities (if NER is available)
            entities = []
            if hasattr(doc, 'ents') and doc.ents:
                entities = [
                    {
                        "text": ent.text,
                        "label": ent.label_,
                        "type": "entity",
                        "confidence": 0.8,
                        "source_id": text_element.id
                    }
                    for ent in doc.ents
                ]
            
            # Extract noun phrases (if dependency parsing is available)
            noun_phrases = []
            try:
                if hasattr(doc, 'noun_chunks'):
                    noun_phrases = [
                        {
                            "text": chunk.text,
                            "label": "NOUN_PHRASE",
                            "type": "phrase",
                            "confidence": 0.6,
                            "source_id": text_element.id
                        }
                        for chunk in doc.noun_chunks
                        if len(chunk.text.strip()) > 2
                    ]
            except (ValueError, AttributeError):
                # Dependency parsing not available in blank model
                pass
            
            # Extract important tokens
            important_tokens = []
            try:
                # Try POS-based extraction first
                important_tokens = [
                    {
                        "text": token.text,
                        "label": token.pos_,
                        "type": "token",
                        "confidence": 0.5,
                        "source_id": text_element.id
                    }
                    for token in doc
                    if hasattr(token, 'pos_') and token.pos_ in ["NOUN", "PROPN"] 
                    and not token.is_stop and len(token.text) > 1
                ]
            except AttributeError:
                pass
            
            # Fallback to simple pattern-based extraction
            if not important_tokens:
                important_tokens = [
                    {
                        "text": token.text,
                        "label": "WORD",
                        "type": "token",
                        "confidence": 0.3,
                        "source_id": text_element.id
                    }
                    for token in doc
                    if len(token.text) > 2 and token.text.isalpha() 
                    and not (hasattr(token, 'is_stop') and token.is_stop)
                ]
            
            # If still no tokens, extract words using simple text processing
            if not entities and not noun_phrases and not important_tokens:
                words = text_element.text.split()
                simple_keywords = [
                    {
                        "text": word.strip('.,!?;:'),
                        "label": "SIMPLE_WORD",
                        "type": "simple",
                        "confidence": 0.2,
                        "source_id": text_element.id
                    }
                    for word in words
                    if len(word.strip('.,!?;:')) > 2 and word.strip('.,!?;:').isalpha()
                ]
                all_keywords.extend(simple_keywords)
            else:
                all_keywords.extend(entities)
                all_keywords.extend(noun_phrases)
                all_keywords.extend(important_tokens)
        
        # Remove duplicates and sort by confidence
        unique_keywords = {}
        for keyword in all_keywords:
            key = (keyword["text"].lower(), keyword["type"])
            if key not in unique_keywords or keyword["confidence"] > unique_keywords[key]["confidence"]:
                unique_keywords[key] = keyword
        
        return sorted(unique_keywords.values(), key=lambda x: x["confidence"], reverse=True)
    
    def classify_content_semantically(self, structured_content: Dict[str, List[TextContent]]) -> Dict[str, Any]:
        """Perform semantic classification of document content.
        
        Args:
            structured_content: Structured text content by semantic roles
            
        Returns:
            Semantic classification results
        """
        classification = {
            "document_type": self._classify_document_type(structured_content),
            "main_topics": self._extract_main_topics(structured_content),
            "technical_terms": self._extract_technical_terms(structured_content),
            "action_items": self._extract_action_items(structured_content),
            "parameters": self._extract_parameter_mentions(structured_content)
        }
        
        return classification
    
    def _classify_document_type(self, structured_content: Dict[str, List[TextContent]]) -> str:
        """Classify the type of document based on content."""
        all_text = " ".join([
            " ".join([elem.text for elem in elements])
            for elements in structured_content.values()
        ])
        
        # Document type keywords
        type_patterns = {
            "specification": ["仕様", "spec", "specification", "要件"],
            "manual": ["マニュアル", "manual", "手順", "操作"],
            "report": ["報告", "レポート", "report", "分析"],
            "design": ["設計", "design", "アーキテクチャ"],
            "flowchart": ["フロー", "flow", "プロセス", "手順"]
        }
        
        for doc_type, keywords in type_patterns.items():
            if any(keyword in all_text.lower() for keyword in keywords):
                return doc_type
        
        return "general"
    
    def _extract_main_topics(self, structured_content: Dict[str, List[TextContent]]) -> List[str]:
        """Extract main topics from headings and titles."""
        topics = []
        
        # Extract from titles and headings
        for title in structured_content.get("titles", []):
            topics.append(title.text.strip())
        
        for heading in structured_content.get("headings", []):
            topics.append(heading.text.strip())
        
        return topics[:10]  # Return top 10 topics
    
    def _extract_technical_terms(self, structured_content: Dict[str, List[TextContent]]) -> List[str]:
        """Extract technical terms and jargon."""
        technical_terms = set()
        
        for elements in structured_content.values():
            for element in elements:
                doc = self.nlp(element.text)
                
                # Look for technical patterns
                for token in doc:
                    # Uppercase acronyms
                    if token.text.isupper() and len(token.text) > 1:
                        technical_terms.add(token.text)
                    
                    # Technical suffixes
                    if any(token.text.endswith(suffix) for suffix in ["API", "URL", "ID", "DB"]):
                        technical_terms.add(token.text)
        
        return list(technical_terms)[:20]
    
    def _extract_action_items(self, structured_content: Dict[str, List[TextContent]]) -> List[str]:
        """Extract action items and procedures."""
        action_items = []
        
        action_patterns = ["する", "実行", "設定", "確認", "作成", "削除", "更新"]
        
        for elements in structured_content.values():
            for element in elements:
                text = element.text
                if any(pattern in text for pattern in action_patterns):
                    # Extract sentences containing action words
                    sentences = text.split("。")
                    for sentence in sentences:
                        if any(pattern in sentence for pattern in action_patterns):
                            action_items.append(sentence.strip())
        
        return action_items[:10]
    
    def _extract_parameter_mentions(self, structured_content: Dict[str, List[TextContent]]) -> List[str]:
        """Extract mentions of parameters and configuration items."""
        parameters = set()
        
        param_patterns = ["パラメータ", "設定", "値", "parameter", "config", "value"]
        
        for elements in structured_content.values():
            for element in elements:
                doc = self.nlp(element.text)
                
                # Look for parameter-like patterns
                try:
                    for sent in doc.sents:
                        if any(pattern in sent.text.lower() for pattern in param_patterns):
                            # Extract potential parameter names (nouns near parameter keywords)
                            for token in sent:
                                try:
                                    if token.pos_ == "NOUN" and len(token.text) > 2:
                                        parameters.add(token.text)
                                except AttributeError:
                                    # POS tagging not available, use simple word extraction
                                    if len(token.text) > 2 and token.text.isalpha():
                                        parameters.add(token.text)
                except ValueError:
                    # Sentence segmentation not available, process whole text
                    if any(pattern in element.text.lower() for pattern in param_patterns):
                        words = element.text.split()
                        for word in words:
                            if len(word) > 2 and word.isalpha():
                                parameters.add(word)
        
        return list(parameters)[:15]
    
    def process_document_text(self, text_content: List[TextContent]) -> Dict[str, Any]:
        """Process document text through the complete NLP pipeline.
        
        Args:
            text_content: List of text content elements
            
        Returns:
            Complete NLP analysis results
        """
        logger.info(f"Processing {len(text_content)} text elements through NLP pipeline")
        
        # Step 1: Analyze document structure
        structured_content = self.analyze_text_structure(text_content)
        
        # Step 2: Extract keywords
        keywords = self.extract_keywords(text_content)
        
        # Step 3: Perform semantic classification
        semantic_classification = self.classify_content_semantically(structured_content)
        
        # Compile results
        results = {
            "structured_content": structured_content,
            "keywords": keywords,
            "semantic_classification": semantic_classification,
            "processing_stats": {
                "total_elements": len(text_content),
                "titles_found": len(structured_content["titles"]),
                "headings_found": len(structured_content["headings"]),
                "keywords_extracted": len(keywords)
            }
        }
        
        logger.info(f"NLP processing completed: {results['processing_stats']}")
        return results