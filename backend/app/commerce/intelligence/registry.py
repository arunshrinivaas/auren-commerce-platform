"""Specialist agent & tool capability registry for AUREN Intelligence."""

from __future__ import annotations

from app.commerce.intelligence.contracts import AgentCapability, AutonomyLevel


class AgentRegistry:
    """Authoritative registry of specialist agents and their permitted tools."""

    def __init__(self) -> None:
        self._agents: dict[str, AgentCapability] = {}

    def register(self, capability: AgentCapability) -> None:
        self._agents[capability.agent_name] = capability

    def get(self, agent_name: str) -> AgentCapability | None:
        return self._agents.get(agent_name)

    def list_capabilities(self) -> list[AgentCapability]:
        return list(self._agents.values())

    def resolve_for_intent(self, intent: str) -> AgentCapability:
        for cap in self._agents.values():
            if intent in cap.permitted_intents and cap.agent_name != "auren_intelligence_orchestrator":
                return cap
        return self._agents["auren_intelligence_orchestrator"]


def build_default_registry() -> AgentRegistry:
    """Create the Phase 1 registry with core orchestrator and read-only advisory capabilities."""
    registry = AgentRegistry()
    registry.register(
        AgentCapability(
            agent_name="auren_intelligence_orchestrator",
            description="Root Google ADK orchestrator coordinating intent routing, bounded autonomy, and specialist delegation.",
            permitted_intents=("advisory_discovery", "product_comparison", "fit_guidance", "prepare_cart", "prepare_wishlist", "personal_styling"),
            permitted_tools=("search_products", "get_product_details", "compare_products", "get_product_availability", "get_fit_guidance", "list_wardrobe_items", "list_wardrobe_outfits", "search_purchasable_products"),
            max_autonomy_level=AutonomyLevel.PREPARED_ACTION,
            default_timeout_seconds=10.0,
        )
    )
    registry.register(
        AgentCapability(
            agent_name="discovery_advisor",
            description="Level 1 advisory specialist for grounded catalogue search, comparison, and availability verification.",
            permitted_intents=("advisory_discovery", "product_comparison"),
            permitted_tools=("search_products", "get_product_details", "compare_products", "get_product_availability"),
            max_autonomy_level=AutonomyLevel.ADVISORY,
            default_timeout_seconds=8.0,
        )
    )
    registry.register(
        AgentCapability(
            agent_name="fit_advisor",
            description="Level 1 advisory specialist using deterministic fit & size guidance without raw measurement exposure.",
            permitted_intents=("fit_guidance",),
            permitted_tools=("get_fit_guidance", "get_product_details"),
            max_autonomy_level=AutonomyLevel.ADVISORY,
            default_timeout_seconds=8.0,
        )
    )
    registry.register(
        AgentCapability(
            agent_name="personal_stylist",
            description="Level 1 advisory Google ADK Personal Stylist combining Digital Wardrobe items with purchasable AUREN pieces.",
            permitted_intents=("personal_styling",),
            permitted_tools=("list_wardrobe_items", "list_wardrobe_outfits", "search_purchasable_products"),
            max_autonomy_level=AutonomyLevel.ADVISORY,
            default_timeout_seconds=10.0,
        )
    )
    registry.register(
        AgentCapability(
            agent_name="outfit_visualizer",
            description="Level 1 advisory Outfit Visualizer composing editorial outfit concepts from verified catalogue & wardrobe items.",
            permitted_intents=("outfit_visualization",),
            permitted_tools=("compose_outfit", "generate_outfit_visual"),
            max_autonomy_level=AutonomyLevel.ADVISORY,
            default_timeout_seconds=15.0,
        )
    )
    registry.register(
        AgentCapability(
            agent_name="fit_intelligence",
            description="Level 1 advisory Fit Intelligence using deterministic fit_service and encrypted measurements without LLM exposure.",
            permitted_intents=("fit_intelligence", "fit_guidance"),
            permitted_tools=("get_fit_guide", "recommend_fit", "get_form_options"),
            max_autonomy_level=AutonomyLevel.ADVISORY,
            default_timeout_seconds=8.0,
        )
    )
    registry.register(
        AgentCapability(
            agent_name="post_purchase_care",
            description="Level 1 advisory Post-Purchase Care Agent retrieving verified product care, answering care questions, and managing customer-consented reminders.",
            permitted_intents=("post_purchase_care",),
            permitted_tools=("get_order_care", "get_product_care", "answer_care_question", "manage_care_reminder"),
            max_autonomy_level=AutonomyLevel.ADVISORY,
            default_timeout_seconds=8.0,
        )
    )
    registry.register(
        AgentCapability(
            agent_name="personalisation_engine",
            description="Level 1 advisory deterministic Personalisation Engine separating explicit preferences from consented behavioural signals.",
            permitted_intents=("personalisation",),
            permitted_tools=("get_personalised_recommendations", "get_preference_profile"),
            max_autonomy_level=AutonomyLevel.ADVISORY,
            default_timeout_seconds=5.0,
        )
    )
    registry.register(
        AgentCapability(
            agent_name="commerce_intelligence",
            description="Level 1 advisory Commerce Intelligence for discovery, outfit completion, read-only cart guidance, and replenishment.",
            permitted_intents=("commerce_discovery", "complete_look", "cart_insights", "replenishment"),
            permitted_tools=("discover_products", "complete_look", "cart_insights", "post_purchase_insights"),
            max_autonomy_level=AutonomyLevel.ADVISORY,
            default_timeout_seconds=6.0,
        )
    )
    registry.register(
        AgentCapability(
            agent_name="commerce_workflows",
            description="Level 2 prepared-action Autonomous Commerce Workflow Engine requiring explicit customer approval before persistence.",
            permitted_intents=("workflow_shopping_list", "workflow_outfit_planning", "workflow_care_reminder", "workflow_personal_shopping"),
            permitted_tools=("create_workflow", "approve_workflow", "resume_workflow", "cancel_workflow"),
            max_autonomy_level=AutonomyLevel.PREPARED_ACTION,
            default_timeout_seconds=15.0,
        )
    )
    registry.register(
        AgentCapability(
            agent_name="unified_customer_intelligence",
            description="Permission-scoped Unified Customer Intelligence Engine assembling confirmed profile, wardrobe, purchases, and consented behavioural signals.",
            permitted_intents=("customer_context", "feedback_learning"),
            permitted_tools=("assemble_customer_context", "record_intelligence_feedback"),
            max_autonomy_level=AutonomyLevel.ADVISORY,
            default_timeout_seconds=5.0,
        )
    )
    registry.register(
        AgentCapability(
            agent_name="occasion_intelligence",
            description="Occasion & Outfit Optimisation Engine coordinating wardrobe-first outfits against budget, colour exclusions, and availability.",
            permitted_intents=("occasion_outfit_optimisation",),
            permitted_tools=("assemble_customer_context", "wardrobe_match", "budget_optimise"),
            max_autonomy_level=AutonomyLevel.ADVISORY,
            default_timeout_seconds=8.0,
        )
    )
    return registry
