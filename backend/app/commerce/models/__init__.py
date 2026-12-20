"""Export all AUREN commerce ORM models for metadata registration."""

from app.commerce.models.bespoke import ProductConfiguration
from app.commerce.models.care import CareHistoryModel, CareReminderModel
from app.commerce.models.cart import Cart, CartItem
from app.commerce.models.catalog import (
    Category,
    Collection,
    Product,
    ProductImage,
    ProductVariant,
)
from app.commerce.models.concierge import (
    ConciergeMessage,
    ConciergePreference,
    ConciergeSession,
)
from app.commerce.models.customer import Customer, CustomerAddress
from app.commerce.models.department import Department
from app.commerce.models.discovery import ComparisonItem, RecentlyViewedItem
from app.commerce.models.department_specs import (
    ProductApparelSpec,
    ProductBatch,
    ProductCurationProfile,
    ProductObjectSpec,
    ProductRitualSpec,
)
from app.commerce.models.fit import ProductFitGuide
from app.commerce.models.form import (
    AssignmentAuditLog,
    BespokeCommission,
    BespokeOption,
    BespokeOptionGroup,
    CustomerApproval,
    FormBasePattern,
    FormFabricMaterial,
    ManufacturingOrder,
    ManufacturingStageLog,
    OrderMeasurementSnapshot,
    PatternRevision,
    ProductPatternBinding,
    StaffMeasurementGrant,
)
from app.commerce.models.inquiry import ContactInquiry, ProductEnquiry
from app.commerce.models.inventory import InventoryMovement
from app.commerce.models.intelligence import (
    AgentActionAuditLogModel,
    AgentActionProposalModel,
    AgentApprovalModel,
    AgentExecutionTraceModel,
    OutfitVisualizationModel,
    StylistOutfitRecordModel,
    StylistRecommendationModel,
)
from app.commerce.models.wardrobe import (
    WardrobeItem,
    WardrobeItemAttribute,
    WardrobeItemImage,
    WardrobeOutfit,
    WardrobeOutfitItem,
)
from app.commerce.models.membership import (
    CustomerMembership,
    MembershipAuditLog,
    MembershipTier,
    RoleAuditLog,
)
from app.commerce.models.order import Order, OrderItem
from app.commerce.models.outbox import CommerceOutboxEvent, InternalRecoveryRecord
from app.commerce.models.personalisation import (
    BehaviouralEventModel,
    CustomerPersonalisationProfileModel,
)
from app.commerce.models.privacy import (
    ConsentAuditLog,
    CustomerConsent,
    CustomerMeasurementProfile,
    MeasurementAccessLog,
)
from app.commerce.models.rag import RagChunk, RagDocument
from app.commerce.models.reviews import (
    ProductReview,
    ReviewAttribute,
    ReviewAuditLog,
    ReviewEligibility,
    ReviewMedia,
    ReviewReport,
    ReviewResponse,
    ReviewVote,
)
from app.commerce.models.wishlist import SavedCollection, SavedCollectionItem
from app.commerce.models.workflow import (
    CommerceWorkflowModel,
    CommerceWorkflowStepModel,
)

__all__ = [
    "Department",
    "Category",
    "Collection",
    "Product",
    "ProductImage",
    "ProductVariant",
    "ProductApparelSpec",
    "ProductRitualSpec",
    "ProductObjectSpec",
    "ProductCurationProfile",
    "ProductBatch",
    "FormBasePattern",
    "ProductPatternBinding",
    "FormFabricMaterial",
    "BespokeOptionGroup",
    "BespokeOption",
    "BespokeCommission",
    "PatternRevision",
    "CustomerApproval",
    "ManufacturingOrder",
    "ManufacturingStageLog",
    "OrderMeasurementSnapshot",
    "StaffMeasurementGrant",
    "AssignmentAuditLog",
    "ProductConfiguration",
    "Customer",
    "CustomerAddress",
    "MembershipTier",
    "CustomerMembership",
    "MembershipAuditLog",
    "RoleAuditLog",
    "CustomerConsent",
    "ConsentAuditLog",
    "CustomerMeasurementProfile",
    "CareHistoryModel",
    "CareReminderModel",
    "CustomerPersonalisationProfileModel",
    "BehaviouralEventModel",
    "CommerceWorkflowModel",
    "CommerceWorkflowStepModel",
    "MeasurementAccessLog",
    "Cart",
    "CartItem",
    "Order",
    "OrderItem",
    "CommerceOutboxEvent",
    "InternalRecoveryRecord",
    "ContactInquiry",
    "ProductEnquiry",
    "InventoryMovement",
    "AgentExecutionTraceModel",
    "StylistRecommendationModel",
    "StylistOutfitRecordModel",
    "OutfitVisualizationModel",
    "AgentActionProposalModel",
    "AgentApprovalModel",
    "AgentActionAuditLogModel",
    "WardrobeItem",
    "WardrobeItemImage",
    "WardrobeItemAttribute",
    "WardrobeOutfit",
    "WardrobeOutfitItem",
    "ProductReview",
    "ReviewAttribute",
    "ReviewMedia",
    "ReviewVote",
    "ReviewReport",
    "ReviewResponse",
    "ReviewEligibility",
    "ReviewAuditLog",
    "ProductFitGuide",
    "SavedCollection",
    "SavedCollectionItem",
    "RecentlyViewedItem",
    "ComparisonItem",
    "RagDocument",
    "RagChunk",
    "ConciergeSession",
    "ConciergeMessage",
    "ConciergePreference",
]
