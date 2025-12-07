import os
import time
from typing import List, Dict, Any, Optional, Callable
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
import traceback

class ActionStatus(Enum):
    """Status of an action in the plan"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"

class PlanningStrategy(Enum):
    """Different planning strategies based on context"""
    SIMPLE_RECOMMENDATION = "simple_recommendation"
    COMPARISON = "comparison"
    REFINEMENT = "refinement"
    CLARIFICATION = "clarification"
    EXPLORATION = "exploration"

@dataclass
class Action:
    """Represents a single action in the plan"""
    id: str
    name: str
    function: Callable
    dependencies: List[str] = field(default_factory=list)
    status: ActionStatus = ActionStatus.PENDING
    result: Any = None
    error: Optional[str] = None
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    retry_count: int = 0
    max_retries: int = 2
    is_critical: bool = True  # If critical, plan fails if action fails
    
    def execute(self, context: Dict[str, Any]) -> Any:
        """Execute the action"""
        self.status = ActionStatus.RUNNING
        self.start_time = time.time()
        
        try:
            self.result = self.function(context)
            self.status = ActionStatus.COMPLETED
            self.end_time = time.time()
            return self.result
        except Exception as e:
            self.status = ActionStatus.FAILED
            self.error = str(e)
            self.end_time = time.time()
            raise
    
    def get_execution_time(self) -> float:
        """Get execution time in seconds"""
        if self.start_time and self.end_time:
            return self.end_time - self.start_time
        return 0.0

@dataclass
class Plan:
    """Represents a complete execution plan"""
    id: str
    strategy: PlanningStrategy
    actions: List[Action]
    goals: Dict[str, Any]
    context: Dict[str, Any]
    created_at: datetime = field(default_factory=datetime.now)
    status: str = "pending"
    current_action_index: int = 0
    execution_log: List[str] = field(default_factory=list)
    
    def log(self, message: str):
        """Add log entry"""
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        log_entry = f"[{timestamp}] {message}"
        self.execution_log.append(log_entry)
        print(f"📝 {log_entry}")


class AdvancedPlanningModule:
    """
    Advanced Planning Module implementing:
    1. Goal Decomposition
    2. Action Sequence Generation
    3. Dynamic Replanning
    4. Context-Aware Planning
    5. Execution Monitoring
    6. Error Handling
    7. Explanation Planning
    """
    
    def __init__(self):
        self.execution_history = []
        self.plan_templates = {}
        self.current_plan = None
        
        # Initialize planning strategies
        self._initialize_plan_templates()
        
        print("📋 Advanced Planning Module Initialized!")

    def build_response_plan(
        self,
        user_message: str,
        perception: dict,
        candidate_games: list,
        reasoning_trace=None,
    ) -> dict:
        """
        Turn perception + candidate games into a structured, explainable reply.
        This is a simple non-LLM version just to get everything working.
        """

        # No games? Fallback explanation
        if not candidate_games:
            reply = (
                "I couldn't find any strong matches yet based on your request. "
                "Try telling me a bit more about the genres, mood, or difficulty you like, "
                "and I'll refine the recommendations."
            )
            return {
                "system_summary": "No strong candidate games found.",
                "steps": [
                    {"name": "perception", "details": perception},
                    {"name": "reasoning", "details": reasoning_trace},
                ],
                "final_reply": reply,
            }

        # Build a human-friendly explanation for the top games
        top_games = candidate_games[:3]
        lines = [
            f"Here are {len(top_games)} games that match what you're looking for:"
        ]

        for idx, g in enumerate(top_games, start=1):
            title = g.get("title") or g.get("name", "Unknown game")
            reason = g.get("reason") or "It fits your preferences."
            tags = g.get("tags") or []
            tag_str = f" (tags: {', '.join(tags)})" if tags else ""
            lines.append(f"{idx}. {title}{tag_str} – {reason}")

        # Handle mood/sentiment safely (string or dict)
        raw_mood = perception.get("sentiment") or perception.get("mood")
        mood_str = None

        if isinstance(raw_mood, dict):
        # Example: {"label": "positive", "score": 0.9}
            mood_str = raw_mood.get("label") or raw_mood.get("mood")
        elif isinstance(raw_mood, str):
            mood_str = raw_mood

        if mood_str:
            lines.append(
                f"\nI also tried to match the overall mood of your request: {mood_str.lower()}."
    )


        reply = "\n".join(lines)

        return {
            "system_summary": "Rule-based explanation without LLM.",
            "steps": [
                {"name": "perception", "details": perception},
                {"name": "reasoning", "details": reasoning_trace},
                {
                    "name": "selection",
                    "details": [g.get("title") or g.get("name") for g in top_games],
                },
            ],
            "final_reply": reply,
        }
    
    def _initialize_plan_templates(self):
        """Initialize reusable plan templates for different scenarios"""
        # We'll define these as action builders, not pre-built plans
        self.plan_builders = {
            PlanningStrategy.SIMPLE_RECOMMENDATION: self._build_simple_recommendation_plan,
            PlanningStrategy.COMPARISON: self._build_comparison_plan,
            PlanningStrategy.REFINEMENT: self._build_refinement_plan,
            PlanningStrategy.CLARIFICATION: self._build_clarification_plan,
            PlanningStrategy.EXPLORATION: self._build_exploration_plan,
        }
    
    # ============================================================================
    # MAIN PLANNING FUNCTION
    # ============================================================================
    
    def plan(
        self, 
        perception_data: Dict[str, Any], 
        reasoning_result: Dict[str, Any],
        context: Dict[str, Any] = None
    ) -> Plan:
        """
        Main planning function - creates executable plan based on context
        
        Implements:
        1. Goal decomposition
        2. Action sequence generation
        3. Context-aware strategy selection
        """
        
        print(f"\n{'='*70}")
        print(f"📋 PLANNING MODULE ACTIVATED")
        print(f"{'='*70}")
        
        if context is None:
            context = {}
        
        # Add perception and reasoning to context
        context.update({
            "perception_data": perception_data,
            "reasoning_result": reasoning_result,
            "timestamp": datetime.now().isoformat()
        })
        
        # 1. GOAL DECOMPOSITION
        goals = self._decompose_goals(perception_data, reasoning_result)
        print(f"🎯 Goals Decomposed: {goals['primary_goal']}")
        print(f"   Sub-goals: {len(goals['sub_goals'])} identified")
        
        # 4. CONTEXT-AWARE PLANNING: Select strategy
        strategy = self._select_strategy(perception_data, reasoning_result)
        print(f"🧠 Strategy Selected: {strategy.value}")
        
        # 2. ACTION SEQUENCE GENERATION
        plan = self._generate_plan(strategy, goals, context)
        print(f"📝 Plan Generated: {len(plan.actions)} actions")
        
        # Validate plan
        if not self._validate_plan(plan):
            print("⚠️ Plan validation failed, regenerating...")
            plan = self._regenerate_plan(goals, context)
        
        self.current_plan = plan
        
        print(f"{'='*70}\n")
        
        return plan
    
    # ============================================================================
    # 1. GOAL DECOMPOSITION
    # ============================================================================
    
    def _decompose_goals(
        self, 
        perception_data: Dict[str, Any],
        reasoning_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Break down high-level user goal into specific sub-goals
        """
        
        intent = perception_data.get("intent", {}).get("primary_intent", "recommend a game")
        entities = perception_data.get("entities", {})
        constraints = perception_data.get("constraints", {})
        top_matches = reasoning_result.get("top_matches", [])
        
        goals = {
            "primary_goal": intent,
            "sub_goals": [],
            "success_criteria": [],
            "outputs_required": []
        }
        
        # Decompose based on intent
        if "recommend" in intent.lower():
            goals["sub_goals"] = [
                "retrieve_best_match",
                "generate_explanation",
                "prepare_alternatives",
                "format_response",
                "prepare_follow_ups"
            ]
            goals["success_criteria"] = [
                "At least 1 game recommended",
                "Explanation provided",
                "Alternatives available"
            ]
            goals["outputs_required"] = [
                "primary_recommendation",
                "explanation_text",
                "alternative_games",
                "formatted_response"
            ]
        
        elif "compare" in intent.lower():
            goals["sub_goals"] = [
                "identify_games_to_compare",
                "extract_comparison_dimensions",
                "analyze_differences",
                "generate_comparison_table",
                "provide_recommendation"
            ]
        
        elif "refine" in intent.lower() or "else" in intent.lower():
            goals["sub_goals"] = [
                "analyze_previous_recommendations",
                "identify_rejection_reasons",
                "adjust_search_criteria",
                "retrieve_new_candidates",
                "explain_differences"
            ]
        
        elif "why" in intent.lower():
            goals["sub_goals"] = [
                "retrieve_recommendation_rationale",
                "structure_explanation",
                "provide_detailed_reasoning",
                "offer_alternatives_if_needed"
            ]
        
        else:  # General/unclear
            goals["sub_goals"] = [
                "clarify_user_intent",
                "gather_more_information",
                "provide_guidance"
            ]
        
        # Add constraint satisfaction as sub-goal if constraints exist
        if constraints.get("hard_constraints") or constraints.get("soft_constraints"):
            goals["sub_goals"].insert(0, "verify_constraint_satisfaction")
        
        return goals
    
    # ============================================================================
    # 2. ACTION SEQUENCE GENERATION
    # ============================================================================
    
    def _generate_plan(
        self,
        strategy: PlanningStrategy,
        goals: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Plan:
        """
        Generate executable action sequence based on strategy
        """
        
        # Use appropriate builder based on strategy
        builder = self.plan_builders.get(strategy)
        
        if not builder:
            # Fallback to simple recommendation
            builder = self.plan_builders[PlanningStrategy.SIMPLE_RECOMMENDATION]
        
        # Build the plan
        actions = builder(goals, context)
        
        # Create plan object
        plan = Plan(
            id=f"plan_{int(time.time())}",
            strategy=strategy,
            actions=actions,
            goals=goals,
            context=context
        )
        
        return plan
    
    def _build_simple_recommendation_plan(
        self,
        goals: Dict[str, Any],
        context: Dict[str, Any]
    ) -> List[Action]:
        """
        Build action sequence for simple recommendation workflow
        
        Workflow:
        1. Retrieve candidate games (from reasoning)
        2. Select top match
        3. Generate explanation
        4. Format response
        5. Prepare follow-up questions
        """
        
        actions = []
        
        # Action 1: Retrieve Best Match
        actions.append(Action(
            id="retrieve_best_match",
            name="Retrieve Best Matching Game",
            function=self._action_retrieve_best_match,
            dependencies=[],
            is_critical=True
        ))
        
        # Action 2: Generate Explanation
        actions.append(Action(
            id="generate_explanation",
            name="Generate Recommendation Explanation",
            function=self._action_generate_explanation,
            dependencies=["retrieve_best_match"],
            is_critical=True
        ))
        
        # Action 3: Prepare Alternatives
        actions.append(Action(
            id="prepare_alternatives",
            name="Prepare Alternative Recommendations",
            function=self._action_prepare_alternatives,
            dependencies=["retrieve_best_match"],
            is_critical=False  # Not critical - can fail gracefully
        ))
        
        # Action 4: Format Response
        actions.append(Action(
            id="format_response",
            name="Format Final Response",
            function=self._action_format_response,
            dependencies=["generate_explanation", "prepare_alternatives"],
            is_critical=True
        ))
        
        # Action 5: Prepare Follow-ups
        actions.append(Action(
            id="prepare_followups",
            name="Prepare Follow-up Questions",
            function=self._action_prepare_followups,
            dependencies=["retrieve_best_match"],
            is_critical=False
        ))
        
        return actions
    
    def _build_comparison_plan(self, goals: Dict, context: Dict) -> List[Action]:
        """Build plan for game comparison"""
        # Placeholder for comparison workflow
        return self._build_simple_recommendation_plan(goals, context)
    
    def _build_refinement_plan(self, goals: Dict, context: Dict) -> List[Action]:
        """Build plan for refining previous recommendations"""
        # Placeholder for refinement workflow
        return self._build_simple_recommendation_plan(goals, context)
    
    def _build_clarification_plan(self, goals: Dict, context: Dict) -> List[Action]:
        """Build plan for clarification requests"""
        # Placeholder for clarification workflow
        return self._build_simple_recommendation_plan(goals, context)
    
    def _build_exploration_plan(self, goals: Dict, context: Dict) -> List[Action]:
        """Build plan for exploratory recommendations"""
        # Placeholder for exploration workflow
        return self._build_simple_recommendation_plan(goals, context)
    
    # ============================================================================
    # ACTION IMPLEMENTATIONS
    # ============================================================================
    
    def _action_retrieve_best_match(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Retrieve the best matching game from reasoning results"""
        reasoning_result = context.get("reasoning_result", {})
        top_matches = reasoning_result.get("top_matches", [])
        
        if not top_matches:
            raise ValueError("No games found matching criteria")
        
        best_match = top_matches[0]
        
        return {
            "game": best_match,
            "score": best_match.get("final_score", 0),
            "confidence": reasoning_result.get("confidence", 0)
        }
    
    def _action_generate_explanation(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate explanation for the recommendation"""
        best_match_result = context.get("action_results", {}).get("retrieve_best_match", {})
        game = best_match_result.get("game", {})
        reasoning_result = context.get("reasoning_result", {})
        
        if not game:
            raise ValueError("No game available to explain")
        
        # Get explanation from reasoning
        explanations = reasoning_result.get("explanations", {})
        game_title = game.get("title", "Unknown")
        explanation = explanations.get(game_title, "")
        
        if not explanation:
            # Generate fallback explanation
            explanation = self._generate_fallback_explanation(game, context)
        
        return {
            "explanation": explanation,
            "game_title": game_title
        }
    
    def _action_prepare_alternatives(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare alternative game recommendations"""
        reasoning_result = context.get("reasoning_result", {})
        top_matches = reasoning_result.get("top_matches", [])
        
        # Get alternatives (games 2-4)
        alternatives = top_matches[1:4] if len(top_matches) > 1 else []
        
        # Also add related suggestions from knowledge graph
        related = reasoning_result.get("related_suggestions", [])
        
        return {
            "alternatives": alternatives,
            "related_games": related[:2],  # Top 2 related
            "total_alternatives": len(alternatives) + len(related[:2])
        }
    
    def _action_format_response(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Format the final response to user"""
        action_results = context.get("action_results", {})
        
        best_match_result = action_results.get("retrieve_best_match", {})
        explanation_result = action_results.get("generate_explanation", {})
        alternatives_result = action_results.get("prepare_alternatives", {})
        
        game = best_match_result.get("game", {})
        explanation = explanation_result.get("explanation", "")
        alternatives = alternatives_result.get("alternatives", [])
        
        # Build formatted response
        response = f"""🎮 **{game.get('title', 'Game')}** - Rating: {game.get('rating', 0)}/10

**Why I recommend this:**
{explanation}

**Game Details:**
• Genre: {', '.join(game.get('genre', []))}
• Platforms: {', '.join(game.get('platform', []))}
• Gameplay: {', '.join(game.get('gameplay_style', []))}
• Themes: {', '.join(game.get('themes', []))}
"""
        
        # Add alternatives if available
        if alternatives:
            response += "\n**You might also like:**\n"
            for i, alt in enumerate(alternatives[:2], 1):
                response += f"{i}. **{alt.get('title')}** ({alt.get('rating', 0)}/10) - {', '.join(alt.get('genre', []))}\n"
        
        return {
            "formatted_response": response,
            "response_type": "recommendation"
        }
    
    def _action_prepare_followups(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare follow-up questions/prompts"""
        best_match_result = context.get("action_results", {}).get("retrieve_best_match", {})
        game = best_match_result.get("game", {})
        
        followups = [
            "Would you like more games similar to this?",
            "Do you want to know more about this game's features?",
            "Should I find something in a different genre?"
        ]
        
        return {
            "followup_questions": followups,
            "suggested_actions": ["show_more", "explain_details", "change_genre"]
        }
    
    def _generate_fallback_explanation(self, game: Dict, context: Dict) -> str:
        """Generate a basic explanation when detailed one is not available"""
        return f"This {'/'.join(game.get('genre', ['']))} game is recommended based on your preferences. It has a {game.get('rating', 0)}/10 rating and offers {', '.join(game.get('gameplay_style', []))} gameplay."
    
    # ============================================================================
    # 4. CONTEXT-AWARE PLANNING
    # ============================================================================
    
    def _select_strategy(
        self,
        perception_data: Dict[str, Any],
        reasoning_result: Dict[str, Any]
    ) -> PlanningStrategy:
        """
        Select planning strategy based on context
        """
        
        intent = perception_data.get("intent", {}).get("primary_intent", "")
        conversational_context = perception_data.get("conversational_context", {})
        confidence = reasoning_result.get("confidence", 0)
        
        # Low confidence → Clarification
        if confidence < 0.5:
            return PlanningStrategy.CLARIFICATION
        
        # Compare intent → Comparison
        if "compare" in intent.lower():
            return PlanningStrategy.COMPARISON
        
        # Refinement intent
        if "refine" in intent.lower() or "else" in intent.lower() or "different" in intent.lower():
            return PlanningStrategy.REFINEMENT
        
        # Conversation flow is refinement
        if conversational_context.get("conversation_flow") == "refinement":
            return PlanningStrategy.REFINEMENT
        
        # Multiple interactions → Exploration mode
        if conversational_context.get("interaction_count", 0) > 3:
            return PlanningStrategy.EXPLORATION
        
        # Default: Simple recommendation
        return PlanningStrategy.SIMPLE_RECOMMENDATION
    
    # ============================================================================
    # 5. EXECUTION MONITORING
    # ============================================================================
    
    def execute_plan(self, plan: Plan) -> Dict[str, Any]:
        """
        Execute plan with monitoring and error handling
        
        Implements:
        - Execution monitoring
        - Error handling
        - Dynamic replanning
        """
        
        print(f"\n{'='*70}")
        print(f"▶️  EXECUTING PLAN: {plan.id}")
        print(f"{'='*70}")
        
        plan.status = "running"
        plan.log(f"Starting plan execution with {len(plan.actions)} actions")
        
        action_results = {}
        execution_context = plan.context.copy()
        execution_context["action_results"] = action_results
        
        for i, action in enumerate(plan.actions):
            plan.current_action_index = i
            
            try:
                # Check dependencies
                if not self._check_dependencies(action, action_results):
                    plan.log(f"⏸️  Skipping {action.name} - dependencies not met")
                    action.status = ActionStatus.SKIPPED
                    continue
                
                # Execute action with monitoring
                plan.log(f"▶️  Executing: {action.name}")
                
                result = self._execute_action_with_retry(action, execution_context, plan)
                
                action_results[action.id] = result
                execution_context["action_results"] = action_results
                
                plan.log(f"✅ Completed: {action.name} ({action.get_execution_time():.3f}s)")
                
            except Exception as e:
                # 6. ERROR HANDLING
                plan.log(f"❌ Failed: {action.name} - {str(e)}")
                
                if action.is_critical:
                    # Critical action failed - attempt recovery
                    recovery_result = self._handle_critical_failure(
                        action, e, plan, execution_context
                    )
                    
                    if recovery_result is None:
                        plan.status = "failed"
                        plan.log("❌ Plan execution failed - critical action could not recover")
                        break
                    else:
                        action_results[action.id] = recovery_result
                        execution_context["action_results"] = action_results
                else:
                    # Non-critical action failed - continue
                    plan.log(f"⚠️  Non-critical action failed, continuing...")
                    action.status = ActionStatus.FAILED
        
        # Check if plan succeeded
        if plan.status != "failed":
            plan.status = "completed"
            plan.log(f"✅ Plan execution completed successfully")
        
        # Store execution history
        self.execution_history.append({
            "plan_id": plan.id,
            "strategy": plan.strategy.value,
            "status": plan.status,
            "actions_completed": sum(1 for a in plan.actions if a.status == ActionStatus.COMPLETED),
            "total_actions": len(plan.actions),
            "execution_log": plan.execution_log,
            "timestamp": datetime.now().isoformat()
        })
        
        print(f"{'='*70}\n")
        
        return {
            "status": plan.status,
            "results": action_results,
            "execution_log": plan.execution_log,
            "plan": plan
        }
    
    def _check_dependencies(self, action: Action, completed_results: Dict) -> bool:
        """Check if action dependencies are satisfied"""
        for dep_id in action.dependencies:
            if dep_id not in completed_results:
                return False
        return True
    
    def _execute_action_with_retry(
        self,
        action: Action,
        context: Dict[str, Any],
        plan: Plan
    ) -> Any:
        """Execute action with retry logic"""
        
        while action.retry_count <= action.max_retries:
            try:
                result = action.execute(context)
                return result
            except Exception as e:
                action.retry_count += 1
                
                if action.retry_count <= action.max_retries:
                    plan.log(f"🔄 Retrying {action.name} (attempt {action.retry_count}/{action.max_retries})")
                    time.sleep(0.5)  # Brief delay before retry
                else:
                    raise e
    
    # ============================================================================
    # 6. ERROR HANDLING & RECOVERY
    # ============================================================================
    
    def _handle_critical_failure(
        self,
        failed_action: Action,
        error: Exception,
        plan: Plan,
        context: Dict[str, Any]
    ) -> Optional[Any]:
        """
        Handle critical action failure with recovery strategies
        """
        
        plan.log(f"🚨 Critical failure in {failed_action.name}, attempting recovery...")
        
        # Strategy 1: Try fallback implementation
        fallback_result = self._try_fallback(failed_action, context)
        if fallback_result is not None:
            plan.log(f"✅ Fallback successful for {failed_action.name}")
            return fallback_result
        
        # Strategy 2: Try alternative action
        alternative_result = self._try_alternative_action(failed_action, context, plan)
        if alternative_result is not None:
            plan.log(f"✅ Alternative action successful")
            return alternative_result
        
        # Strategy 3: Dynamic replanning
        if self._should_replan(plan, failed_action):
            plan.log(f"🔄 Initiating dynamic replanning...")
            replan_result = self._dynamic_replan(plan, failed_action, context)
            if replan_result is not None:
                return replan_result
        
        # All recovery strategies failed
        plan.log(f"❌ All recovery strategies exhausted")
        return None
    
    def _try_fallback(self, action: Action, context: Dict[str, Any]) -> Optional[Any]:
        """Try fallback implementation for failed action"""
        
        # Fallback strategies for each action type
        fallback_map = {
            "retrieve_best_match": self._fallback_retrieve_best_match,
            "generate_explanation": self._fallback_generate_explanation,
            "format_response": self._fallback_format_response,
        }
        
        fallback_func = fallback_map.get(action.id)
        if fallback_func:
            try:
                return fallback_func(context)
            except:
                return None
        
        return None
    
    def _fallback_retrieve_best_match(self, context: Dict) -> Dict:
        """Fallback: Return a default/popular game"""
        return {
            "game": {
                "title": "Stardew Valley",
                "genre": ["Simulation", "Indie"],
                "platform": ["PC", "Console", "Mobile"],
                "rating": 9.1,
                "gameplay_style": ["Relaxing", "Creative"],
                "themes": ["Wholesome", "Community"]
            },
            "score": 0.7,
            "confidence": 0.5,
            "is_fallback": True
        }
    
    def _fallback_generate_explanation(self, context: Dict) -> Dict:
        """Fallback: Generate generic explanation"""
        return {
            "explanation": "This game is recommended based on general popularity and high ratings.",
            "is_fallback": True
        }
    
    def _fallback_format_response(self, context: Dict) -> Dict:
        """Fallback: Simple text response"""
        return {
            "formatted_response": "I found some games that might interest you. Would you like me to describe them?",
            "response_type": "fallback"
        }
    
    def _try_alternative_action(self, failed_action: Action, context: Dict, plan: Plan) -> Optional[Any]:
        """Try an alternative approach for the failed action"""
        # Placeholder for alternative action logic
        return None
    
    # ============================================================================
    # 3. DYNAMIC REPLANNING
    # ============================================================================
    
    def _should_replan(self, plan: Plan, failed_action: Action) -> bool:
        """Decide if replanning is worth attempting"""
        # Replan if:
        # 1. Early in execution (less than 50% complete)
        # 2. Multiple actions have failed
        # 3. Critical path blocked
        
        completion_rate = plan.current_action_index / len(plan.actions)
        failed_count = sum(1 for a in plan.actions if a.status == ActionStatus.FAILED)
        
        return completion_rate < 0.5 or failed_count > 2
    
    def _dynamic_replan(
        self,
        original_plan: Plan,
        failed_action: Action,
        context: Dict[str, Any]
    ) -> Optional[Any]:
        """
        Generate new plan dynamically when original plan fails
        """
        
        original_plan.log("🔄 Generating alternative plan...")
        
        # Analyze failure
        failure_analysis = self._analyze_failure(failed_action, context)
        
        # Adjust goals/constraints based on failure
        adjusted_goals = self._adjust_goals_after_failure(
            original_plan.goals,
            failure_analysis
        )
        
        # Select alternative strategy
        alternative_strategy = self._select_alternative_strategy(
            original_plan.strategy,
            failure_analysis
        )
        
        # Generate new plan
        try:
            new_actions = self.plan_builders[alternative_strategy](adjusted_goals, context)
            
            # Execute remaining actions from new plan
            for action in new_actions:
                if action.id not in [a.id for a in original_plan.actions[:original_plan.current_action_index]]:
                    result = action.execute(context)
                    context["action_results"][action.id] = result
            
            original_plan.log("✅ Dynamic replanning successful")
            return context.get("action_results")
            
        except Exception as e:
            original_plan.log(f"❌ Dynamic replanning failed: {str(e)}")
            return None
    
    def _analyze_failure(self, action: Action, context: Dict) -> Dict[str, Any]:
        """Analyze why action failed"""
        return {
            "action_id": action.id,
            "error": action.error,
            "retry_count": action.retry_count,
            "failure_type": "execution_error"
        }
    
    def _adjust_goals_after_failure(self, goals: Dict, failure_analysis: Dict) -> Dict:
        """Adjust goals based on failure analysis"""
        adjusted = goals.copy()
        
        # Simplify goals after failure
        if len(adjusted["sub_goals"]) > 3:
            adjusted["sub_goals"] = adjusted["sub_goals"][:3]
        
        return adjusted
    
    def _select_alternative_strategy(
        self,
        original_strategy: PlanningStrategy,
        failure_analysis: Dict
    ) -> PlanningStrategy:
        """Select alternative strategy after failure"""
        # If complex strategy failed, fall back to simple
        if original_strategy != PlanningStrategy.SIMPLE_RECOMMENDATION:
            return PlanningStrategy.SIMPLE_RECOMMENDATION
        
        return original_strategy
    
    # ============================================================================
    # 7. EXPLANATION PLANNING (Meta-planning for explanations)
    # ============================================================================
    
    def plan_explanations(
        self,
        perception_data: Dict[str, Any],
        reasoning_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Plan which explanations to provide and in what order
        """
        
        explanation_plan = {
            "explanation_types": [],
            "detail_level": "medium",
            "include_alternatives": True,
            "include_reasoning_path": False
        }
        
        # Determine detail level based on user engagement
        user_state = perception_data.get("user_profile", {})
        engagement = user_state.get("engagement_level", "exploring")
        
        if engagement == "new_user":
            explanation_plan["detail_level"] = "simple"
            explanation_plan["explanation_types"] = ["basic_match", "key_features"]
        
        elif engagement == "engaged":
            explanation_plan["detail_level"] = "medium"
            explanation_plan["explanation_types"] = ["match_reasoning", "comparison", "alternatives"]
        
        elif engagement == "power_user":
            explanation_plan["detail_level"] = "detailed"
            explanation_plan["explanation_types"] = ["full_reasoning", "score_breakdown", "alternatives", "similar_games"]
            explanation_plan["include_reasoning_path"] = True
        
        # Check if user asked "why"
        if "why" in perception_data.get("user_query", "").lower():
            explanation_plan["detail_level"] = "detailed"
            explanation_plan["include_reasoning_path"] = True
        
        return explanation_plan
    
    # ============================================================================
    # HELPER FUNCTIONS
    # ============================================================================
    
    def _validate_plan(self, plan: Plan) -> bool:
        """Validate that plan is executable"""
        # Check for circular dependencies
        if self._has_circular_dependencies(plan.actions):
            return False
        
        # Check that all actions have valid functions
        for action in plan.actions:
            if not callable(action.function):
                return False
        
        return True
    
    def _has_circular_dependencies(self, actions: List[Action]) -> bool:
        """Check for circular dependencies in action sequence"""
        # Simple cycle detection using DFS
        action_map = {a.id: a for a in actions}
        visited = set()
        rec_stack = set()
        
        def has_cycle(action_id: str) -> bool:
            visited.add(action_id)
            rec_stack.add(action_id)
            
            action = action_map.get(action_id)
            if action:
                for dep_id in action.dependencies:
                    if dep_id not in visited:
                        if has_cycle(dep_id):
                            return True
                    elif dep_id in rec_stack:
                        return True
            
            rec_stack.remove(action_id)
            return False
        
        for action in actions:
            if action.id not in visited:
                if has_cycle(action.id):
                    return True
        
        return False
    
    def _regenerate_plan(self, goals: Dict, context: Dict) -> Plan:
        """Regenerate plan if validation fails"""
        # Fallback to simplest strategy
        actions = self._build_simple_recommendation_plan(goals, context)
        
        return Plan(
            id=f"plan_regen_{int(time.time())}",
            strategy=PlanningStrategy.SIMPLE_RECOMMENDATION,
            actions=actions,
            goals=goals,
            context=context
        )
    
    def get_execution_summary(self, plan: Plan) -> Dict[str, Any]:
        """Get summary of plan execution"""
        completed = sum(1 for a in plan.actions if a.status == ActionStatus.COMPLETED)
        failed = sum(1 for a in plan.actions if a.status == ActionStatus.FAILED)
        skipped = sum(1 for a in plan.actions if a.status == ActionStatus.SKIPPED)
        
        total_time = sum(a.get_execution_time() for a in plan.actions)
        
        return {
            "plan_id": plan.id,
            "strategy": plan.strategy.value,
            "status": plan.status,
            "actions": {
                "total": len(plan.actions),
                "completed": completed,
                "failed": failed,
                "skipped": skipped
            },
            "execution_time": total_time,
            "success_rate": completed / len(plan.actions) if plan.actions else 0
        }


# ============================================================================
# TESTING
# ============================================================================

if __name__ == "__main__":
    # Initialize planning module
    planner = AdvancedPlanningModule()
    
    # Mock perception and reasoning data
    perception_data = {
        "user_query": "I want a relaxing game",
        "intent": {"primary_intent": "recommend a game", "confidence": 0.9},
        "entities": {"genres": ["simulation"], "moods": ["relaxing"]},
        "constraints": {"hard_constraints": {}, "soft_constraints": {}},
        "conversational_context": {"interaction_count": 1},
        "user_profile": {"engagement_level": "exploring"}
    }
    
    reasoning_result = {
        "top_matches": [
            {
                "title": "Stardew Valley",
                "genre": ["Simulation", "Indie"],
                "platform": ["PC", "Console"],
                "rating": 9.1,
                "gameplay_style": ["Relaxing", "Creative"],
                "themes": ["Wholesome"],
                "final_score": 0.89
            }
        ],
        "explanations": {
            "Stardew Valley": "Perfect relaxing game with farming and community building"
        },
        "confidence": 0.85
    }
    
    # Generate plan
    plan = planner.plan(perception_data, reasoning_result)
    
    # Execute plan
    result = planner.execute_plan(plan)
    
    # Print summary
    print("\n" + "="*70)
    print("📊 EXECUTION SUMMARY")
    print("="*70)
    summary = planner.get_execution_summary(plan)
    print(f"Status: {summary['status']}")
    print(f"Actions: {summary['actions']['completed']}/{summary['actions']['total']} completed")
    print(f"Success Rate: {summary['success_rate']:.1%}")
    print(f"Total Time: {summary['execution_time']:.3f}s")