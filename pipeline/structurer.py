"""Semantic-based Markdown structuring using only scikit-learn - no external NLP resources."""

import re
from pathlib import Path
from typing import List, Dict, Set, Tuple
from dataclasses import dataclass, field
from collections import Counter
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

from config import PipelineConfig
from logger import get_pipeline_logger


@dataclass
class DocumentStructure:
    """Structured document extracted from Markdown using semantic analysis."""
    
    title: str
    summary: str
    outline: str
    main_topics: List[str]
    concepts: List[str]
    definitions: Dict[str, str]
    rules: List[str]
    procedures: List[str]
    faqs: List[str]
    examples: List[str]
    keywords: List[str]
    references: List[str]
    raw_content: str
    cross_references: List[Tuple[str, float]] = field(default_factory=list)


class SemanticExtractor:
    """Extract semantic knowledge using statistical analysis and linguistic patterns."""

    # Pronouns (including the existential/dummy pronouns "there"/"here", as
    # in "there is...") that can never be part of a valid glossary term.
    _PRONOUNS = {
        "i", "me", "my", "mine", "myself",
        "you", "your", "yours", "yourself", "yourselves",
        "he", "him", "his", "himself",
        "she", "her", "hers", "herself",
        "it", "its", "itself",
        "we", "us", "our", "ours", "ourselves",
        "they", "them", "their", "theirs", "themselves",
        "this", "that", "these", "those",
        "who", "whom", "whose", "which", "what",
        "there", "here",
    }

    # Discourse markers/transition words that signal a clause fragment,
    # not a defined term, when they lead a candidate term.
    _DISCOURSE_LEADERS = (
        "however", "therefore", "so", "another", "also", "thus", "hence",
        "furthermore", "moreover", "additionally", "meanwhile", "then",
        "first", "second", "third", "finally", "next", "the first",
        "the second", "the third", "in conclusion", "for example",
        "for instance", "on the other hand", "with this",
    )

    # APA/MLA-style "Lastname, F. (YEAR)" bibliography citation pattern.
    _CITATION_PATTERN = re.compile(r"^[A-Z][A-Za-z'\-]+,\s*[A-Z]\.\s*(?:[A-Z]\.)?\s*\(\d{4}\)")

    def __init__(self):
        """Initialize semantic extractor."""
        # Common English stopwords
        self.stop_words = {
            "the", "and", "that", "this", "with", "from", "have", "been",
            "which", "more", "some", "will", "make", "also", "where", "such",
            "are", "for", "one", "can", "their", "than", "about", "said",
            "after", "would", "could", "should", "because", "being", "into",
            "what", "who", "when", "how", "why", "your", "our", "but", "just",
            "not", "only", "over", "out", "its", "has", "was", "were", "all",
            "these", "them", "those", "used", "each", "most", "any",
            "first", "second", "third", "many", "example", "may",
            "must", "following", "need", "see", "document", "content", "page",
            "text", "line", "data", "section", "chapter", "part",
            "process", "time", "system", "way", "use", "help", "does", "do",
            "said", "etc", "would", "could", "also", "if", "is"
        }
    
    def extract_sentences(self, content: str) -> List[str]:
        """Extract sentences from content."""
        lines = content.split("\n")
        clean_lines = []
        
        in_code_block = False
        for line in lines:
            if line.strip().startswith("```"):
                in_code_block = not in_code_block
                continue
            
            if in_code_block or line.strip().startswith("#") or not line.strip():
                continue
            
            clean_lines.append(line)
        
        text = " ".join(clean_lines)
        text = re.sub(r"https?://[^\s]+", "", text)
        
        # Simple sentence splitting
        sentences = re.split(r'[.!?]+', text)
        
        return [s.strip() for s in sentences if len(s.strip()) > 15]
    
    def extract_noun_phrases(self, sentence: str) -> List[str]:
        """Extract multi-word phrases using simple capitalization and position heuristics."""
        words = sentence.split()
        phrases = []
        
        # Look for capitalized sequences (likely noun phrases)
        current_phrase = []
        for word in words:
            # Check if word is a noun-like word or capitalized
            if word[0].isupper() or word.lower() not in self.stop_words:
                current_phrase.append(word.lower().rstrip(".,;"))
            else:
                if current_phrase and len(current_phrase) > 0:
                    phrase = " ".join(current_phrase)
                    if len(phrase) > 2 and phrase not in self.stop_words:
                        phrases.append(phrase)
                current_phrase = []
        
        if current_phrase:
            phrase = " ".join(current_phrase)
            if len(phrase) > 2 and phrase not in self.stop_words:
                phrases.append(phrase)
        
        return phrases
    
    def extract_concepts(self, content: str) -> List[str]:
        """Extract core semantic concepts appearing multiple times."""
        sentences = self.extract_sentences(content)
        concept_freq = Counter()
        
        for sentence in sentences:
            phrases = self.extract_noun_phrases(sentence)
            concept_freq.update(phrases)
        
        # Return concepts appearing 2+ times
        concepts = [concept for concept, count in concept_freq.most_common(30) if count >= 2]
        
        return concepts
    
    def _is_valid_definition_term(self, term: str) -> bool:
        """
        Reject candidate terms that are pronouns or clause fragments rather
        than an actual glossary-style term.
        """
        term = term.strip().strip("\"'")
        words = term.split()

        if not words or len(words) > 6:
            return False

        # Reject terms anchored on a pronoun at either edge - e.g. "it" (a
        # bare pronoun subject) or "specifically, it" / "now, i know that it"
        # (a fragment whose real subject is a trailing pronoun right before
        # "is"/"means"/"refers to").
        first_word = words[0].lower().strip(",.;:")
        last_word = words[-1].lower().strip(",.;:")
        if first_word in self._PRONOUNS or last_word in self._PRONOUNS:
            return False

        # Strip punctuation so leaders like "in conclusion," still match.
        normalized = re.sub(r"[^a-z\s]", " ", term.lower())
        normalized = re.sub(r"\s+", " ", normalized).strip()
        for leader in self._DISCOURSE_LEADERS:
            if normalized == leader or normalized.startswith(leader + " "):
                return False

        return True

    def detect_definitions(self, content: str) -> Dict[str, str]:
        """Detect definitions using linguistic patterns."""
        sentences = self.extract_sentences(content)
        definitions = {}

        for sentence in sentences:
            lower_sent = sentence.lower()

            # Skip bibliography, citation, and reference-list entries
            if any(x in lower_sent for x in
                   ["bibliography", "isbn", "doi", "et al", "retrieved from", "available at"]):
                continue
            if self._CITATION_PATTERN.match(sentence.strip()):
                continue

            # Skip sentences that still contain a URL/link fragment
            if "http" in lower_sent or "www." in lower_sent:
                continue

            # Pattern: "X is Y"
            if " is " in lower_sent:
                parts = sentence.split(" is ", 1)
                if len(parts) == 2:
                    term = parts[0].strip().lower().rstrip(".,;")
                    definition = parts[1].strip()
                    if (self._is_valid_definition_term(term) and len(term) < 100
                            and len(definition) > 20):
                        definitions[term] = definition.rstrip(".,;")

            # Pattern: "X refers to Y"
            elif " refers to " in lower_sent:
                idx = lower_sent.index(" refers to ")
                term = sentence[:idx].strip().lower()
                definition = sentence[idx + 11:].strip()
                if (self._is_valid_definition_term(term) and len(term) < 100
                        and len(definition) > 20):
                    definitions[term] = definition.rstrip(".,;")

            # Pattern: "X means Y"
            elif " means " in lower_sent:
                parts = sentence.split(" means ", 1)
                if len(parts) == 2:
                    term = parts[0].strip().lower()
                    definition = parts[1].strip()
                    if (self._is_valid_definition_term(term) and len(term) < 100
                            and len(definition) > 20):
                        definitions[term] = definition.rstrip(".,;")

        return definitions
    
    def detect_rules(self, content: str) -> List[str]:
        """Detect rules using keyword patterns."""
        sentences = self.extract_sentences(content)
        rules = []
        
        rule_keywords = ["must", "should", "cannot", "do not", "always", "never",
                        "recommended", "important", "critical", "essential", "should not"]
        
        for sentence in sentences:
            lower = sentence.lower()
            
            # Check for rule keywords
            if any(kw in lower for kw in rule_keywords) and len(sentence) > 20:
                if not any(x in lower for x in ["bibliography", "cite"]):
                    rules.append(sentence.strip())
        
        return rules[:20]
    
    def detect_procedures(self, content: str) -> List[str]:
        """Detect procedures by identifying action sequences."""
        sentences = self.extract_sentences(content)
        procedures = []
        current_procedure = []
        
        procedure_keywords = ["process", "procedure", "steps", "how to", "follow",
                            "method", "workflow", "implement", "perform"]
        
        for sentence in sentences:
            lower = sentence.lower()
            
            # Check for procedure context
            starts_action = any(lower.startswith(verb) for verb in ["follow", "apply", "use", "make", "perform", "create"])
            starts_number = bool(re.match(r"^\d+[\.\)]\s+", sentence.strip()))
            has_procedure_kw = any(kw in lower for kw in procedure_keywords)
            
            if starts_action or starts_number or has_procedure_kw:
                current_procedure.append(sentence)
            elif current_procedure and len(sentence) < 100:
                current_procedure.append(sentence)
            else:
                if len(current_procedure) >= 2:
                    procedures.append("\n".join(current_procedure))
                current_procedure = []
        
        if len(current_procedure) >= 2:
            procedures.append("\n".join(current_procedure))
        
        return procedures[:15]
    
    def detect_examples(self, content: str) -> List[str]:
        """Detect examples by finding explanatory sections."""
        sentences = self.extract_sentences(content)
        examples = []
        
        example_keywords = ["such as", "like", "for instance", "for example", "illustrated",
                          "shown in", "demonstrated", "case of", "instance"]
        
        for i, sentence in enumerate(sentences):
            if any(kw in sentence.lower() for kw in example_keywords):
                example_context = [sentence]
                
                if i > 0 and len(sentences[i-1]) < 150:
                    example_context.insert(0, sentences[i-1])
                
                if i < len(sentences) - 1 and len(sentences[i+1]) < 150:
                    example_context.append(sentences[i+1])
                
                examples.append(" ".join(example_context))
        
        return examples[:15]
    
    def compute_tfidf_vectors(self, documents: Dict[str, str]) -> Tuple:
        """Compute TF-IDF vectors for all documents."""
        vectorizer = TfidfVectorizer(max_features=100, stop_words="english", lowercase=True)
        
        try:
            vectors = vectorizer.fit_transform(documents.values())
            doc_names = list(documents.keys())
            return vectors, doc_names
        except Exception:
            return None, []
    
    def extract_keywords(self, content: str, max_keywords: int = 25) -> List[str]:
        """Extract keywords using TF-IDF."""
        sentences = self.extract_sentences(content)
        
        if not sentences:
            return []
        
        try:
            vectorizer = TfidfVectorizer(max_features=max_keywords, stop_words="english", lowercase=True)
            vectorizer.fit_transform(sentences)
            keywords = vectorizer.get_feature_names_out().tolist()
            return keywords
        except Exception:
            # Fallback: word frequency
            all_words = []
            for sentence in sentences:
                words = re.findall(r"\b\w+\b", sentence.lower())
                all_words.extend([w for w in words if len(w) > 3 and w not in self.stop_words])
            
            word_freq = Counter(all_words)
            return [word for word, _ in word_freq.most_common(max_keywords)]
    
    def generate_semantic_summary(self, content: str, max_sentences: int = 3) -> str:
        """Generate summary using TF-IDF sentence scoring."""
        sentences = self.extract_sentences(content)
        
        if not sentences:
            return content[:200] + "..." if len(content) > 200 else content
        
        try:
            vectorizer = TfidfVectorizer(lowercase=True, stop_words="english")
            tfidf_matrix = vectorizer.fit_transform(sentences)
            
            sentence_scores = np.array(tfidf_matrix.sum(axis=1)).flatten()
            
            top_indices = sentence_scores.argsort()[-max_sentences:][::-1]
            top_indices = sorted(top_indices)
            
            summary_sentences = [sentences[i] for i in top_indices]
            return " ".join(summary_sentences)
        
        except Exception:
            return " ".join(sentences[:max_sentences])


