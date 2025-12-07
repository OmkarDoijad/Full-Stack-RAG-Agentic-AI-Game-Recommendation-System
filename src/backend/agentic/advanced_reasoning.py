import os
import numpy as np
import math
from typing import List, Dict, Any, Tuple, Optional
from sentence_transformers import SentenceTransformer, util
from collections import defaultdict
import json
from datetime import datetime
from src.backend.vector.search import semantic_search

class AdvancedReasoningEngine:
    """
    Enhanced reasoning module implementing:
    1. Multi-Criteria Decision Making (MCDM)
    2. Similarity Computation & Matching
    3. Multi-factor Ranking Algorithm
    4. Explainable Reasoning & Justification
    5. Context-Aware Reasoning
    6. Goal-Oriented Reasoning
    7. Reasoning Loops & Iterative Refinement
    8. Uncertainty & Confidence Reasoning
    9. Knowledge Graph Reasoning
    10. Comparative & Contrastive Reasoning
    """
    
    def __init__(self, embedder: SentenceTransformer, games_db: List[Dict], game_embeddings: Dict):
        self.embedder = embedder
        self.games_db = games_db
        self.game_embeddings = game_embeddings
        
        # Initialize knowledge graph
        self._build_knowledge_graph()
        
        # MCDM weights (can be adjusted based on context)
        self.default_weights = {
            "semantic_similarity": 0.25,
            "genre_match": 0.20,
            "rating": 0.15,
            "user_preference": 0.15,
            "platform_match": 0.10,
            "gameplay_match": 0.10,
            "constraint_satisfaction": 0.05
        }
        
        print("🧠 Advanced Reasoning Engine Initialized!")

    def _cosine_similarity(self, v1, v2) -> float:
        """
        Small helper: cosine similarity between two vectors.
        Works whether they are lists or numpy/torch tensors.
        """
        if v1 is None or v2 is None:
            return 0.0

        # convert to plain lists if they are tensors/arrays
        if hasattr(v1, "tolist"):
            v1 = v1.tolist()
        if hasattr(v2, "tolist"):
            v2 = v2.tolist()

        dot = sum(float(a) * float(b) for a, b in zip(v1, v2))
        norm1 = math.sqrt(sum(float(a) ** 2 for a in v1)) or 1e-8
        norm2 = math.sqrt(sum(float(b) ** 2 for b in v2)) or 1e-8
        return dot / (norm1 * norm2)

   
    class AdvancedReasoningEngine:
        ...

    def reason_about(
        self,
        user_message: str,
        perception: Dict[str, Any],
        top_k: int = 3,
    ) -> tuple[list[dict], dict]:
        """
        Use semantic search over the `games` table (pgvector) instead of static SAMPLE_GAMES.
        """
        query_text = user_message

        # 1) Call vector DB
        hits: List[Dict[str, Any]] = semantic_search(query_text, top_k=top_k)

        candidate_games: List[Dict[str, Any]] = []
        for row in hits:
            candidate_games.append(
                {
                    "appid": row.get("appid"),
                    "title": row.get("title") or row.get("name", "Unknown game"),
                    "genres": row.get("genres") or row.get("tags") or [],
                    "description": row.get("detailed_description")
                    or row.get("description")
                    or "",
                    "tags": row.get("tags") or row.get("genres") or [],
                }
            )

        reasoning_trace = {
            "query": query_text,
            "num_hits": len(hits),
        }

        return candidate_games, reasoning_trace



    
    def _build_knowledge_graph(self):
        """Build knowledge graph of game relationships"""
        self.knowledge_graph = {
            "genre_relationships": {
                "rpg": ["action rpg", "jrpg", "crpg", "tactical rpg"],
                "action": ["fps", "hack and slash", "platformer", "beat em up"],
                "strategy": ["rts", "turn-based strategy", "4x", "tactical"],
                "indie": ["puzzle", "roguelike", "metroidvania"]
            },
            "theme_relationships": {
                "fantasy": ["medieval", "magic", "dragons"],
                "sci-fi": ["space", "futuristic", "cyberpunk"],
                "horror": ["survival horror", "psychological horror", "zombies"]
            },
            "gameplay_relationships": {
                "story-driven": ["narrative", "cinematic", "choice-based"],
                "open-world": ["exploration", "sandbox", "non-linear"],
                "competitive": ["pvp", "esports", "ranked"]
            },
            "complementary_genres": {
                "rpg": ["simulation", "adventure"],
                "action": ["adventure", "fps"],
                "puzzle": ["platformer", "adventure"]
            }
        }
        
        # Build reverse index for quick lookup
        self.genre_to_parent = {}
        for parent, children in self.knowledge_graph["genre_relationships"].items():
            for child in children:
                self.genre_to_parent[child] = parent
    
    # ============================================================================
    # MAIN REASONING FUNCTION
    # ============================================================================
    
    def reason(self, perception_data: Dict[str, Any], user_profile: Dict = None) -> Dict[str, Any]:
        """
        Enhanced reasoning with all 10 components
        """
        print(f"\n{'='*70}")
        print(f"🧠 REASONING ENGINE ACTIVATED")
        print(f"{'='*70}")
        
        # 6. Goal-Oriented Reasoning: Decompose user's goal
        goals = self._decompose_goals(perception_data)
        print(f"🎯 Goals Identified: {goals}")
        
        # 7. Reasoning Loops & Iterative Refinement
        iteration = 0
        max_iterations = 3
        best_candidates = []
        
        while iteration < max_iterations:
            print(f"\n🔄 Reasoning Iteration {iteration + 1}/{max_iterations}")
            
            # 1. Multi-Criteria Decision Making: Get candidates
            candidates = self._retrieve_candidates(perception_data, goals, iteration)
            
            if not candidates:
                print("⚠️ No candidates found, expanding search...")
                # Relax constraints and try again
                perception_data = self._relax_constraints(perception_data)
                iteration += 1
                continue
            
            # 2. Similarity Computation & Matching
            similarity_scores = self._compute_multi_similarity(candidates, perception_data)
            
            # 3. Multi-factor Ranking Algorithm
            ranked_candidates = self._multi_factor_ranking(
                candidates, 
                similarity_scores, 
                perception_data,
                user_profile
            )
            
            # 8. Uncertainty & Confidence Reasoning
            confidence = self._calculate_confidence(ranked_candidates, perception_data)
            print(f"📊 Confidence Score: {confidence:.2%}")
            
            if confidence > 0.7 or iteration == max_iterations - 1:
                best_candidates = ranked_candidates
                break
            
            # Low confidence: refine and iterate
            print(f"⚠️ Low confidence ({confidence:.2%}), refining...")
            perception_data = self._refine_search_strategy(perception_data, ranked_candidates)
            iteration += 1
        
        # 5. Context-Aware Reasoning: Adjust based on context
        context_adjusted_candidates = self._apply_context_awareness(
            best_candidates, 
            perception_data
        )
        
        # 10. Comparative & Contrastive Reasoning
        comparative_analysis = self._comparative_reasoning(
            context_adjusted_candidates[:5],
            perception_data
        )
        
        # 4. Explainable Reasoning & Justification
        explanations = self._generate_explanations(
            context_adjusted_candidates[:3],
            perception_data,
            similarity_scores,
            comparative_analysis
        )
        
        # 9. Knowledge Graph Reasoning: Find related games
        related_suggestions = self._knowledge_graph_reasoning(
            context_adjusted_candidates[:3],
            perception_data
        )
        
        reasoning_result = {
            "intent": perception_data.get("intent", {}).get("primary_intent", "recommend a game"),
            "goals": goals,
            "top_matches": context_adjusted_candidates[:5],
            "explanations": explanations,
            "comparative_analysis": comparative_analysis,
            "related_suggestions": related_suggestions,
            "confidence": confidence,
            "reasoning_path": self._trace_reasoning_path(perception_data, goals, iteration),
            "strategy": "advanced_multi_criteria",
            "iterations": iteration + 1
        }
        
        print(f"\n✅ Reasoning Complete: {len(context_adjusted_candidates)} candidates ranked")
        print(f"🏆 Top Match: {context_adjusted_candidates[0]['title']} (Score: {context_adjusted_candidates[0]['final_score']:.3f})")
        print(f"{'='*70}\n")
        
        return reasoning_result
    
    # ============================================================================
    # 1. MULTI-CRITERIA DECISION MAKING (MCDM)
    # ============================================================================
    
    def _retrieve_candidates(self, perception_data: Dict, goals: Dict, iteration: int) -> List[Dict]:
        """Retrieve candidate games based on multi-criteria"""
        candidates = []
        
        constraints = perception_data.get("constraints", {})
        hard_constraints = constraints.get("hard_constraints", {})
        entities = perception_data.get("entities", {})
        
        for game in self.games_db:
            # Apply hard constraints first
            if not self._satisfies_hard_constraints(game, hard_constraints):
                continue
            
            # Apply soft filters (can be relaxed in later iterations)
            if iteration == 0:
                # Strict matching in first iteration
                if entities.get("genres") and not any(
                    g.lower() in [genre.lower() for genre in game["genre"]] 
                    for g in entities["genres"]
                ):
                    continue
            
            candidates.append(game)
        
        print(f"   📋 Retrieved {len(candidates)} candidates passing constraints")
        return candidates
    
    def _satisfies_hard_constraints(self, game: Dict, hard_constraints: Dict) -> bool:
        """Check if game satisfies hard constraints"""
        # Platform constraint
        if "platforms" in hard_constraints:
            if not any(p.lower() in [plat.lower() for plat in game["platform"]] 
                      for p in hard_constraints["platforms"]):
                return False
        
        # Price constraint
        if "max_price" in hard_constraints:
            game_price = game.get("price", 60)  # Default to $60 if not specified
            if game_price > hard_constraints["max_price"]:
                return False
        
        # Rating constraint (minimum)
        if "min_rating" in hard_constraints:
            if game.get("rating", 0) < hard_constraints["min_rating"]:
                return False
        
        return True
    
    # ============================================================================
    # 2. SIMILARITY COMPUTATION & MATCHING
    # ============================================================================
    
    def _compute_multi_similarity(self, candidates: List[Dict], perception_data: Dict) -> Dict[str, Dict]:
        """Compute multiple types of similarity scores"""
        query = perception_data.get("user_query", "")
        query_embedding = self.embedder.encode(query)
        entities = perception_data.get("entities", {})
        
        similarity_scores = {}
        
        for game in candidates:
            game_title = game["title"]
            
            # Semantic similarity (embedding-based)
            game_embedding = self.game_embeddings.get(game_title)
            semantic_sim = 0.0
            if game_embedding is not None:
                semantic_sim = util.cos_sim(query_embedding, game_embedding).item()
            
            # Genre similarity
            genre_sim = self._calculate_genre_similarity(
                entities.get("genres", []),
                game["genre"]
            )
            
            # Gameplay style similarity
            gameplay_sim = self._calculate_gameplay_similarity(
                entities.get("gameplay_styles", []),
                game["gameplay_style"]
            )
            
            # Theme similarity
            theme_sim = self._calculate_theme_similarity(
                entities.get("themes", []),
                game["themes"]
            )
            
            similarity_scores[game_title] = {
                "semantic": semantic_sim,
                "genre": genre_sim,
                "gameplay": gameplay_sim,
                "theme": theme_sim,
                "aggregate": (semantic_sim + genre_sim + gameplay_sim + theme_sim) / 4
            }
        
        return similarity_scores
    
    def _calculate_genre_similarity(self, user_genres: List[str], game_genres: List[str]) -> float:
        """Calculate genre overlap with knowledge graph expansion"""
        if not user_genres:
            return 0.5  # Neutral score
        
        # Expand user genres using knowledge graph
        expanded_user_genres = set(g.lower() for g in user_genres)
        for genre in user_genres:
            genre_lower = genre.lower()
            # Add related genres from knowledge graph
            if genre_lower in self.knowledge_graph["genre_relationships"]:
                expanded_user_genres.update(self.knowledge_graph["genre_relationships"][genre_lower])
            # Add complementary genres
            if genre_lower in self.knowledge_graph["complementary_genres"]:
                expanded_user_genres.update(self.knowledge_graph["complementary_genres"][genre_lower])
        
        game_genres_lower = set(g.lower() for g in game_genres)
        
        # Calculate Jaccard similarity
        intersection = len(expanded_user_genres & game_genres_lower)
        union = len(expanded_user_genres | game_genres_lower)
        
        return intersection / union if union > 0 else 0.0
    
    def _calculate_gameplay_similarity(self, user_styles: List[str], game_styles: List[str]) -> float:
        """Calculate gameplay style similarity"""
        if not user_styles:
            return 0.5
        
        user_styles_lower = set(s.lower() for s in user_styles)
        game_styles_lower = set(s.lower() for s in game_styles)
        
        intersection = len(user_styles_lower & game_styles_lower)
        union = len(user_styles_lower | game_styles_lower)
        
        return intersection / union if union > 0 else 0.0
    
    def _calculate_theme_similarity(self, user_themes: List[str], game_themes: List[str]) -> float:
        """Calculate theme similarity"""
        if not user_themes:
            return 0.5
        
        user_themes_lower = set(t.lower() for t in user_themes)
        game_themes_lower = set(t.lower() for t in game_themes)
        
        intersection = len(user_themes_lower & game_themes_lower)
        union = len(user_themes_lower | game_themes_lower)
        
        return intersection / union if union > 0 else 0.0
    
    # ============================================================================
    # 3. MULTI-FACTOR RANKING ALGORITHM
    # ============================================================================
    
    def _multi_factor_ranking(
        self, 
        candidates: List[Dict], 
        similarity_scores: Dict,
        perception_data: Dict,
        user_profile: Dict = None
    ) -> List[Dict]:
        """Multi-criteria ranking with weighted scoring"""
        
        # Adjust weights based on context
        weights = self._adjust_weights_by_context(perception_data)
        
        ranked_games = []
        entities = perception_data.get("entities", {})
        constraints = perception_data.get("constraints", {})
        
        for game in candidates:
            game_title = game["title"]
            scores = similarity_scores.get(game_title, {})
            
            # Factor 1: Semantic similarity
            semantic_score = scores.get("semantic", 0.0)
            
            # Factor 2: Genre match
            genre_score = scores.get("genre", 0.0)
            
            # Factor 3: Rating (normalized 0-1)
            rating_score = game.get("rating", 5.0) / 10.0
            
            # Factor 4: User preference (from profile)
            user_pref_score = self._calculate_user_preference_score(game, user_profile)
            
            # Factor 5: Platform match
            platform_score = 1.0 if any(
                p.lower() in [plat.lower() for plat in game["platform"]]
                for p in entities.get("platforms", [])
            ) else 0.5
            
            # Factor 6: Gameplay match
            gameplay_score = scores.get("gameplay", 0.5)
            
            # Factor 7: Constraint satisfaction
            constraint_score = self._calculate_constraint_satisfaction(game, constraints)
            
            # Weighted sum
            final_score = (
                weights["semantic_similarity"] * semantic_score +
                weights["genre_match"] * genre_score +
                weights["rating"] * rating_score +
                weights["user_preference"] * user_pref_score +
                weights["platform_match"] * platform_score +
                weights["gameplay_match"] * gameplay_score +
                weights["constraint_satisfaction"] * constraint_score
            )
            
            # Apply boosting/penalty factors
            final_score = self._apply_boosting_factors(final_score, game, perception_data)
            
            ranked_games.append({
                **game,
                "final_score": final_score,
                "score_breakdown": {
                    "semantic": semantic_score,
                    "genre": genre_score,
                    "rating": rating_score,
                    "user_preference": user_pref_score,
                    "platform": platform_score,
                    "gameplay": gameplay_score,
                    "constraint": constraint_score
                }
            })
        
        # Sort by final score
        ranked_games.sort(key=lambda x: x["final_score"], reverse=True)
        
        # Apply diversity promotion
        ranked_games = self._promote_diversity(ranked_games)
        
        print(f"   📊 Ranked {len(ranked_games)} games using {len(weights)} criteria")
        
        return ranked_games
    
    def _adjust_weights_by_context(self, perception_data: Dict) -> Dict[str, float]:
        """Dynamically adjust weights based on context"""
        weights = self.default_weights.copy()
        
        intent = perception_data.get("intent", {}).get("primary_intent", "")
        entities = perception_data.get("entities", {})
        
        # If user specified platform, increase platform weight
        if entities.get("platforms"):
            weights["platform_match"] = 0.20
            weights["semantic_similarity"] = 0.20
        
        # If user emphasized genre, increase genre weight
        if len(entities.get("genres", [])) > 1:
            weights["genre_match"] = 0.30
            weights["semantic_similarity"] = 0.20
        
        # If intent is comparison, focus on attributes
        if "compare" in intent.lower():
            weights["rating"] = 0.25
            weights["gameplay_match"] = 0.20
        
        # Normalize weights to sum to 1.0
        total = sum(weights.values())
        weights = {k: v/total for k, v in weights.items()}
        
        return weights
    
    def _calculate_user_preference_score(self, game: Dict, user_profile: Dict = None) -> float:
        """Calculate score based on user's historical preferences"""
        if not user_profile:
            return 0.5  # Neutral
        
        preferences = user_profile.get("explicit_preferences", {})
        score = 0.5
        
        # Check genre preferences
        if "genres" in preferences:
            for genre in game["genre"]:
                if genre in preferences["genres"]:
                    score += preferences["genres"][genre] * 0.1
        
        # Cap at 1.0
        return min(score, 1.0)
    
    def _calculate_constraint_satisfaction(self, game: Dict, constraints: Dict) -> float:
        """Calculate how well game satisfies soft constraints"""
        soft_constraints = constraints.get("soft_constraints", {})
        negative_constraints = constraints.get("negative_constraints", [])
        
        score = 1.0
        
        # Check negative constraints (penalties)
        for neg in negative_constraints:
            if neg.lower() in ' '.join([
                ' '.join(game["genre"]),
                ' '.join(game["themes"]),
                ' '.join(game["gameplay_style"])
            ]).lower():
                score -= 0.3
        
        # Check soft constraints (bonuses)
        if "difficulty" in soft_constraints:
            preferred_difficulty = soft_constraints["difficulty"]
            if preferred_difficulty == "easy" and "Casual" in game["gameplay_style"]:
                score += 0.2
            elif preferred_difficulty == "hard" and "Challenging" in game["gameplay_style"]:
                score += 0.2
        
        return max(0.0, min(1.0, score))
    
    def _apply_boosting_factors(self, base_score: float, game: Dict, perception_data: Dict) -> float:
        """Apply boosting/penalty factors"""
        score = base_score
        
        # Boost highly rated games
        if game["rating"] >= 9.0:
            score *= 1.1
        
        # Boost if matches mood
        moods = perception_data.get("entities", {}).get("moods", [])
        for mood in moods:
            if mood.lower() in ' '.join(game["gameplay_style"]).lower():
                score *= 1.15
        
        # Penalty for low ratings
        if game["rating"] < 7.0:
            score *= 0.9
        
        return score
    
    def _promote_diversity(self, ranked_games: List[Dict]) -> List[Dict]:
        """Promote diversity to avoid over-specialization"""
        if len(ranked_games) <= 3:
            return ranked_games
        
        diverse_games = [ranked_games[0]]  # Keep top match
        seen_genres = set(ranked_games[0]["genre"])
        
        for game in ranked_games[1:]:
            # Check if this game brings genre diversity
            game_genres = set(game["genre"])
            if len(game_genres - seen_genres) > 0:
                # Promotes diversity
                diverse_games.append(game)
                seen_genres.update(game_genres)
            else:
                # Still add but later in list
                diverse_games.append(game)
        
        return diverse_games
    
    # ============================================================================
    # 4. EXPLAINABLE REASONING & JUSTIFICATION
    # ============================================================================
    
    def _generate_explanations(
        self,
        top_games: List[Dict],
        perception_data: Dict,
        similarity_scores: Dict,
        comparative_analysis: Dict
    ) -> Dict[str, str]:
        """Generate natural language explanations for recommendations"""
        explanations = {}
        
        for i, game in enumerate(top_games):
            game_title = game["title"]
            score_breakdown = game.get("score_breakdown", {})
            
            explanation_parts = []
            
            # Explain based on top scoring factors
            top_factors = sorted(score_breakdown.items(), key=lambda x: x[1], reverse=True)[:3]
            
            for factor, score in top_factors:
                if score > 0.6:
                    if factor == "genre":
                        explanation_parts.append(
                            f"matches your preference for {', '.join(game['genre'])} games"
                        )
                    elif factor == "gameplay":
                        explanation_parts.append(
                            f"offers {', '.join(game['gameplay_style'])} gameplay you're looking for"
                        )
                    elif factor == "rating":
                        explanation_parts.append(
                            f"has an excellent {game['rating']}/10 rating from players"
                        )
                    elif factor == "semantic":
                        explanation_parts.append(
                            "closely matches your query based on game description"
                        )
            
            # Add context-aware explanation
            temporal_context = perception_data.get("temporal_context", {})
            if temporal_context.get("session_timing") == "short":
                explanation_parts.append("suitable for quick gaming sessions")
            
            # Combine explanation
            if explanation_parts:
                explanations[game_title] = f"I recommend this because it {', and '.join(explanation_parts)}."
            else:
                explanations[game_title] = f"This {'/'.join(game['genre'])} game is a solid match for your preferences."
        
        return explanations
    
    # ============================================================================
    # 5. CONTEXT-AWARE REASONING
    # ============================================================================
    
    def _apply_context_awareness(
        self,
        ranked_games: List[Dict],
        perception_data: Dict
    ) -> List[Dict]:
        """Apply context-aware adjustments to rankings"""
        temporal_context = perception_data.get("temporal_context", {})
        conversational_context = perception_data.get("conversational_context", {})
        
        adjusted_games = ranked_games.copy()
        
        # Adjust for temporal preferences
        if temporal_context.get("recency_preference") == "new":
            # Boost newer games (assume games with higher ratings are newer for this demo)
            for game in adjusted_games:
                if game["rating"] >= 8.5:
                    game["final_score"] *= 1.1
        
        # Adjust for session timing
        if temporal_context.get("session_timing") == "short":
            # Boost games with shorter gameplay loops
            for game in adjusted_games:
                if any(s in ["Casual", "Roguelike", "Fast-paced"] for s in game["gameplay_style"]):
                    game["final_score"] *= 1.15
        
        # Adjust for conversation flow
        if conversational_context.get("conversation_flow") == "refinement":
            # Avoid previous recommendations
            previous_entities = conversational_context.get("previous_entities", [])
            for game in adjusted_games:
                if any(e.lower() in [g.lower() for g in game["genre"]] for e in previous_entities):
                    game["final_score"] *= 0.95  # Slight penalty for repetition
        
        # Re-sort after adjustments
        adjusted_games.sort(key=lambda x: x["final_score"], reverse=True)
        
        return adjusted_games
    
    # ============================================================================
    # 6. GOAL-ORIENTED REASONING
    # ============================================================================
    
    def _decompose_goals(self, perception_data: Dict) -> Dict[str, Any]:
        """Decompose user's high-level goal into sub-goals"""
        intent = perception_data.get("intent", {}).get("primary_intent", "")
        entities = perception_data.get("entities", {})
        constraints = perception_data.get("constraints", {})
        
        goals = {
            "primary_goal": intent,
            "sub_goals": [],
            "constraints_to_satisfy": []
        }
        
        # Extract sub-goals
        if entities.get("genres"):
            goals["sub_goals"].append(f"Find {', '.join(entities['genres'])} games")
        
        if entities.get("platforms"):
            goals["sub_goals"].append(f"Available on {', '.join(entities['platforms'])}")
        
        if entities.get("moods"):
            goals["sub_goals"].append(f"Match {', '.join(entities['moods'])} mood")
        
        # Extract constraints
        hard_constraints = constraints.get("hard_constraints", {})
        if "max_price" in hard_constraints:
            goals["constraints_to_satisfy"].append(f"Price under ${hard_constraints['max_price']}")
        
        if "platforms" in hard_constraints:
            goals["constraints_to_satisfy"].append(f"Must be on {', '.join(hard_constraints['platforms'])}")
        
        return goals
    
    # ============================================================================
    # 7. REASONING LOOPS & ITERATIVE REFINEMENT
    # ============================================================================
    
    def _relax_constraints(self, perception_data: Dict) -> Dict[str, Any]:
        """Relax constraints when no candidates found"""
        constraints = perception_data.get("constraints", {})
        
        # Relax soft constraints first
        if constraints.get("soft_constraints"):
            constraints["soft_constraints"] = {}
        
        # Relax price constraint by 20%
        if "max_price" in constraints.get("hard_constraints", {}):
            constraints["hard_constraints"]["max_price"] *= 1.2
        
        print("   🔓 Constraints relaxed for broader search")
        return perception_data
    
    def _refine_search_strategy(
        self,
        perception_data: Dict,
        previous_results: List[Dict]
    ) -> Dict[str, Any]:
        """Refine search strategy based on previous iteration results"""
        # Analyze why confidence was low
        if previous_results:
            avg_score = np.mean([g["final_score"] for g in previous_results[:3]])
            
            if avg_score < 0.5:
                # Scores too low: relax genre matching
                print("   🔧 Expanding genre criteria")
                entities = perception_data.get("entities", {})
                if entities.get("genres"):
                    # Add complementary genres
                    expanded_genres = set(entities["genres"])
                    for genre in entities["genres"]:
                        if genre.lower() in self.knowledge_graph["complementary_genres"]:
                            expanded_genres.update(self.knowledge_graph["complementary_genres"][genre.lower()])
                    entities["genres"] = list(expanded_genres)
        
        return perception_data
    
    # ============================================================================
    # 8. UNCERTAINTY & CONFIDENCE REASONING
    # ============================================================================
    
    def _calculate_confidence(
        self,
        ranked_games: List[Dict],
        perception_data: Dict
    ) -> float:
        """Calculate confidence in recommendations"""
        if not ranked_games:
            return 0.0
        
        # Factor 1: Top score quality
        top_score = ranked_games[0]["final_score"]
        score_confidence = min(top_score / 0.8, 1.0)  # Expect 0.8 for high confidence
        
        # Factor 2: Score separation (how distinct is top match?)
        if len(ranked_games) > 1:
            score_diff = ranked_games[0]["final_score"] - ranked_games[1]["final_score"]
            separation_confidence = min(score_diff / 0.1, 1.0)  # 0.1+ difference is good
        else:
            separation_confidence = 0.5
        
        # Factor 3: Input quality (how specific was the query?)
        ambiguity_score = perception_data.get("ambiguity_score", 0.5)
        input_confidence = 1.0 - ambiguity_score
        
        # Factor 4: Entity coverage
        entities = perception_data.get("entities", {})
        entity_count = sum(len(v) for v in entities.values() if isinstance(v, list))
        entity_confidence = min(entity_count / 5, 1.0)  # 5+ entities is good
        
        # Weighted average
        confidence = (
            0.35 * score_confidence +
            0.25 * separation_confidence +
            0.25 * input_confidence +
            0.15 * entity_confidence
        )
        
        return confidence
    
    # ============================================================================
    # 9. KNOWLEDGE GRAPH REASONING
    # ============================================================================
    
    def _knowledge_graph_reasoning(
        self,
        top_games: List[Dict],
        perception_data: Dict
    ) -> List[Dict]:
        """Use knowledge graph to find related games"""
        related_games = []
        
        if not top_games:
            return related_games
        
        # Get genres from top recommendations
        top_genres = set()
        for game in top_games:
            top_genres.update([g.lower() for g in game["genre"]])
        
        # Expand using knowledge graph
        expanded_genres = set(top_genres)
        for genre in top_genres:
            # Add sub-genres
            if genre in self.knowledge_graph["genre_relationships"]:
                expanded_genres.update(self.knowledge_graph["genre_relationships"][genre])
            
            # Add complementary genres
            if genre in self.knowledge_graph["complementary_genres"]:
                expanded_genres.update(self.knowledge_graph["complementary_genres"][genre])
        
        # Find games matching expanded genres that aren't already recommended
        recommended_titles = {g["title"] for g in top_games}
        for game in self.games_db:
            if game["title"] in recommended_titles:
                continue
            
            game_genres_lower = {g.lower() for g in game["genre"]}
            if game_genres_lower & expanded_genres:
                related_games.append(game)
        
        # Sort by rating
        related_games.sort(key=lambda x: x["rating"], reverse=True)
        
        print(f"   🔗 Found {len(related_games[:3])} related games via knowledge graph")
        return related_games[:3]
    
    # ============================================================================
    # 10. COMPARATIVE & CONTRASTIVE REASONING
    # ============================================================================
    
    def _comparative_reasoning(
        self,
        top_games: List[Dict],
        perception_data: Dict
    ) -> Dict[str, Any]:
        """Generate comparative analysis between top games"""
        if len(top_games) < 2:
            return {}
        
        comparative_analysis = {
            "primary_vs_alternatives": [],
            "key_differences": [],
            "why_top_is_best": []
        }
        
        primary = top_games[0]
        alternatives = top_games[1:]
        
        # Compare primary to alternatives
        for alt in alternatives:
            comparison = {
                "game": alt["title"],
                "rating_diff": primary["rating"] - alt["rating"],
                "score_diff": primary["final_score"] - alt["final_score"],
                "genre_overlap": len(set(primary["genre"]) & set(alt["genre"])),
                "unique_genres": list(set(alt["genre"]) - set(primary["genre"]))
            }
            comparative_analysis["primary_vs_alternatives"].append(comparison)
        
        # Key differences
        for alt in alternatives[:2]:
            differences = []
            
            # Genre differences
            unique_genres = set(alt["genre"]) - set(primary["genre"])
            if unique_genres:
                differences.append(f"{alt['title']} offers {', '.join(unique_genres)} elements")
            
            # Gameplay differences
            unique_gameplay = set(alt["gameplay_style"]) - set(primary["gameplay_style"])
            if unique_gameplay:
                differences.append(f"features {', '.join(unique_gameplay)} gameplay")
            
            # Platform differences
            unique_platforms = set(alt["platform"]) - set(primary["platform"])
            if unique_platforms:
                differences.append(f"available on {', '.join(unique_platforms)}")
            
            if differences:
                comparative_analysis["key_differences"].append({
                    "game": alt["title"],
                    "differences": differences
                })
        
        # Why top is best
        score_breakdown = primary.get("score_breakdown", {})
        top_factors = sorted(score_breakdown.items(), key=lambda x: x[1], reverse=True)[:2]
        
        for factor, score in top_factors:
            if score > 0.7:
                reason = f"Highest {factor} score ({score:.2f})"
                comparative_analysis["why_top_is_best"].append(reason)
        
        return comparative_analysis
    
    # ============================================================================
    # HELPER FUNCTIONS
    # ============================================================================
    
    def _trace_reasoning_path(
        self,
        perception_data: Dict,
        goals: Dict,
        iterations: int
    ) -> List[str]:
        """Trace the reasoning path taken"""
        path = []
        
        path.append(f"1. Identified goal: {goals['primary_goal']}")
        
        if goals["sub_goals"]:
            path.append(f"2. Decomposed into {len(goals['sub_goals'])} sub-goals")
        
        path.append(f"3. Retrieved candidates matching constraints")
        path.append(f"4. Computed multi-similarity scores")
        path.append(f"5. Applied multi-factor ranking with weighted criteria")
        
        if iterations > 1:
            path.append(f"6. Refined search through {iterations} iterations")
        
        path.append(f"7. Applied context-aware adjustments")
        path.append(f"8. Generated explanations and comparative analysis")
        
        return path


