
import numpy as np
import os
from openai import OpenAI
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer, util
import numpy as np
from .advanced_perception import AdvancedPerceptionModule
from .advanced_reasoning import AdvancedReasoningEngine
from .advanced_planning import AdvancedPlanningModule

load_dotenv()

class AdvancedGameRecAgent:
    """
    Advanced Game Recommendation Agent with:
    - Multi-modal reasoning (genre, platform, rating, gameplay style)
    - Embedding-based similarity matchingd
    - Context-aware explanations
    - Learning from user feedback
    """
    
    def __init__(self):
        self.provider = os.getenv("LLM_PROVIDER", "openrouter")
        self.openrouter_api_key = os.getenv("OPENROUTER_API_KEY")
        self.openrouter_model = os.getenv("OPENROUTER_MODEL")
        self.conversation_history = []
        self.user_preferences = {}
        
        # Initialize models
        self._setup_llm()
        self._setup_embedding_model()
        self._load_game_database()
        self.reasoning_engine = AdvancedReasoningEngine(
            embedder=self.embedder,
            games_db=self.games_db,
            game_embeddings=self.game_embeddings
        )
        # Initialize advanced perception
        
        self.perception_module = AdvancedPerceptionModule()
        self.planning_module = AdvancedPlanningModule()
        
        print(f"🎮 Advanced Game Recommendation Agent Initialized!")

    def _setup_llm(self):
        """
        Initialize OpenRouter LLM client.
        IMPORTANT: we DO NOT hard-fail on rate limits at startup.
        """
        load_dotenv()
        api_key = os.getenv("OPENROUTER_API_KEY")

        if not api_key:
            raise ValueError("❌ OPENROUTER_API_KEY not found in .env")

        # create client + model name
        self.llm_client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=api_key,
        )
        self.openrouter_model = "meta-llama/llama-3.2-3b-instruct:free"

        # 🔹 DO NOT crash app if test call fails (429 etc.)
        try:
            self.llm_client.chat.completions.create(
                model=self.openrouter_model,
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=10,
            )
            print("✅ OpenRouter LLM ready.")
        except Exception as e:
            print(f"⚠️ Skipping test LLM call due to error: {e}")
            # don't raise here – just continue

    
    def _setup_embedding_model(self):
        """Setup embedding model for semantic similarity"""
        self.embedder = SentenceTransformer('all-MiniLM-L6-v2')
        print("🔍 Embedding model loaded for similarity matching")
    
    def _load_game_database(self):
        """Load/create game database with rich metadata"""
        # Sample game database - in production, you'd load from a real database
        self.games_db = [
            {
                "title": "The Witcher 3: Wild Hunt",
                "genre": ["RPG", "Open World", "Fantasy"],
                "platform": ["PC", "PlayStation", "Xbox", "Nintendo Switch"],
                "rating": 9.3,
                "gameplay_style": ["Story-driven", "Exploration", "Combat"],
                "themes": ["Fantasy", "Medieval", "Magic"],
                "description": "Epic fantasy RPG with rich storytelling and vast open world"
            },
            {
                "title": "Hades",
                "genre": ["Roguelike", "Action", "Indie"],
                "platform": ["PC", "PlayStation", "Xbox", "Nintendo Switch"],
                "rating": 9.0,
                "gameplay_style": ["Fast-paced", "Skill-based", "Replayable"],
                "themes": ["Greek Mythology", "Dark", "Narrative"],
                "description": "Roguelike dungeon crawler with exceptional storytelling"
            },
            {
                "title": "Animal Crossing: New Horizons",
                "genre": ["Simulation", "Casual", "Social"],
                "platform": ["Nintendo Switch"],
                "rating": 8.5,
                "gameplay_style": ["Relaxing", "Creative", "Social"],
                "themes": ["Wholesome", "Cute", "Community"],
                "description": "Relaxing life simulation game about building your island paradise"
            },
            {
                "title": "Doom Eternal",
                "genre": ["FPS", "Action", "Horror"],
                "platform": ["PC", "PlayStation", "Xbox", "Nintendo Switch"],
                "rating": 8.8,
                "gameplay_style": ["Fast-paced", "Combat", "Challenging"],
                "themes": ["Sci-fi", "Horror", "Demons"],
                "description": "Intense first-person shooter with relentless action"
            },
            {
                "title": "Stardew Valley",
                "genre": ["Simulation", "Indie", "RPG"],
                "platform": ["PC", "PlayStation", "Xbox", "Nintendo Switch", "Mobile"],
                "rating": 9.1,
                "gameplay_style": ["Relaxing", "Creative", "Progression"],
                "themes": ["Rural", "Wholesome", "Community"],
                "description": "Charming farming simulation with RPG elements"
            }
        ]
        
        # Create embeddings for each game
        self.game_embeddings = {}
        for game in self.games_db:
            game_text = f"{game['title']} {' '.join(game['genre'])} {' '.join(game['gameplay_style'])} {game['description']}"
            self.game_embeddings[game['title']] = self.embedder.encode(game_text)
        
        print(f"📚 Loaded {len(self.games_db)} games into database")
    
    def perceive(self, user_input: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Use advanced perception module"""
        return self.perception_module.perceive(user_input, context)
    
    def reason(self, perception_data: Dict[str, Any]) -> Dict[str, Any]:
        """Use advanced reasoning engine"""
        return self.reasoning_engine.reason(
            perception_data,
            user_profile=self.user_preferences
        )
    
    def plan(self, reasoning_result: Dict[str, Any]) -> Dict[str, Any]:
        """Generate execution plan"""
        return self.planning_module.plan(
            self.perception_module.context_window[-1],  # Latest perception
            reasoning_result
        )
    
    def act(self, plan_steps: List[str], context: Dict[str, Any]) -> str:
        """Execute plan and return response"""
        # Create plan
        plan = self.planning_module.plan(
            context,
            context.get("reasoning_result", {})
        )
        
        # Execute plan
        execution_result = self.planning_module.execute_plan(plan)
        
        # Extract formatted response
        if execution_result["status"] == "completed":
            action_results = execution_result["results"]
            format_result = action_results.get("format_response", {})
            return format_result.get("formatted_response", "No response generated")
        else:
            return "I encountered an issue generating your recommendation. Could you please rephrase your request?"
    

    def handle_query(self, user_message: str, user_id: str | None = None, max_games: int = 3):
        """
        Main entry point used by /api/chat.

        Agentic flow:
        1) Perception  – understand the query (intent, mood, keywords, sentiment)
        2) Reasoning   – pick best-matching games using semantic similarity
        3) Planning    – (optional) build a structured explanation
        4) Action      – return reply + game list to the orchestrator
        """

        from datetime import datetime

        # 1) Choose user_id (for now just demo or passed)
        uid = user_id or "demo-user"

        # 2) PERCEPTION: use AdvancedPerceptionModule
        perception_result = self.perception_module.analyze_input(user_message)
        # expected perception_result (conceptually):
        # {
        #   "intent": "...",
        #   "sentiment": "...",
        #   "keywords": [...],
        #   "embedding": <vector or None>
        # }

        # 3) REASONING: use AdvancedReasoningEngine to pick candidate games
        candidate_games, reasoning_trace = self.reasoning_engine.reason_about(
            user_message=user_message,
            perception=perception_result,
            top_k=max_games,
        )

        # 4) PLANNING: still call the planner, but we don't rely on it
        # to generate any hardcoded/demo-specific text for the reply.
        try:
            _ = self.planning_module.build_response_plan(
                user_message=user_message,
                perception=perception_result,
                candidate_games=candidate_games,
                reasoning_trace=reasoning_trace,
            )
        except Exception as e:
            # if planning fails for any reason, fall back gracefully
            print(f"⚠️ Planning module failed: {e}")

        # ✅ Generic, explanation-only reply (no explicit game titles here)
        reply_text = (
            f"Here are some games I found that might fit what you're looking for "
            f"based on your request: \"{user_message}\".\n\n"
            "I've selected a few options that align with your preferences. "
            "If these don't quite match what you had in mind, tell me more about "
            "the genre, mood, difficulty, or platform you prefer and I can refine them."
        )

        # Helper: normalize genres/tags from different shapes (Steam-style dicts, plain lists, etc.)
        def _extract_tags(game: Dict[str, Any]) -> list[str]:
            raw = (
                game.get("genres")
                or game.get("genre")
                or game.get("tags")
                or []
            )
            tags: list[str] = []
            for item in raw:
                if isinstance(item, dict):
                    # Steam style: { "id": "...", "description": "Action" }
                    val = item.get("description") or item.get("name")
                    if val:
                        tags.append(str(val))
                else:
                    tags.append(str(item))
            # make unique, keep order
            seen = set()
            deduped = []
            for t in tags:
                if t not in seen:
                    seen.add(t)
                    deduped.append(t)
            return deduped

        # Helper: generate a human explanation for *why* this game fits the query
        def _build_reason(game: Dict[str, Any]) -> str:
            tags = _extract_tags(game)
            title = game.get("title") or game.get("name", "This game")

            # Short description from detailed_description/description if present
            desc = game.get("detailed_description") or game.get("description") or ""
            if desc:
                # very light trimming so UI doesn't explode
                desc = desc.replace("\n", " ").strip()
                if len(desc) > 220:
                    desc = desc[:217].rsplit(" ", 1)[0] + "..."

            # Use perception to make it feel smarter
            intent = (perception_result or {}).get("intent") or ""
            keywords = (perception_result or {}).get("keywords") or []

            # Build pieces of the explanation
            parts = []

            if tags:
                parts.append(f"{', '.join(tags[:3])} game")

            if intent:
                parts.append(f"that fits your intent of {intent}")
            elif keywords:
                parts.append(
                    "that matches your interest in "
                    + ", ".join(str(k) for k in keywords[:3])
                )
            else:
                parts.append("that matches what you asked for")

            base = " ".join(parts)

            if desc:
                return f"{base}. {desc}"
            else:
                # fallback if no description
                return f"{base} based on your request: \"{user_message}\"."

        # 5) Normalize games payload for the API
        games_payload = []
        for g in candidate_games[:max_games]:
            tags = _extract_tags(g)
            reason = _build_reason(g)

            games_payload.append({
                "appid": g.get("appid", 0),
                "title": g.get("title") or g.get("name", "Unknown"),
                "reason": reason,
                "tags": tags,
            })

        # 6) Log interaction for history
        self.conversation_history.append({
            "user_id": uid,
            "user_message": user_message,
            "perception": perception_result,
            "reasoning_trace": reasoning_trace,
            "reply": reply_text,
            "games": games_payload,
            "timestamp": datetime.now().isoformat(),
        })

        # 7) Return in shape expected by orchestrator (/api/chat)
        return {
            "reply": reply_text,
            "games": games_payload,
        }




    
    def _create_recommendation_prompt(self, game: Dict, user_query: str, preferences: Dict) -> str:
        """Create rich prompt for LLM"""
        prompt = f"""As a gaming expert, recommend "{game['title']}" to someone who asked: "{user_query}"
    
    
    