class MarkdownStructurer:
    """Structure Markdown documents with semantic extraction for knowledge bases."""
    
    def __init__(self, config: PipelineConfig):
        """Initialize structurer."""
        self.config = config
        self.logger = get_pipeline_logger(config.logs_folder, config.log_level)
        self.extractor = SemanticExtractor()
        self.all_documents: Dict[str, str] = {}
        self.all_structures: Dict[str, DocumentStructure] = {}
    
    def extract_title(self, content: str) -> str:
        """Extract document title from first markdown header or content."""
        lines = content.split("\n")
        
        for line in lines:
            if line.startswith("# "):
                return line.replace("# ", "").strip()
        
        for line in lines:
            if line.strip() and not line.startswith("#"):
                return line.strip()[:100]
        
        return "Untitled Document"
    
    def build_outline(self, content: str) -> str:
        """Build hierarchical outline from markdown headers."""
        lines = content.split("\n")
        outline_items = []
        
        for line in lines:
            match = re.match(r"^(#{1,6})\s+(.+)$", line)
            if match:
                level = len(match.group(1))
                title = match.group(2).strip()
                indent = "  " * (level - 1)
                outline_items.append(f"{indent}- {title}")
        
        return "\n".join(outline_items) if outline_items else "No structure detected."
    
    def extract_main_topics(self, content: str) -> List[str]:
        """Extract main topics from level-2 headers."""
        lines = content.split("\n")
        topics = []
        
        for line in lines:
            if line.startswith("## "):
                topic = line.replace("## ", "").strip()
                if topic and topic not in topics:
                    topics.append(topic)
        
        return topics[:20]
    
    def extract_faqs(self, content: str) -> List[str]:
        """Extract FAQ content using semantic markers."""
        sentences = self.extractor.extract_sentences(content)
        faqs = []
        current_qa = []
        
        for sentence in sentences:
            if any(x in sentence.lower() for x in ["faq", "frequently asked", "question"]):
                if current_qa:
                    faqs.append("\n".join(current_qa))
                current_qa = [sentence]
            elif current_qa:
                current_qa.append(sentence)
        
        if current_qa:
            faqs.append("\n".join(current_qa))
        
        return faqs[:20]
    
    def extract_references_non_bib(self, content: str) -> List[str]:
        """Extract references that are NOT bibliography/citations."""
        sentences = self.extractor.extract_sentences(content)
        references = []
        
        for sentence in sentences:
            if any(x in sentence.lower() for x in ["bibliography", "isbn", "doi", "et al", "http"]):
                continue
            
            if any(x in sentence.lower() for x in ["see section", "refer to", "mentioned in"]):
                references.append(sentence[:100])
        
        return list(set(references))[:15]
    
    def structure_content(self, content: str, doc_title: str = "") -> DocumentStructure:
        """Structure content using semantic extraction."""
        title = self.extract_title(content)
        
        concepts = self.extractor.extract_concepts(content)
        definitions = self.extractor.detect_definitions(content)
        rules = self.extractor.detect_rules(content)
        procedures = self.extractor.detect_procedures(content)
        examples = self.extractor.detect_examples(content)
        keywords = self.extractor.extract_keywords(content)
        summary = self.extractor.generate_semantic_summary(content)
        faqs = self.extract_faqs(content)
        references = self.extract_references_non_bib(content)
        
        if doc_title:
            self.all_documents[doc_title] = content
        
        structure = DocumentStructure(
            title=title,
            summary=summary,
            outline=self.build_outline(content),
            main_topics=self.extract_main_topics(content),
            concepts=concepts,
            definitions=definitions,
            rules=rules,
            procedures=procedures,
            faqs=faqs,
            examples=examples,
            keywords=keywords,
            references=references,
            raw_content=content
        )
        
        if doc_title:
            self.all_structures[doc_title] = structure
        
        return structure
    
    def compute_cross_references(self) -> None:
        """Compute cross-references using TF-IDF similarity."""
        if not self.all_documents or len(self.all_documents) < 2:
            return
        
        vectors, doc_names = self.extractor.compute_tfidf_vectors(self.all_documents)
        
        if vectors is None or len(doc_names) < 2:
            return
        
        similarity_matrix = cosine_similarity(vectors)
        
        for i, doc_name in enumerate(doc_names):
            if doc_name not in self.all_structures:
                continue
            
            similarities = []
            for j, other_name in enumerate(doc_names):
                if i != j:
                    score = float(similarity_matrix[i][j])
                    similarities.append((other_name, score))
            
            similarities.sort(key=lambda x: x[1], reverse=True)
            self.all_structures[doc_name].cross_references = similarities[:10]
    
    def format_structured_markdown(self, structure: DocumentStructure) -> str:
        """Format structure to Markdown optimized for Claude Skills."""
        sections = [f"# {structure.title}\n"]
        
        if structure.summary:
            sections.append("## Summary\n")
            sections.append(f"{structure.summary}\n")
        
        if structure.outline and structure.outline != "No structure detected.":
            sections.append("## Document Outline\n")
            sections.append("```\n")
            sections.append(structure.outline)
            sections.append("\n```\n")
        
        if structure.main_topics:
            sections.append("## Main Topics\n")
            for topic in structure.main_topics:
                sections.append(f"- {topic}\n")
            sections.append("")
        
        if structure.concepts:
            sections.append("## Core Concepts\n")
            for concept in structure.concepts[:15]:
                sections.append(f"- {concept}\n")
            sections.append("")
        
        if structure.definitions:
            sections.append("## Definitions & Glossary\n")
            for term, definition in sorted(structure.definitions.items())[:25]:
                sections.append(f"- **{term}**: {definition}\n")
            sections.append("")
        
        if structure.rules:
            sections.append("## Rules & Recommendations\n")
            for rule in structure.rules:
                sections.append(f"- {rule}\n")
            sections.append("")
        
        if structure.procedures:
            sections.append("## Procedures & Workflows\n")
            for i, proc in enumerate(structure.procedures, 1):
                sections.append(f"### Procedure {i}\n")
                sections.append(f"{proc}\n")
            sections.append("")
        
        if structure.examples:
            sections.append("## Examples\n")
            for i, ex in enumerate(structure.examples, 1):
                sections.append(f"### Example {i}\n")
                sections.append(f"{ex}\n")
            sections.append("")
        
        if structure.faqs:
            sections.append("## Frequently Asked Questions\n")
            for faq in structure.faqs:
                sections.append(f"{faq}\n")
            sections.append("")
        
        if structure.keywords:
            sections.append("## Keywords\n")
            sections.append(", ".join(structure.keywords[:20]))
            sections.append("\n")
        
        if structure.references:
            sections.append("## References\n")
            for ref in structure.references:
                sections.append(f"- {ref}\n")
            sections.append("")
        
        if structure.cross_references:
            sections.append("## Related Documents (by Semantic Similarity)\n")
            for doc_title, similarity_score in structure.cross_references:
                sections.append(f"- **{doc_title}** (similarity: {similarity_score:.2%})\n")
            sections.append("")
        
        sections.append("## Full Content\n")
        sections.append(structure.raw_content)
        
        return "\n".join(sections)
    
    def structure_file(self, source_file: Path, target_file: Path) -> bool:
        """Structure a single Markdown file."""
        try:
            content = source_file.read_text(encoding="utf-8")
            doc_title = source_file.stem
            structure = self.structure_content(content, doc_title)
            formatted = self.format_structured_markdown(structure)
            
            target_file.parent.mkdir(parents=True, exist_ok=True)
            target_file.write_text(formatted, encoding="utf-8")
            
            relative_source = source_file.relative_to(self.config.clean_markdown_folder)
            relative_target = target_file.relative_to(self.config.output_base)
            
            stats = (
                f"{len(structure.concepts)} concepts, "
                f"{len(structure.definitions)} definitions, "
                f"{len(structure.rules)} rules"
            )
            
            self.logger.log_conversion(
                f"[OK] Semantic extraction: {relative_source} -> {relative_target} ({stats})"
            )
            
            return True
        
        except Exception as e:
            self.logger.log_error(f"Failed to structure {source_file}: {e}")
            return False
    
    def structure_recursive(self) -> tuple[int, int]:
        """
        Recursively structure all Markdown files with semantic extraction.
        
        Returns:
            Tuple of (successful_structures, failed_structures)
        """
        success_count = 0
        failed_count = 0
        
        self.logger.log_info(f"Starting semantic knowledge extraction from: {self.config.clean_markdown_folder}")
        
        files_to_structure: List[Path] = []
        
        for source_file in self.config.clean_markdown_folder.rglob("*.md"):
            relative_path = source_file.relative_to(self.config.clean_markdown_folder)
            target_file = self.config.structured_folder / relative_path
            
            if self.config.force_overwrite or not target_file.exists():
                files_to_structure.append(source_file)
        
        total_files = len(files_to_structure)
        self.logger.log_info(f"Found {total_files} files for semantic extraction")
        
        print("  [Pass 1/2] Extracting semantic knowledge from documents...")
        for idx, source_file in enumerate(files_to_structure, 1):
            relative_path = source_file.relative_to(self.config.clean_markdown_folder)
            print(f"    [{idx}/{total_files}] {relative_path}")
            
            target_file = self.config.structured_folder / relative_path
            
            if self.structure_file(source_file, target_file):
                success_count += 1
            else:
                failed_count += 1
        
        if success_count > 0:
            print("  [Pass 2/2] Computing semantic cross-references...")
            self.compute_cross_references()
            
            for source_file in files_to_structure:
                doc_title = source_file.stem
                if doc_title in self.all_structures:
                    relative_path = source_file.relative_to(self.config.clean_markdown_folder)
                    target_file = self.config.structured_folder / relative_path
                    
                    structure = self.all_structures[doc_title]
                    formatted = self.format_structured_markdown(structure)
                    target_file.write_text(formatted, encoding="utf-8")
        
        self.logger.log_info(
            f"Semantic extraction complete: {success_count} succeeded, {failed_count} failed"
        )
        
        return success_count, failed_count