# ============================================================================
# TESTING
# ============================================================================

if __name__ == "__main__":
    from sentence_transformers import SentenceTransformer
    
    # Mock data for testing
    embedder = SentenceTransformer('all-MiniLM-L6-v2')
    
    games_db = [
        {
            "title": "The Witcher 3: Wild Hunt",
            "genre": ["RPG", "Open World", "Fantasy"],
            "platform": ["PC", "PlayStation", "Xbox", "Nintendo Switch"],
            "rating": 9.3,
            "gameplay_style": ["Story-driven", "Exploration", "Combat"],
            "themes": ["Fantasy", "Medieval", "Magic"],
            "description": "Epic fantasy RPG with rich storytelling",
            "price": 39.99
        },
        {
            "title": "Stardew Valley",
            "genre": ["Simulation", "Indie", "RPG"],
            "platform": ["PC", "PlayStation", "Xbox", "Nintendo Switch", "Mobile"],
            "rating": 9.1,
            "gameplay_style": ["Relaxing", "Creative", "Progression"],
            "themes": ["Rural", "Wholesome", "Community"],
            "description": "Charming farming simulation",
            "price": 14.99
        }
    ]
    
    game_embeddings = {
        game["title"]: embedder.encode(
            f"{game['title']} {' '.join(game['genre'])} {game['description']}"
        )
        for game in games_db
    }
    
    # Initialize reasoning engine
    reasoning = AdvancedReasoningEngine(embedder, games_db, game_embeddings)
    
    # Mock perception data
    perception_data = {
        "user_query": "I want a relaxing RPG under $20",
        "intent": {"primary_intent": "recommend a game", "confidence": 0.9},
        "entities": {
            "genres": ["rpg"],
            "moods": ["relaxing"]
        },
        "constraints": {
            "hard_constraints": {"max_price": 20},
            "soft_constraints": {}
        },
        "ambiguity_score": 0.3,
        "temporal_context": {"session_timing": "short"},
        "conversational_context": {"conversation_flow": "new"}
    }
    
    # Test reasoning
    result = reasoning.reason(perception_data, user_profile={})
    
    print("\n📋 REASONING RESULTS:")
    print(f"Top Match: {result['top_matches'][0]['title']}")
    print(f"Confidence: {result['confidence']:.2%}")
    print(f"Explanation: {result['explanations'][result['top_matches'][0]['title']]}")