Game Details:
- Genre: {', '.join(game['genre'])}
- Rating: {game['rating']}/10
- Platforms: {', '.join(game['platform'])}
- Gameplay: {', '.join(game['gameplay_style'])}

Provide a compelling recommendation explaining why this game matches their interests, including specific features they'll enjoy."""
        
        return prompt
    
    def _create_fallback_response(self, game: Dict, user_query: str) -> str:
        """Fallback response when LLM fails"""
        return f"""🎮 I recommend "{game['title']}"!

This {'/'.join(game['genre'])} game has a {game['rating']}/10 rating and offers {', '.join(game['gameplay_style'])} gameplay. 

Why you'll love it: {game['description']}

Available on: {', '.join(game['platform'])}

The game's {', '.join(game['themes'])} themes should align well with what you're looking for!"""
    
    def learn(self, feedback: Dict[str, Any]) -> None:
        """Learn from user feedback to improve recommendations."""
        rating = feedback.get("rating", 0)
        comment = feedback.get("comment", "")

        # Only try to learn if we have at least one past interaction
        if not self.conversation_history:
            print("📚 Learning: no conversation history yet.")
            return

        last_rec = self.conversation_history[-1]

        # We assume `games` list was stored in the last interaction
        games_list = last_rec.get("games") or []
        if not games_list:
            print("📚 Learning: no games recorded in last interaction.")
            return

        # For now, just look at the first recommended game
        recommended_title = games_list[0].get("title")
        if not recommended_title:
            print("📚 Learning: last game has no title, skipping.")
            return

        # Find that game in the internal games_db (for simple preference bumping)
        game_data = next(
            (g for g in self.games_db if g["title"] == recommended_title),
            None,
        )
        if not game_data:
            print(f"📚 Learning: game '{recommended_title}' not found in games_db.")
            return

        # Update user preferences based on rating
        if rating >= 4:
            for genre in game_data.get("genre", []):
                key = f"preferred_{genre}"
                self.user_preferences[key] = self.user_preferences.get(key, 0.0) + 0.1

        print(f"📚 Learning: Rating={rating}/5, Comment={comment!r}")
        print(f"💡 Current user preferences: {self.user_preferences}")

    
    def _get_timestamp(self) -> str:
        from datetime import datetime
        return datetime.now().isoformat()

# Test the advanced agent
if __name__ == "__main__":
    agent = AdvancedGameRecAgent()
    
    # Test with different gaming queries
    test_queries = [
        "I want a relaxing game to play after work",
        "Recommend me an RPG with great storytelling",
        "I'm looking for a challenging action game"
    ]
    
    for query in test_queries:
        print(f"\n{'='*50}")
        print(f"Testing: {query}")
        print('='*50)
        
        perception = agent.perceive(query)
        reasoning = agent.reason(perception)
        plan = agent.plan(reasoning)
        
        # Add reasoning result to context for acting
        context = {**perception, "reasoning_result": reasoning}
        response = agent.act(plan, context)
        
        print(f"\n🎯 Final Response:\n{response}")
        
        # Simulate positive feedback
        agent.learn({"rating": 4, "comment": "Great recommendation!"})