import os
import re
import spacy
import torch
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from sentence_transformers import SentenceTransformer, util
from transformers import pipeline
import dateparser
from rapidfuzz import fuzz, process
import numpy as np


class AdvancedPerceptionModule:
    """
    Enhanced perception module focusing on:
    1. NLU & Intent Recognition
    2. Entity Extraction
    3. Temporal & Context Awareness
    4. Preference Profiling & User State
    5. Constraint & Filter Parsing
    6. Semantic Understanding
    """
    
    def __init__(self, hf_token: str = None):
        self.hf_token = hf_token
        
        # Initialize NLP models
        print("🔧 Initializing Advanced Perception Module...")
        self._setup_nlp_models()
        self._load_gaming_knowledge_base()
        
        # User state tracking
        self.user_profile = {
            "explicit_preferences": {},
            "implicit_preferences": {},
            "constraints": {},
            "interaction_history": [],
            "sentiment_history": []
        }
        
        # Context window
        self.context_window = []
        self.max_context_length = 5
        
        print("✅ Advanced Perception Module Ready!")
    
    def _setup_nlp_models(self):
        """Initialize all NLP models"""
        # 1. spaCy for entity extraction and NER
        try:
            self.nlp = spacy.load("en_core_web_sm")
            print("✅ spaCy model loaded")
        except:
            print("⚠️ spaCy model not found. Run: python -m spacy download en_core_web_sm")
            self.nlp = None
        
        # 2. Intent classifier (zero-shot classification)
        try:
            self.intent_classifier = pipeline(
                "zero-shot-classification",
                model="facebook/bart-large-mnli",
                device=0 if torch.cuda.is_available() else -1
            )
            print("✅ Intent classifier loaded")
        except Exception as e:
            print(f"⚠️ Intent classifier failed: {e}")
            self.intent_classifier = None
        
        # 3. Sentiment analyzer
        try:
            self.sentiment_analyzer = pipeline(
                "sentiment-analysis",
                model="distilbert-base-uncased-finetuned-sst-2-english",
                device=0 if torch.cuda.is_available() else -1
            )
            print("✅ Sentiment analyzer loaded")
        except Exception as e:
            print(f"⚠️ Sentiment analyzer failed: {e}")
            self.sentiment_analyzer = None
        
        # 4. Semantic embeddings
        self.embedder = SentenceTransformer('all-MiniLM-L6-v2')
        print("✅ Semantic embedder loaded")
    
    def _load_gaming_knowledge_base(self):
        """Load gaming domain knowledge for entity extraction"""
        
        # Game genres (hierarchical)
        self.genres = {
            "rpg": ["rpg", "role-playing", "jrpg", "crpg", "action rpg", "tactical rpg"],
            "fps": ["fps", "first-person shooter", "shooter"],
            "strategy": ["strategy", "rts", "real-time strategy", "turn-based strategy", "4x", "grand strategy"],
            "action": ["action", "hack and slash", "beat em up", "platformer"],
            "adventure": ["adventure", "point and click", "visual novel"],
            "simulation": ["simulation", "sim", "life sim", "farming sim", "city builder"],
            "puzzle": ["puzzle", "puzzle platformer", "match-3"],
            "sports": ["sports", "racing", "football", "soccer", "basketball"],
            "horror": ["horror", "survival horror", "psychological horror"],
            "indie": ["indie", "independent"],
            "roguelike": ["roguelike", "roguelite", "rogue-like"],
            "moba": ["moba", "multiplayer online battle arena"],
            "mmo": ["mmo", "mmorpg", "massively multiplayer"],
            "fighting": ["fighting", "brawler", "arena fighter"],
            "stealth": ["stealth", "tactical stealth"]
        }
        
        # Platforms
        self.platforms = {
            "pc": ["pc", "windows", "mac", "linux", "steam", "epic games"],
            "playstation": ["playstation", "ps5", "ps4", "ps3", "playstation 5", "playstation 4"],
            "xbox": ["xbox", "xbox series x", "xbox series s", "xbox one"],
            "nintendo": ["nintendo", "switch", "nintendo switch"],
            "mobile": ["mobile", "android", "ios", "iphone", "ipad"],
            "vr": ["vr", "virtual reality", "oculus", "psvr", "quest"]
        }
        
        # Gameplay styles
        self.gameplay_styles = {
            "story-driven": ["story", "narrative", "story-driven", "story-rich", "plot"],
            "open-world": ["open world", "open-world", "sandbox", "exploration"],
            "linear": ["linear", "level-based", "mission-based"],
            "multiplayer": ["multiplayer", "co-op", "cooperative", "online", "pvp"],
            "single-player": ["single player", "single-player", "solo"],
            "fast-paced": ["fast", "fast-paced", "action-packed", "intense"],
            "relaxing": ["relaxing", "chill", "calm", "peaceful", "cozy"],
            "challenging": ["challenging", "difficult", "hard", "hardcore", "souls-like", "soulslike"],
            "casual": ["casual", "easy", "beginner-friendly"],
            "competitive": ["competitive", "esports", "ranked"],
            "replayable": ["replayable", "replay value", "roguelike", "procedural"]
        }
        
        # Themes
        self.themes = {
            "fantasy": ["fantasy", "medieval", "magic", "dragons", "elves"],
            "sci-fi": ["sci-fi", "science fiction", "space", "futuristic", "cyberpunk"],
            "horror": ["horror", "scary", "creepy", "zombies"],
            "realistic": ["realistic", "real", "authentic", "simulation"],
            "cartoon": ["cartoon", "stylized", "anime", "cel-shaded"],
            "dark": ["dark", "grim", "gritty", "mature"],
            "wholesome": ["wholesome", "cute", "family-friendly", "cozy"]
        }
        
        # Moods/intents
        self.moods = {
            "relaxing": ["relax", "unwind", "chill", "destress"],
            "challenging": ["challenge", "difficult", "test skills"],
            "social": ["play with friends", "co-op", "multiplayer"],
            "immersive": ["immersive", "deep", "get lost in"],
            "quick": ["quick", "short", "bite-sized", "casual session"]
        }
        
        # Constraints keywords
        self.constraint_keywords = {
            "price": ["under", "less than", "cheaper than", "budget", "free", "cost"],
            "time": ["short", "long", "hours", "minutes", "campaign length"],
            "difficulty": ["easy", "hard", "difficult", "challenging", "beginner"],
            "age": ["kid-friendly", "mature", "family", "appropriate for"],
            "negative": ["not", "no", "without", "avoid", "don't like", "hate"]
        }
        
        # Create embeddings for fuzzy matching
        self._create_entity_embeddings()
    
    def _create_entity_embeddings(self):
        """Pre-compute embeddings for all entities"""
        self.entity_embeddings = {}
        
        all_entities = {}
        all_entities.update(self.genres)
        all_entities.update(self.platforms)
        all_entities.update(self.gameplay_styles)
        all_entities.update(self.themes)
        
        for category, terms in all_entities.items():
            embeddings = [self.embedder.encode(term) for term in terms]
            self.entity_embeddings[category] = {
                "terms": terms,
                "embeddings": embeddings
            }
    
    # ============================================================================
    # MAIN PERCEPTION FUNCTION
    # ============================================================================
    
    def perceive(self, user_input: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Enhanced perception with 6 core capabilities:
        1. NLU & Intent Recognition
        2. Entity Extraction
        3. Temporal & Context Awareness
        4. Preference Profiling
        5. Constraint Parsing
        6. Semantic Understanding
        """
        
        print(f"\n{'='*60}")
        print(f"👁️ PERCEIVING: {user_input}")
        print(f"{'='*60}")
        
        # Preprocess input
        cleaned_input = self._preprocess_input(user_input)
        
        # 1. NLU & Intent Recognition
        intent_data = self._recognize_intent(cleaned_input)
        print(f"🎯 Intent: {intent_data['primary_intent']} (confidence: {intent_data['confidence']:.2f})")
        
        # 2. Entity Extraction
        entities = self._extract_entities(cleaned_input, user_input)
        print(f"🏷️ Entities: {entities}")
        
        # 3. Temporal & Context Awareness
        temporal_context = self._analyze_temporal_context(cleaned_input)
        conversational_context = self._get_conversational_context()
        print(f"⏰ Temporal: {temporal_context}")
        
        # 4. Preference Profiling & User State
        self._update_user_profile(entities, intent_data)
        user_state = self._get_user_state()
        print(f"👤 User State: {user_state}")
        
        # 5. Constraint & Filter Parsing
        constraints = self._parse_constraints(cleaned_input, entities)
        print(f"🔒 Constraints: {constraints}")
        
        # 6. Semantic Understanding
        semantic_features = self._extract_semantic_features(cleaned_input)
        print(f"🧠 Semantic Features: {semantic_features}")
        
        # Build comprehensive perception data
        perception_data = {
            "user_query": user_input,
            "cleaned_query": cleaned_input,
            "timestamp": datetime.now().isoformat(),
            
            # 1. Intent
            "intent": intent_data,
            
            # 2. Entities
            "entities": entities,
            
            # 3. Context
            "temporal_context": temporal_context,
            "conversational_context": conversational_context,
            
            # 4. User state
            "user_profile": user_state,
            
            # 5. Constraints
            "constraints": constraints,
            
            # 6. Semantic
            "semantic_features": semantic_features,
            
            # Additional metadata
            "sentiment": self._analyze_sentiment(cleaned_input),
            "ambiguity_score": self._calculate_ambiguity(entities, constraints),
            "needs_clarification": self._needs_clarification(entities, constraints, intent_data)
        }
        
        # Update context window
        self._update_context_window(perception_data)
        
        print(f"{'='*60}\n")
        
        return perception_data
    
    # ============================================================================
    # 1. NLU & INTENT RECOGNITION
    # ============================================================================
    
    def _recognize_intent(self, text: str) -> Dict[str, Any]:
        """Classify user intent using zero-shot classification"""
        
        candidate_intents = [
            "recommend a game",
            "compare games",
            "ask for information",
            "refine previous recommendation",
            "provide feedback",
            "ask why recommended",
            "general conversation"
        ]
        
        if self.intent_classifier:
            try:
                result = self.intent_classifier(text, candidate_intents)
                return {
                    "primary_intent": result['labels'][0],
                    "confidence": result['scores'][0],
                    "all_intents": dict(zip(result['labels'], result['scores']))
                }
            except:
                pass
        
        # Fallback: rule-based intent recognition
        return self._fallback_intent_recognition(text)
    
    def _fallback_intent_recognition(self, text: str) -> Dict[str, Any]:
        """Rule-based intent recognition as fallback"""
        text_lower = text.lower()
        
        if any(word in text_lower for word in ["recommend", "suggest", "want", "looking for", "need"]):
            return {"primary_intent": "recommend a game", "confidence": 0.8, "all_intents": {}}
        elif any(word in text_lower for word in ["compare", "versus", "vs", "difference"]):
            return {"primary_intent": "compare games", "confidence": 0.75, "all_intents": {}}
        elif any(word in text_lower for word in ["why", "explain", "reason"]):
            return {"primary_intent": "ask why recommended", "confidence": 0.7, "all_intents": {}}
        elif any(word in text_lower for word in ["like", "love", "hate", "dislike"]):
            return {"primary_intent": "provide feedback", "confidence": 0.7, "all_intents": {}}
        elif any(word in text_lower for word in ["different", "else", "another", "more"]):
            return {"primary_intent": "refine previous recommendation", "confidence": 0.7, "all_intents": {}}
        else:
            return {"primary_intent": "recommend a game", "confidence": 0.5, "all_intents": {}}
    
    # ============================================================================
    # 2. ENTITY EXTRACTION
    # ============================================================================
    
    def _extract_entities(self, cleaned_text: str, original_text: str) -> Dict[str, List[str]]:
        """Extract game-specific entities using NER + fuzzy matching + semantic similarity"""
        
        entities = {
            "genres": [],
            "platforms": [],
            "gameplay_styles": [],
            "themes": [],
            "moods": [],
            "game_titles": [],
            "specific_games": []
        }
        
        text_lower = cleaned_text.lower()
        
        # Extract using keyword matching with fuzzy logic
        entities["genres"] = self._fuzzy_match_entities(text_lower, self.genres)
        entities["platforms"] = self._fuzzy_match_entities(text_lower, self.platforms)
        entities["gameplay_styles"] = self._fuzzy_match_entities(text_lower, self.gameplay_styles)
        entities["themes"] = self._fuzzy_match_entities(text_lower, self.themes)
        entities["moods"] = self._fuzzy_match_entities(text_lower, self.moods)
        
        # Extract using spaCy NER for game titles
        if self.nlp:
            doc = self.nlp(original_text)
            for ent in doc.ents:
                if ent.label_ in ["PRODUCT", "WORK_OF_ART", "ORG"]:
                    entities["game_titles"].append(ent.text)
        
        # Semantic matching for implicit preferences
        entities["semantic_matches"] = self._semantic_entity_matching(cleaned_text)
        
        return entities
    
    def _fuzzy_match_entities(self, text: str, entity_dict: Dict[str, List[str]]) -> List[str]:
        """Match entities using fuzzy string matching"""
        matched = []
        
        for category, terms in entity_dict.items():
            for term in terms:
                # Exact match
                if term in text:
                    if category not in matched:
                        matched.append(category)
                    break
                # Fuzzy match (85% similarity threshold)
                elif fuzz.partial_ratio(term, text) > 85:
                    if category not in matched:
                        matched.append(category)
                    break
        
        return matched
    
    def _semantic_entity_matching(self, text: str) -> Dict[str, float]:
        """Use embeddings to find semantically similar entities"""
        query_embedding = self.embedder.encode(text)
        semantic_matches = {}
        
        for category, data in self.entity_embeddings.items():
            similarities = [
                util.cos_sim(query_embedding, emb).item()
                for emb in data["embeddings"]
            ]
            max_sim = max(similarities)
            
            if max_sim > 0.5:  # Threshold for semantic relevance
                best_match_idx = similarities.index(max_sim)
                semantic_matches[category] = {
                    "term": data["terms"][best_match_idx],
                    "similarity": max_sim
                }
        
        return semantic_matches
    
    # ============================================================================
    # 3. TEMPORAL & CONTEXT AWARENESS
    # ============================================================================
    
    def _analyze_temporal_context(self, text: str) -> Dict[str, Any]:
        """Extract temporal information and context"""
        
        temporal_info = {
            "time_references": [],
            "recency_preference": None,
            "release_period": None,
            "session_timing": None
        }
        
        text_lower = text.lower()
        
        # Detect recency preferences
        if any(word in text_lower for word in ["new", "recent", "latest", "2024", "2025"]):
            temporal_info["recency_preference"] = "new"
        elif any(word in text_lower for word in ["old", "classic", "retro", "90s", "2000s"]):
            temporal_info["recency_preference"] = "classic"
        
        # Detect session timing preferences
        if any(word in text_lower for word in ["quick", "short", "5 minutes", "lunch break"]):
            temporal_info["session_timing"] = "short"
        elif any(word in text_lower for word in ["long", "epic", "campaign", "hours"]):
            temporal_info["session_timing"] = "long"
        
        # Extract specific dates/times using dateparser
        try:
            parsed_date = dateparser.parse(text, settings={'PREFER_DATES_FROM': 'future'})
            if parsed_date:
                temporal_info["time_references"].append(parsed_date.isoformat())
        except:
            pass
        
        return temporal_info
    
    def _get_conversational_context(self) -> Dict[str, Any]:
        """Retrieve relevant context from previous interactions"""
        
        if not self.context_window:
            return {"previous_queries": [], "previous_entities": [], "conversation_flow": "new"}
        
        # Get recent context
        recent_contexts = self.context_window[-3:]
        
        # Extract previous entities
        previous_entities = []
        for ctx in recent_contexts:
            previous_entities.extend(ctx.get("entities", {}).get("genres", []))
            previous_entities.extend(ctx.get("entities", {}).get("themes", []))
        
        # Determine conversation flow
        intents = [ctx.get("intent", {}).get("primary_intent") for ctx in recent_contexts]
        if "refine previous recommendation" in intents:
            flow = "refinement"
        elif all(i == "recommend a game" for i in intents):
            flow = "exploration"
        else:
            flow = "mixed"
        
        return {
            "previous_queries": [ctx.get("user_query") for ctx in recent_contexts],
            "previous_entities": list(set(previous_entities)),
            "conversation_flow": flow,
            "interaction_count": len(self.context_window)
        }
    
    def _update_context_window(self, perception_data: Dict[str, Any]):
        """Add current perception to context window"""
        self.context_window.append(perception_data)
        
        # Keep only recent context
        if len(self.context_window) > self.max_context_length:
            self.context_window.pop(0)
    
    # ============================================================================
    # 4. PREFERENCE PROFILING & USER STATE
    # ============================================================================
    
    def _update_user_profile(self, entities: Dict[str, List[str]], intent_data: Dict[str, Any]):
        """Update user preference profile based on current interaction"""
        
        # Update explicit preferences (directly mentioned)
        for category, values in entities.items():
            if values and category not in ["game_titles", "semantic_matches"]:
                if category not in self.user_profile["explicit_preferences"]:
                    self.user_profile["explicit_preferences"][category] = {}
                
                for value in values:
                    self.user_profile["explicit_preferences"][category][value] = \
                        self.user_profile["explicit_preferences"][category].get(value, 0) + 1
        
        # Track interaction
        self.user_profile["interaction_history"].append({
            "timestamp": datetime.now().isoformat(),
            "intent": intent_data.get("primary_intent"),
            "entities": entities
        })
    
    def _get_user_state(self) -> Dict[str, Any]:
        """Get current user state summary"""
        
        # Calculate top preferences
        top_genres = []
        if "genres" in self.user_profile["explicit_preferences"]:
            top_genres = sorted(
                self.user_profile["explicit_preferences"]["genres"].items(),
                key=lambda x: x[1],
                reverse=True
            )[:3]
        
        return {
            "total_interactions": len(self.user_profile["interaction_history"]),
            "top_preferences": {
                "genres": [g[0] for g in top_genres],
            },
            "engagement_level": self._calculate_engagement_level()
        }
    
    def _calculate_engagement_level(self) -> str:
        """Calculate user engagement based on interaction patterns"""
        interaction_count = len(self.user_profile["interaction_history"])
        
        if interaction_count == 0:
            return "new_user"
        elif interaction_count < 3:
            return "exploring"
        elif interaction_count < 10:
            return "engaged"
        else:
            return "power_user"
    
    # ============================================================================
    # 5. CONSTRAINT & FILTER PARSING
    # ============================================================================
    
    def _parse_constraints(self, text: str, entities: Dict[str, List[str]]) -> Dict[str, Any]:
        """Parse constraints and filters from user input"""
        
        constraints = {
            "hard_constraints": {},
            "soft_constraints": {},
            "negative_constraints": [],
            "comparative_constraints": []
        }
        
        text_lower = text.lower()
        
        # Price constraints
        price_match = re.search(r'under\s*\$?(\d+)|less than\s*\$?(\d+)|cheaper than\s*\$?(\d+)', text_lower)
        if price_match:
            price = int([g for g in price_match.groups() if g][0])
            constraints["hard_constraints"]["max_price"] = price
        
        if "free" in text_lower:
            constraints["hard_constraints"]["max_price"] = 0
        
        # Time/length constraints
        if any(word in text_lower for word in ["short", "quick", "under 10 hours"]):
            constraints["soft_constraints"]["game_length"] = "short"
        elif any(word in text_lower for word in ["long", "epic", "100+ hours"]):
            constraints["soft_constraints"]["game_length"] = "long"
        
        # Difficulty constraints
        if any(word in text_lower for word in ["easy", "beginner", "casual"]):
            constraints["soft_constraints"]["difficulty"] = "easy"
        elif any(word in text_lower for word in ["hard", "difficult", "challenging", "hardcore"]):
            constraints["soft_constraints"]["difficulty"] = "hard"
        
        # Negative constraints (what to avoid)
        not_patterns = re.findall(r'not\s+(\w+)|no\s+(\w+)|without\s+(\w+)|avoid\s+(\w+)', text_lower)
        for match in not_patterns:
            for word in match:
                if word:
                    constraints["negative_constraints"].append(word)
        
        # Platform constraints (hard requirement)
        if entities.get("platforms"):
            constraints["hard_constraints"]["platforms"] = entities["platforms"]
        
        # Comparative constraints ("like X but Y")
        if "like" in text_lower and "but" in text_lower:
            constraints["comparative_constraints"].append({
                "type": "similar_but_different",
                "reference": text_lower.split("like")[1].split("but")[0].strip()
            })
        
        return constraints
    
    # ============================================================================
    # 6. SEMANTIC UNDERSTANDING
    # ============================================================================
    
    def _extract_semantic_features(self, text: str) -> Dict[str, Any]:
        """Extract high-level semantic features from text"""
        
        # Generate embedding for the entire query
        query_embedding = self.embedder.encode(text)
        
        # Identify semantic clusters
        semantic_features = {
            "query_embedding": query_embedding.tolist(),  # For storage/comparison
            "semantic_categories": [],
            "implied_preferences": [],
            "emotional_tone": self._detect_emotional_tone(text)
        }
        
        text_lower = text.lower()
        
        # Detect implied preferences through semantic patterns
        if any(word in text_lower for word in ["after work", "relax", "unwind", "destress"]):
            semantic_features["implied_preferences"].append("low_stress")
            semantic_features["semantic_categories"].append("relaxation_context")
        
        if any(word in text_lower for word in ["friends", "together", "group"]):
            semantic_features["implied_preferences"].append("multiplayer")
            semantic_features["semantic_categories"].append("social_context")
        
        if any(word in text_lower for word in ["something different", "new experience", "never played"]):
            semantic_features["implied_preferences"].append("novelty_seeking")
            semantic_features["semantic_categories"].append("exploration_context")
        
        return semantic_features
    
    def _detect_emotional_tone(self, text: str) -> str:
        """Detect emotional tone of the query"""
        text_lower = text.lower()
        
        if any(word in text_lower for word in ["love", "amazing", "best", "favorite"]):
            return "enthusiastic"
        elif any(word in text_lower for word in ["bored", "tired", "meh", "whatever"]):
            return "disengaged"
        elif any(word in text_lower for word in ["need", "must", "looking for"]):
            return "purposeful"
        else:
            return "neutral"
    
    # ============================================================================
    # HELPER FUNCTIONS
    # ============================================================================
    
    def _preprocess_input(self, text: str) -> str:
        """Clean and normalize input text"""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        # Expand contractions
        contractions = {
            "i'm": "i am",
            "don't": "do not",
            "can't": "cannot",
            "won't": "will not",
            "i'd": "i would"
        }
        for contraction, expansion in contractions.items():
            text = text.replace(contraction, expansion)
        
        return text
    
    def _analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """Analyze sentiment of user input"""
        if self.sentiment_analyzer:
            try:
                result = self.sentiment_analyzer(text)[0]
                return {
                    "label": result['label'],
                    "score": result['score']
                }
            except:
                pass
        
        return {"label": "NEUTRAL", "score": 0.5}
    
    def _calculate_ambiguity(self, entities: Dict, constraints: Dict) -> float:
        """Calculate how ambiguous the query is"""
        ambiguity_score = 1.0
        
        # Reduce ambiguity for each piece of information
        total_entities = sum(len(v) for v in entities.values() if isinstance(v, list))
        total_constraints = len(constraints.get("hard_constraints", {})) + len(constraints.get("soft_constraints", {}))
        
        info_pieces = total_entities + total_constraints
        
        # More information = less ambiguity
        if info_pieces == 0:
            ambiguity_score = 1.0
        elif info_pieces < 3:
            ambiguity_score = 0.7
        elif info_pieces < 5:
            ambiguity_score = 0.4
        else:
            ambiguity_score = 0.2
        
        return ambiguity_score
    
    def _needs_clarification(self, entities: Dict, constraints: Dict, intent_data: Dict) -> bool:
        """Determine if clarification is needed"""
        ambiguity = self._calculate_ambiguity(entities, constraints)
        confidence = intent_data.get("confidence", 0)
        
        # Need clarification if high ambiguity or low confidence
        return ambiguity > 0.7 or confidence < 0.6
    
    def classify_intent(self, text: str) -> str:
        """
        Simple intent classifier wrapper used by analyze_input().
        TODO: replace with a real model call if you want.
        """
        # 🔹 QUICK STUB VERSION (works now, always same intent)
        return "game_recommendation"
    
    def analyze_sentiment(self, text: str):
        """
        Public wrapper used by the agent.
        Internally calls the private _analyze_sentiment().
        """
        return self._analyze_sentiment(text)

    def encode_semantic(self, text: str):
        """
        Public wrapper used by the agent.
        Uses the semantic embedder if available.
        """
        if hasattr(self, "semantic_embedder") and self.semantic_embedder is not None:
            try:
                # most sentence-transformer style models use .encode()
                return self.semantic_embedder.encode(text)
            except Exception as e:
                print(f"⚠️ Semantic encoding failed: {e}")
                return None

        # fallback if something is wrong with the model
        return None
    
    def analyze_input(self, text: str) -> dict:
        """
        High-level perception entry point used by AdvancedGameRecAgent.
        Returns a dictionary with intent, sentiment, and embedding.
        """
        intent = self.classify_intent(text)
        sentiment = self.analyze_sentiment(text)
        embedding = self.encode_semantic(text)

        return {
            "raw_text": text,
            "intent": intent,
            "sentiment": sentiment,
            "embedding": embedding,
        }


# ============================================================================
# TESTING
# ============================================================================

if __name__ == "__main__":
    # Initialize perception module
    hf_token = os.getenv("HF_TOKEN")
    perception = AdvancedPerceptionModule(hf_token=hf_token)
    
    # Test queries
    test_queries = [
        "I want a relaxing RPG to play after work on Nintendo Switch",
        "Recommend me something like The Witcher 3 but less combat-heavy",
        "I'm looking for a challenging roguelike under $20, not horror",
        "What's a good multiplayer game for my friends and me?",
        "I loved Hades, show me something similar",
        "I need a quick game I can play during lunch breaks"
    ]
    
    print("\n" + "="*80)
    print("TESTING ADVANCED PERCEPTION MODULE")
    print("="*80 + "\n")
    
    for query in test_queries:
        result = perception.perceive(query)
        print(f"\n📊 PERCEPTION SUMMARY:")
        print(f"   Intent: {result['intent']['primary_intent']}")
        print(f"   Entities: {result['entities']}")
        print(f"   Constraints: {result['constraints']}")
        print(f"   Needs Clarification: {result['needs_clarification']}")
        print(f"   Ambiguity Score: {result['ambiguity_score']:.2f}")
        print("\n" + "-"*80 + "\n")