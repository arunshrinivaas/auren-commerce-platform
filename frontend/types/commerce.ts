export interface Category {
  id: string;
  slug: string;
  name: string;
  description: string;
  display_order: number;
  department_slug?: string;
  department_name?: string;
  product_count: number;
}

export interface Collection {
  id: string;
  slug: string;
  name: string;
  subtitle: string;
  editorial_copy: string;
  hero_image_path: string | null;
  is_featured: boolean;
  display_order: number;
}

export interface ProductImage {
  id: string;
  image_path: string | null;
  alt_text: string;
  color_name: string | null;
  display_order: number;
  is_primary: boolean;
}

export interface ProductColor {
  name: string;
  hex: string;
}

export interface ProductVariant {
  id: string;
  sku: string;
  color_name: string;
  color_hex: string;
  size: string;
  stock_quantity: number;
  in_stock: boolean;
  effective_price_paise: number;
}

export interface ProductListItem {
  id: string;
  slug: string;
  sku_prefix: string;
  name: string;
  subtitle: string;
  price_paise: number;
  currency: string;
  category_slug: string;
  category_name: string;
  department_slug?: string;
  department_name?: string;
  collection_slug: string | null;
  collection_name: string | null;
  approval_status?: string;
  availability_state?: "AVAILABLE" | "UNAVAILABLE" | "INACTIVE";
  image_readiness?: "READY" | "COMING_SOON";
  is_purchasable?: boolean;
  is_coming_soon?: boolean;
  provenance_label?: string | null;
  is_new_arrival: boolean;
  is_featured: boolean;
  in_stock: boolean;
  available_colors: ProductColor[];
  available_sizes: string[];
  primary_image: ProductImage | null;
}

export interface ProductDetail extends ProductListItem {
  description: string;
  fabric_and_care: string;
  fit_notes: string;
  images: ProductImage[];
  variants: ProductVariant[];
}

export interface PaginatedProducts {
  items: ProductListItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface InventoryMovement {
  id: string;
  product_id: string;
  variant_id: string;
  sku: string;
  movement_type: string;
  quantity_change: number;
  previous_stock_quantity: number;
  resulting_stock_quantity: number;
  reason: string;
  actor_id: string;
  idempotency_key?: string | null;
  created_at: string;
}

export interface InventoryVariantRow {
  variant_id: string;
  product_id: string;
  product_slug: string;
  product_name: string;
  department_slug: string;
  department_name: string;
  category_name: string;
  sku: string;
  color_name: string;
  size: string;
  stock_quantity: number;
  approval_status: string;
  image_readiness: "READY" | "COMING_SOON";
  availability_state: "AVAILABLE" | "UNAVAILABLE" | "INACTIVE";
  is_purchasable: boolean;
  is_active: boolean;
}

export interface InventoryOverview {
  variants: InventoryVariantRow[];
  movements: InventoryMovement[];
  total_variants: number;
}

export interface InventoryReceiveResponse {
  idempotent_replay: boolean;
  variant_id: string;
  product_id: string;
  sku: string;
  previous_stock_quantity: number;
  resulting_stock_quantity: number;
  approval_status: string;
  availability_state: "AVAILABLE" | "UNAVAILABLE" | "INACTIVE";
  is_purchasable: boolean;
  movement: InventoryMovement;
}

export interface RecoveryOutboxEvent {
  id: string;
  event_type: string;
  merchant_reference: string;
  correlation_id: string;
  topic: string;
  status: string;
  retry_count: number;
  last_error: string | null;
  created_at: string | null;
  published_at: string | null;
}

export interface InternalRecoveryStatusRecord {
  id: string;
  operation_type: string;
  merchant_reference: string;
  external_request_id: string;
  requested_by_service: string;
  status: string;
  order_status: string | null;
  payment_status: string | null;
  created_at: string | null;
}

export interface AdminRecoveryStatusResponse {
  outbox_summary: Record<string, number>;
  recent_outbox_events: RecoveryOutboxEvent[];
  recovery_records: InternalRecoveryStatusRecord[];
}

export interface CollectionDetail {
  collection: Collection;
  products: ProductListItem[];
}

export interface CartItem {
  id: string;
  variant_id: string | null;
  configuration_id?: string | null;
  fulfillment_mode?: string;
  configuration_summary?: string | null;
  sku: string;
  product_id: string;
  product_slug: string;
  product_name: string;
  color_name: string;
  color_hex: string;
  size: string;
  quantity: number;
  unit_price_paise: number;
  line_total_paise: number;
  available_stock: number;
  image_path: string | null;
  image_alt: string;
}

export interface Cart {
  id: string;
  session_token: string;
  currency: string;
  items: CartItem[];
  item_count: number;
  subtotal_paise: number;
  shipping_paise: number;
  free_shipping_threshold_paise: number;
  total_paise: number;
}

export interface Address {
  id?: string;
  label?: string;
  recipient_name: string;
  line1: string;
  line2?: string | null;
  city: string;
  state: string;
  postal_code: string;
  country: string;
  phone?: string | null;
  is_default?: boolean;
}

export interface Customer {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  phone: string | null;
  role?: string;
  created_at: string;
  addresses: Address[];
}

export interface AuthResponse {
  token: {
    access_token?: string;
    token_type: string;
    expires_in: number;
  };
  customer: Customer;
}

export interface OrderItem {
  id: string;
  variant_id: string | null;
  configuration_id?: string | null;
  fulfillment_mode?: string;
  fulfilment_status?: string;
  delivered_at?: string | null;
  eligible_for_wardrobe?: boolean;
  product_name: string;
  variant_label: string;
  sku: string;
  quantity: number;
  unit_price_paise: number;
  line_total_paise: number;
  pricing_version?: number | null;
  price_breakdown?: FormPriceBreakdown | null;
  configuration_snapshot?: Record<string, unknown> | null;
  production_code?: string | null;
  manufacturing_status?: string | null;
}

export interface ManufacturingOrderDetail {
  id: string;
  production_code: string;
  order_item_id: string;
  commission_id?: string | null;
  fulfillment_mode: string;
  status: string;
  created_at: string;
  updated_at: string;
}





export interface PersonalisationProfile {
  customer_id: string;
  personalisation_consent: boolean;
  behavioural_consent: boolean;
  preferred_categories: string[];
  preferred_colors: string[];
  preferred_styles: string[];
  preferred_fits: string[];
  preferred_occasions: string[];
  excluded_categories: string[];
  excluded_product_ids: string[];
  budget_min_paise?: number | null;
  budget_max_paise?: number | null;
  has_fit_profile: boolean;
  excluded_colors?: string[];
  preferred_materials?: string[];
  appearance_preferences?: Record<string, string>;
  preferred_units?: "cm" | "in";
  preferred_sizes?: Record<string, string>;
  attribute_provenance?: Record<string, AttributeProvenance>;
  completeness_percent?: number;
  confirmed_count?: number;
  inferred_count?: number;
  updated_at?: string | null;
}

export interface PersonalisedProduct {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  category_slug: string;
  category_name: string;
  price_paise: number;
  currency: string;
  primary_image_path?: string | null;
  score: number;
  explicit_reasons: string[];
  inferred_reasons: string[];
  explanation: string;
}

export interface PersonalisedRecommendations {
  is_personalised: boolean;
  is_cold_start: boolean;
  personalisation_consent: boolean;
  behavioural_consent: boolean;
  items: PersonalisedProduct[];
}



export interface CommerceProductRec {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  category_slug: string;
  category_name: string;
  price_paise: number;
  currency: string;
  primary_image_path?: string | null;
  reason: string;
  owned_in_wardrobe: boolean;
}

export interface CompleteLookResponse {
  anchor_product_id: string;
  anchor_product_name: string;
  items: CommerceProductRec[];
  owned_matching_count: number;
}

export interface CartInsightNotice {
  kind: "INCOMPLETE_OUTFIT" | "CONFIG_CHECK" | "FIT_GUIDANCE" | "CARE_NOTE";
  message: string;
}

export interface CartIntelligenceResponse {
  item_count: number;
  notices: CartInsightNotice[];
  complementary_items: CommerceProductRec[];
}

export interface ReplenishmentCandidate {
  product_id: string;
  slug: string;
  name: string;
  volume_ml?: number | null;
  shelf_life_months?: number | null;
  usage_ritual: string;
  note: string;
}

export interface PostPurchaseInsightsResponse {
  purchased_count: number;
  replenishment_candidates: ReplenishmentCandidate[];
  complementary_items: CommerceProductRec[];
  styling_note: string;
}



export interface ManufacturingStageLog {
  id: string;
  from_status: string | null;
  to_status: string;
  actor_id: string;
  actor_role: string;
  reason: string;
  created_at: string;
}

export interface AssignmentAuditLog {
  id: string;
  target_type: string;
  target_id: string;
  previous_staff_id: string | null;
  new_staff_id: string | null;
  admin_id: string;
  reason: string;
  created_at: string;
}

export interface StaffCandidate {
  id: string;
  first_name: string;
  last_name: string;
  email: string;
  role: string;
}

export interface AtelierManufacturingSummary {
  id: string;
  production_code: string;
  order_number: string;
  order_item_id: string;
  product_name: string;
  variant_label: string;
  fulfillment_mode: string;
  status: string;
  previous_status: string | null;
  assigned_atelier_id: string | null;
  commission_id: string | null;
  commission_number: string | null;
  has_measurement_snapshot: boolean;
  created_at: string;
  updated_at: string;
}





export interface PersonalisationProfile {
  customer_id: string;
  personalisation_consent: boolean;
  behavioural_consent: boolean;
  preferred_categories: string[];
  preferred_colors: string[];
  preferred_styles: string[];
  preferred_fits: string[];
  preferred_occasions: string[];
  excluded_categories: string[];
  excluded_product_ids: string[];
  budget_min_paise?: number | null;
  budget_max_paise?: number | null;
  has_fit_profile: boolean;
  excluded_colors?: string[];
  preferred_materials?: string[];
  appearance_preferences?: Record<string, string>;
  preferred_units?: "cm" | "in";
  preferred_sizes?: Record<string, string>;
  attribute_provenance?: Record<string, AttributeProvenance>;
  completeness_percent?: number;
  confirmed_count?: number;
  inferred_count?: number;
  updated_at?: string | null;
}

export interface PersonalisedProduct {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  category_slug: string;
  category_name: string;
  price_paise: number;
  currency: string;
  primary_image_path?: string | null;
  score: number;
  explicit_reasons: string[];
  inferred_reasons: string[];
  explanation: string;
}

export interface PersonalisedRecommendations {
  is_personalised: boolean;
  is_cold_start: boolean;
  personalisation_consent: boolean;
  behavioural_consent: boolean;
  items: PersonalisedProduct[];
}



export interface CommerceProductRec {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  category_slug: string;
  category_name: string;
  price_paise: number;
  currency: string;
  primary_image_path?: string | null;
  reason: string;
  owned_in_wardrobe: boolean;
}

export interface CompleteLookResponse {
  anchor_product_id: string;
  anchor_product_name: string;
  items: CommerceProductRec[];
  owned_matching_count: number;
}

export interface CartInsightNotice {
  kind: "INCOMPLETE_OUTFIT" | "CONFIG_CHECK" | "FIT_GUIDANCE" | "CARE_NOTE";
  message: string;
}

export interface CartIntelligenceResponse {
  item_count: number;
  notices: CartInsightNotice[];
  complementary_items: CommerceProductRec[];
}

export interface ReplenishmentCandidate {
  product_id: string;
  slug: string;
  name: string;
  volume_ml?: number | null;
  shelf_life_months?: number | null;
  usage_ritual: string;
  note: string;
}

export interface PostPurchaseInsightsResponse {
  purchased_count: number;
  replenishment_candidates: ReplenishmentCandidate[];
  complementary_items: CommerceProductRec[];
  styling_note: string;
}



export interface AtelierManufacturingDetail extends ManufacturingOrderDetail {
  fabric_id: string | null;
  fabric_reserved_mm: number;
  fabric_consumed: boolean;
  assigned_atelier_id: string | null;
  spec_snapshot: Record<string, unknown>;
  instructions_text: string;
  order_number: string;
  product_name: string;
  variant_label: string;
  commission_number: string | null;
  approved_revision_number: number | null;
  has_measurement_snapshot: boolean;
  has_active_measurement_grant: boolean;
  stage_logs: ManufacturingStageLog[];
  assignment_logs: AssignmentAuditLog[];
  staff_candidates: StaffCandidate[];
}

export interface Order {
  id: string;
  order_number: string;
  email: string;
  status: string;
  payment_status: string;
  is_simulated_payment: boolean;
  payment_notice: string;
  currency: string;
  subtotal_paise: number;
  shipping_paise: number;
  tax_paise: number;
  total_paise: number;
  shipping_method: "Standard" | "Express";
  shipping_address: Address;
  billing_address: Address | null;
  created_at: string;
  items: OrderItem[];
  receipt_token?: string | null;
}

export interface ContactInquiryResponse {
  id: string;
  name: string;
  email: string;
  subject: string;
  status: string;
  created_at: string;
}

export interface FormProductSummary {
  id: string;
  slug: string;
  sku_prefix: string;
  name: string;
  subtitle: string;
  price_paise: number;
  currency: string;
  fulfillment_mode: "CUSTOMISED_ESSENTIAL" | "ATELIER_BESPOKE";
  required_membership_tier: "STANDARD" | "PRIVE" | "ATELIER";
  primary_image_path: string | null;
}

export interface FormPattern {
  id: string;
  pattern_code: string;
  pattern_version: number;
  garment_type: string;
  measurement_schema: {
    required?: string[];
    bounds?: Record<string, [number, number]>;
  };
  fabric_consumption_mm: number;
}

export interface FormFabric {
  id: string;
  material_code: string;
  fabric_version: number;
  name: string;
  composition: string;
  surcharge_paise: number;
  available_meters_mm: number;
  required_membership_tier: string;
  eligible: boolean;
}

export interface BespokeOption {
  id: string;
  option_code: string;
  option_version: number;
  label: string;
  charge_category: string;
  surcharge_paise: number;
  required_membership_tier: string;
  eligible: boolean;
  compatible_pattern_codes?: string[];
  incompatible_option_codes?: string[];
}

export interface BespokeOptionGroup {
  id: string;
  group_code: string;
  name: string;
  is_required: boolean;
  options: BespokeOption[];
}

export interface FormProductOptions {
  product_id: string;
  slug: string;
  fulfillment_mode: "CUSTOMISED_ESSENTIAL" | "ATELIER_BESPOKE";
  base_price_paise: number;
  patterns: FormPattern[];
  fabrics: FormFabric[];
  option_groups: BespokeOptionGroup[];
}

export interface FormPriceBreakdown {
  base_product_price_paise: number;
  fabric_surcharge_paise: number;
  construction_and_finishing_paise: number;
  personalisation_paise: number;
  bespoke_development_paise: number;
  total_unit_price_paise: number;
}

export interface FormConfigurationPreview {
  price_breakdown: FormPriceBreakdown;
  computed_unit_price_paise: number;
  config_hash: string;
}

export interface FormConfigurationCreatePayload {
  product_slug: string;
  pattern_id: string;
  fabric_id: string;
  option_ids: string[];
  measurement_profile_id?: string | null;
  commission_id?: string | null;
}

export interface FormConfigurationOut {
  id: string;
  product_id: string;
  pattern_id: string;
  pattern_version: number;
  fabric_id: string;
  fabric_version: number;
  measurement_profile_id: string | null;
  measurement_revision: number | null;
  selected_options: Array<{
    option_id: string;
    option_code: string;
    option_version: number;
    label: string;
    charge_category: string;
    surcharge_paise: number;
  }>;
  price_breakdown: FormPriceBreakdown;
  computed_unit_price_paise: number;
  pricing_version: number;
  config_hash: string;
  status: string;
  created_at: string;
}

export interface CustomerConsent {
  consent_type: "MEASUREMENT_STORAGE" | "BESPOKE_PRODUCTION" | string;
  granted: boolean;
  policy_version: string;
  granted_at: string | null;
  revoked_at: string | null;
  updated_at: string;
}

export interface ConsentAuditEntry {
  id: string;
  consent_type: string;
  action: string;
  policy_version: string;
  created_at: string;
}

export interface AttributeProvenance {
  source: string;
  is_validated: boolean;
  confidence: number;
  updated_at?: string | null;
  impact_explanation: string;
}

export interface MeasurementProfile {
  id: string;
  profile_label: string;
  measurements: Record<string, number>;
  key_version: number;
  payload_version: number;
  measurement_version: number;
  source?: "CUSTOMER_CONFIRMED" | "CAMERA_ESTIMATED" | "MANUAL_DRAFT";
  is_validated?: boolean;
  confidence?: number;
  units?: "cm" | "in";
  validated_at?: string | null;
  active_configuration_count: number;
  retention_expires_at: string | null;
  created_at: string;
  updated_at: string;
}





export interface PersonalisationProfile {
  customer_id: string;
  personalisation_consent: boolean;
  behavioural_consent: boolean;
  preferred_categories: string[];
  preferred_colors: string[];
  preferred_styles: string[];
  preferred_fits: string[];
  preferred_occasions: string[];
  excluded_categories: string[];
  excluded_product_ids: string[];
  budget_min_paise?: number | null;
  budget_max_paise?: number | null;
  has_fit_profile: boolean;
  excluded_colors?: string[];
  preferred_materials?: string[];
  appearance_preferences?: Record<string, string>;
  preferred_units?: "cm" | "in";
  preferred_sizes?: Record<string, string>;
  attribute_provenance?: Record<string, AttributeProvenance>;
  completeness_percent?: number;
  confirmed_count?: number;
  inferred_count?: number;
  updated_at?: string | null;
}

export interface PersonalisedProduct {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  category_slug: string;
  category_name: string;
  price_paise: number;
  currency: string;
  primary_image_path?: string | null;
  score: number;
  explicit_reasons: string[];
  inferred_reasons: string[];
  explanation: string;
}

export interface PersonalisedRecommendations {
  is_personalised: boolean;
  is_cold_start: boolean;
  personalisation_consent: boolean;
  behavioural_consent: boolean;
  items: PersonalisedProduct[];
}



export interface CommerceProductRec {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  category_slug: string;
  category_name: string;
  price_paise: number;
  currency: string;
  primary_image_path?: string | null;
  reason: string;
  owned_in_wardrobe: boolean;
}

export interface CompleteLookResponse {
  anchor_product_id: string;
  anchor_product_name: string;
  items: CommerceProductRec[];
  owned_matching_count: number;
}

export interface CartInsightNotice {
  kind: "INCOMPLETE_OUTFIT" | "CONFIG_CHECK" | "FIT_GUIDANCE" | "CARE_NOTE";
  message: string;
}

export interface CartIntelligenceResponse {
  item_count: number;
  notices: CartInsightNotice[];
  complementary_items: CommerceProductRec[];
}

export interface ReplenishmentCandidate {
  product_id: string;
  slug: string;
  name: string;
  volume_ml?: number | null;
  shelf_life_months?: number | null;
  usage_ritual: string;
  note: string;
}

export interface PostPurchaseInsightsResponse {
  purchased_count: number;
  replenishment_candidates: ReplenishmentCandidate[];
  complementary_items: CommerceProductRec[];
  styling_note: string;
}



export interface MeasurementProfileCreatePayload {
  profile_label: string;
  measurements: Record<string, number>;
  source?: "CUSTOMER_CONFIRMED" | "CAMERA_ESTIMATED" | "MANUAL_DRAFT";
  confidence?: number;
  units?: "cm" | "in";
}

export interface MeasurementProfileUpdatePayload {
  profile_label?: string;
  measurements?: Record<string, number>;
  source?: "CUSTOMER_CONFIRMED" | "CAMERA_ESTIMATED" | "MANUAL_DRAFT";
  confidence?: number;
  units?: "cm" | "in";
  confirm_overwrite?: boolean;
}

export interface BespokeCommission {
  id: string;
  commission_number: string;
  customer_id: string;
  product_id: string;
  product_slug?: string | null;
  product_name?: string | null;
  assigned_atelier_id?: string | null;
  status: string;
  consultation_scheduled_at?: string | null;
  consultation_notes: string;
  bespoke_fee_paise: number;
  created_at: string;
  updated_at: string;
}





export interface PersonalisationProfile {
  customer_id: string;
  personalisation_consent: boolean;
  behavioural_consent: boolean;
  preferred_categories: string[];
  preferred_colors: string[];
  preferred_styles: string[];
  preferred_fits: string[];
  preferred_occasions: string[];
  excluded_categories: string[];
  excluded_product_ids: string[];
  budget_min_paise?: number | null;
  budget_max_paise?: number | null;
  has_fit_profile: boolean;
  excluded_colors?: string[];
  preferred_materials?: string[];
  appearance_preferences?: Record<string, string>;
  preferred_units?: "cm" | "in";
  preferred_sizes?: Record<string, string>;
  attribute_provenance?: Record<string, AttributeProvenance>;
  completeness_percent?: number;
  confirmed_count?: number;
  inferred_count?: number;
  updated_at?: string | null;
}

export interface PersonalisedProduct {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  category_slug: string;
  category_name: string;
  price_paise: number;
  currency: string;
  primary_image_path?: string | null;
  score: number;
  explicit_reasons: string[];
  inferred_reasons: string[];
  explanation: string;
}

export interface PersonalisedRecommendations {
  is_personalised: boolean;
  is_cold_start: boolean;
  personalisation_consent: boolean;
  behavioural_consent: boolean;
  items: PersonalisedProduct[];
}



export interface CommerceProductRec {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  category_slug: string;
  category_name: string;
  price_paise: number;
  currency: string;
  primary_image_path?: string | null;
  reason: string;
  owned_in_wardrobe: boolean;
}

export interface CompleteLookResponse {
  anchor_product_id: string;
  anchor_product_name: string;
  items: CommerceProductRec[];
  owned_matching_count: number;
}

export interface CartInsightNotice {
  kind: "INCOMPLETE_OUTFIT" | "CONFIG_CHECK" | "FIT_GUIDANCE" | "CARE_NOTE";
  message: string;
}

export interface CartIntelligenceResponse {
  item_count: number;
  notices: CartInsightNotice[];
  complementary_items: CommerceProductRec[];
}

export interface ReplenishmentCandidate {
  product_id: string;
  slug: string;
  name: string;
  volume_ml?: number | null;
  shelf_life_months?: number | null;
  usage_ritual: string;
  note: string;
}

export interface PostPurchaseInsightsResponse {
  purchased_count: number;
  replenishment_candidates: ReplenishmentCandidate[];
  complementary_items: CommerceProductRec[];
  styling_note: string;
}



export interface CustomerPatternRevision {
  id: string;
  commission_id: string;
  revision_number: number;
  pattern_notes: string;
  status: string;
  created_at: string;
}

export interface CustomerApproval {
  id: string;
  pattern_revision_id: string;
  approval_hash: string;
  notes: string;
  approved_at: string;
}

export interface CommissionManufacturingSummary {
  production_code: string;
  status: string;
  updated_at: string;
}

export interface BespokeCommissionDetail extends BespokeCommission {
  revisions: CustomerPatternRevision[];
  approvals: CustomerApproval[];
  manufacturing_order?: CommissionManufacturingSummary | null;
}

/**
 * Reserved contract interfaces for future Reviews & Questions milestone.
 * Not fabricated in UI until backend endpoints are implemented.
 */
export interface ReviewMedia {
  id: string;
  url: string;
  mime_type: string;
  width: number;
  height: number;
  moderation_status: string;
  exif_stripped: boolean;
}

export interface ReviewResponse {
  id: string;
  body: string;
  created_at: string;
  updated_at: string;
}





export interface PersonalisationProfile {
  customer_id: string;
  personalisation_consent: boolean;
  behavioural_consent: boolean;
  preferred_categories: string[];
  preferred_colors: string[];
  preferred_styles: string[];
  preferred_fits: string[];
  preferred_occasions: string[];
  excluded_categories: string[];
  excluded_product_ids: string[];
  budget_min_paise?: number | null;
  budget_max_paise?: number | null;
  has_fit_profile: boolean;
  excluded_colors?: string[];
  preferred_materials?: string[];
  appearance_preferences?: Record<string, string>;
  preferred_units?: "cm" | "in";
  preferred_sizes?: Record<string, string>;
  attribute_provenance?: Record<string, AttributeProvenance>;
  completeness_percent?: number;
  confirmed_count?: number;
  inferred_count?: number;
  updated_at?: string | null;
}

export interface PersonalisedProduct {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  category_slug: string;
  category_name: string;
  price_paise: number;
  currency: string;
  primary_image_path?: string | null;
  score: number;
  explicit_reasons: string[];
  inferred_reasons: string[];
  explanation: string;
}

export interface PersonalisedRecommendations {
  is_personalised: boolean;
  is_cold_start: boolean;
  personalisation_consent: boolean;
  behavioural_consent: boolean;
  items: PersonalisedProduct[];
}



export interface CommerceProductRec {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  category_slug: string;
  category_name: string;
  price_paise: number;
  currency: string;
  primary_image_path?: string | null;
  reason: string;
  owned_in_wardrobe: boolean;
}

export interface CompleteLookResponse {
  anchor_product_id: string;
  anchor_product_name: string;
  items: CommerceProductRec[];
  owned_matching_count: number;
}

export interface CartInsightNotice {
  kind: "INCOMPLETE_OUTFIT" | "CONFIG_CHECK" | "FIT_GUIDANCE" | "CARE_NOTE";
  message: string;
}

export interface CartIntelligenceResponse {
  item_count: number;
  notices: CartInsightNotice[];
  complementary_items: CommerceProductRec[];
}

export interface ReplenishmentCandidate {
  product_id: string;
  slug: string;
  name: string;
  volume_ml?: number | null;
  shelf_life_months?: number | null;
  usage_ritual: string;
  note: string;
}

export interface PostPurchaseInsightsResponse {
  purchased_count: number;
  replenishment_candidates: ReplenishmentCandidate[];
  complementary_items: CommerceProductRec[];
  styling_note: string;
}



export interface ReviewAttributes {
  quality_rating?: number | null;
  fit_rating?: number | null;
  comfort_rating?: number | null;
  value_rating?: number | null;
  category_ratings?: Record<string, number>;
  positive_themes?: string[];
  complaint_themes?: string[];
  quality_flags?: string[];
}

export interface ProductReview {
  id: string;
  product_id: string;
  customer_id: string;
  author_name: string;
  rating: number;
  title: string;
  body: string;
  fit_feedback?: "RUNS_SMALL" | "TRUE_TO_SIZE" | "RUNS_LARGE" | null;
  verified_purchase: boolean;
  status: string;
  review_origin?: "CUSTOMER" | "SYNTHETIC_DEMO";
  is_demo?: boolean;
  helpful_count: number;
  viewer_has_voted: boolean;
  is_owner: boolean;
  attributes?: ReviewAttributes | null;
  media: ReviewMedia[];
  auren_response?: ReviewResponse | null;
  edited_at?: string | null;
  created_at: string;
}

export interface AttributeAverages {
  quality: number | null;
  fit: number | null;
  comfort: number | null;
  value: number | null;
}

export interface FitBreakdown {
  RUNS_SMALL: number;
  TRUE_TO_SIZE: number;
  RUNS_LARGE: number;
}

export interface ViewerEligibility {
  can_review: boolean;
  has_reviewed: boolean;
  reason: string;
}

export interface ProductReviewSummary {
  product_slug: string;
  is_coming_soon: boolean;
  average_rating: number | null;
  total_reviews: number;
  genuine_review_average?: number | null;
  genuine_review_count?: number;
  demo_review_average?: number | null;
  demo_review_count?: number;
  demo_reviews_enabled?: boolean;
  distribution: Record<number, number>;
  attribute_averages: AttributeAverages;
  category_attribute_averages?: Record<string, number>;
  fit_breakdown: FitBreakdown;
  viewer_eligibility?: ViewerEligibility | null;
  reviews: ProductReview[];
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ProductQuestion {
  id: string;
  question: string;
  answer: string | null;
  answered_by?: string | null;
  created_at: string;
}

export interface SizeChartRow {
  size: string;
  in_stock: boolean;
  measurements: Record<string, [number, number] | number[] | number>;
}

export interface WardrobeAttributes {
  dominant_colors: string[];
  pattern: string;
  silhouette: string;
  style: string;
  visible_features: string[];
  material?: string | null;
  material_confirmed: boolean;
  ai_proposed?: Record<string, unknown> | null;
  ai_confidence?: number | null;
  customer_confirmed: boolean;
}

export interface WardrobeImage {
  id: string;
  url: string;
  mime_type: string;
  width: number;
  height: number;
  exif_stripped: boolean;
  created_at: string;
}

export interface WardrobeItem {
  id: string;
  customer_id: string;
  source_type: "CUSTOMER_OWNED" | "AUREN_PURCHASED";
  product_id?: string | null;
  product_slug?: string | null;
  product_image_path?: string | null;
  order_item_id?: string | null;
  category: string;
  garment_type: string;
  name: string;
  notes: string;
  is_favourite: boolean;
  processing_status: string;
  attributes: WardrobeAttributes;
  images: WardrobeImage[];
  duplicate_warning?: boolean;
  created_at: string;
  updated_at: string;
}





export interface PersonalisationProfile {
  customer_id: string;
  personalisation_consent: boolean;
  behavioural_consent: boolean;
  preferred_categories: string[];
  preferred_colors: string[];
  preferred_styles: string[];
  preferred_fits: string[];
  preferred_occasions: string[];
  excluded_categories: string[];
  excluded_product_ids: string[];
  budget_min_paise?: number | null;
  budget_max_paise?: number | null;
  has_fit_profile: boolean;
  excluded_colors?: string[];
  preferred_materials?: string[];
  appearance_preferences?: Record<string, string>;
  preferred_units?: "cm" | "in";
  preferred_sizes?: Record<string, string>;
  attribute_provenance?: Record<string, AttributeProvenance>;
  completeness_percent?: number;
  confirmed_count?: number;
  inferred_count?: number;
  updated_at?: string | null;
}

export interface PersonalisedProduct {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  category_slug: string;
  category_name: string;
  price_paise: number;
  currency: string;
  primary_image_path?: string | null;
  score: number;
  explicit_reasons: string[];
  inferred_reasons: string[];
  explanation: string;
}

export interface PersonalisedRecommendations {
  is_personalised: boolean;
  is_cold_start: boolean;
  personalisation_consent: boolean;
  behavioural_consent: boolean;
  items: PersonalisedProduct[];
}



export interface CommerceProductRec {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  category_slug: string;
  category_name: string;
  price_paise: number;
  currency: string;
  primary_image_path?: string | null;
  reason: string;
  owned_in_wardrobe: boolean;
}

export interface CompleteLookResponse {
  anchor_product_id: string;
  anchor_product_name: string;
  items: CommerceProductRec[];
  owned_matching_count: number;
}

export interface CartInsightNotice {
  kind: "INCOMPLETE_OUTFIT" | "CONFIG_CHECK" | "FIT_GUIDANCE" | "CARE_NOTE";
  message: string;
}

export interface CartIntelligenceResponse {
  item_count: number;
  notices: CartInsightNotice[];
  complementary_items: CommerceProductRec[];
}

export interface ReplenishmentCandidate {
  product_id: string;
  slug: string;
  name: string;
  volume_ml?: number | null;
  shelf_life_months?: number | null;
  usage_ritual: string;
  note: string;
}

export interface PostPurchaseInsightsResponse {
  purchased_count: number;
  replenishment_candidates: ReplenishmentCandidate[];
  complementary_items: CommerceProductRec[];
  styling_note: string;
}



export interface WardrobeCompleteness {
  total_items: number;
  confirmed_items: number;
  section_counts: Record<string, number>;
  missing_core_sections: string[];
}

export interface WardrobeListResponse {
  items: WardrobeItem[];
  completeness: WardrobeCompleteness;
  wardrobe_storage_consent: boolean;
}

export interface WardrobeOutfit {
  id: string;
  customer_id: string;
  name: string;
  occasion: string;
  notes: string;
  cover_image_id?: string | null;
  items: WardrobeItem[];
  created_at: string;
  updated_at: string;
}





export interface PersonalisationProfile {
  customer_id: string;
  personalisation_consent: boolean;
  behavioural_consent: boolean;
  preferred_categories: string[];
  preferred_colors: string[];
  preferred_styles: string[];
  preferred_fits: string[];
  preferred_occasions: string[];
  excluded_categories: string[];
  excluded_product_ids: string[];
  budget_min_paise?: number | null;
  budget_max_paise?: number | null;
  has_fit_profile: boolean;
  excluded_colors?: string[];
  preferred_materials?: string[];
  appearance_preferences?: Record<string, string>;
  preferred_units?: "cm" | "in";
  preferred_sizes?: Record<string, string>;
  attribute_provenance?: Record<string, AttributeProvenance>;
  completeness_percent?: number;
  confirmed_count?: number;
  inferred_count?: number;
  updated_at?: string | null;
}

export interface PersonalisedProduct {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  category_slug: string;
  category_name: string;
  price_paise: number;
  currency: string;
  primary_image_path?: string | null;
  score: number;
  explicit_reasons: string[];
  inferred_reasons: string[];
  explanation: string;
}

export interface PersonalisedRecommendations {
  is_personalised: boolean;
  is_cold_start: boolean;
  personalisation_consent: boolean;
  behavioural_consent: boolean;
  items: PersonalisedProduct[];
}



export interface CommerceProductRec {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  category_slug: string;
  category_name: string;
  price_paise: number;
  currency: string;
  primary_image_path?: string | null;
  reason: string;
  owned_in_wardrobe: boolean;
}

export interface CompleteLookResponse {
  anchor_product_id: string;
  anchor_product_name: string;
  items: CommerceProductRec[];
  owned_matching_count: number;
}

export interface CartInsightNotice {
  kind: "INCOMPLETE_OUTFIT" | "CONFIG_CHECK" | "FIT_GUIDANCE" | "CARE_NOTE";
  message: string;
}

export interface CartIntelligenceResponse {
  item_count: number;
  notices: CartInsightNotice[];
  complementary_items: CommerceProductRec[];
}

export interface ReplenishmentCandidate {
  product_id: string;
  slug: string;
  name: string;
  volume_ml?: number | null;
  shelf_life_months?: number | null;
  usage_ritual: string;
  note: string;
}

export interface PostPurchaseInsightsResponse {
  purchased_count: number;
  replenishment_candidates: ReplenishmentCandidate[];
  complementary_items: CommerceProductRec[];
  styling_note: string;
}



export interface StylistSlotItem {
  slot: string;
  status: "OWNED" | "GAP";
  wardrobe_item_id?: string | null;
  name: string;
  category: string;
  colors: string[];
  image_url?: string | null;
  attribute_confirmed: boolean;
}

export interface StylistProductRec {
  product_id: string;
  slug: string;
  name: string;
  category_name: string;
  price_paise: number;
  currency: string;
  is_purchasable: boolean;
  primary_image_path?: string | null;
  available_colors: string[];
  complement_reason: string;
}

export interface StylistOutfit {
  outfit_id: string;
  name: string;
  occasion_suitability: string;
  formality_level: string;
  top: StylistSlotItem;
  bottom: StylistSlotItem;
  footwear: StylistSlotItem;
  outerwear?: StylistSlotItem | null;
  accessories: StylistSlotItem[];
  colour_coordination: string;
  styling_explanation: string;
  suitability_score: number;
  score_basis: string;
  missing_pieces: string[];
  recommended_products: StylistProductRec[];
  saved_wardrobe_outfit_id?: string | null;
}

export interface StylistRecommendResponse {
  recommendation_id: string;
  trace_id: string;
  occasion: string;
  formality_level: string;
  clarification_note?: string | null;
  assumptions: string[];
  wardrobe_items_considered: number;
  outfits: StylistOutfit[];
  created_at: string;
}

export interface StylistSaveOutfitResponse {
  stylist_outfit_id: string;
  wardrobe_outfit_id: string;
  name: string;
  item_count: number;
}

export interface VisualizerResolvedItem {
  source: "CATALOGUE" | "WARDROBE";
  item_id: string;
  slug?: string | null;
  name: string;
  category: string;
  colors: string[];
  image_url?: string | null;
  is_purchasable?: boolean | null;
}

export interface VisualizerComposeResponse {
  title: string;
  scene: string;
  visual_style: string;
  resolved_items: VisualizerResolvedItem[];
  prompt_text: string;
  disclosure: string;
}

export interface VisualizerOut {
  id: string;
  customer_id: string;
  trace_id?: string | null;
  stylist_outfit_id?: string | null;
  title: string;
  scene: string;
  visual_style: string;
  resolved_items: VisualizerResolvedItem[];
  prompt_text: string;
  provider_name: string;
  model_name: string;
  generation_status: "GENERATED" | "FALLBACK_COMPOSITION" | "FAILED";
  is_ai_generated: boolean;
  generated_image_url?: string | null;
  disclosure: string;
  is_saved: boolean;
  error_message?: string | null;
  created_at: string;
  updated_at: string;
}





export interface PersonalisationProfile {
  customer_id: string;
  personalisation_consent: boolean;
  behavioural_consent: boolean;
  preferred_categories: string[];
  preferred_colors: string[];
  preferred_styles: string[];
  preferred_fits: string[];
  preferred_occasions: string[];
  excluded_categories: string[];
  excluded_product_ids: string[];
  budget_min_paise?: number | null;
  budget_max_paise?: number | null;
  has_fit_profile: boolean;
  excluded_colors?: string[];
  preferred_materials?: string[];
  appearance_preferences?: Record<string, string>;
  preferred_units?: "cm" | "in";
  preferred_sizes?: Record<string, string>;
  attribute_provenance?: Record<string, AttributeProvenance>;
  completeness_percent?: number;
  confirmed_count?: number;
  inferred_count?: number;
  updated_at?: string | null;
}

export interface PersonalisedProduct {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  category_slug: string;
  category_name: string;
  price_paise: number;
  currency: string;
  primary_image_path?: string | null;
  score: number;
  explicit_reasons: string[];
  inferred_reasons: string[];
  explanation: string;
}

export interface PersonalisedRecommendations {
  is_personalised: boolean;
  is_cold_start: boolean;
  personalisation_consent: boolean;
  behavioural_consent: boolean;
  items: PersonalisedProduct[];
}



export interface CommerceProductRec {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  category_slug: string;
  category_name: string;
  price_paise: number;
  currency: string;
  primary_image_path?: string | null;
  reason: string;
  owned_in_wardrobe: boolean;
}

export interface CompleteLookResponse {
  anchor_product_id: string;
  anchor_product_name: string;
  items: CommerceProductRec[];
  owned_matching_count: number;
}

export interface CartInsightNotice {
  kind: "INCOMPLETE_OUTFIT" | "CONFIG_CHECK" | "FIT_GUIDANCE" | "CARE_NOTE";
  message: string;
}

export interface CartIntelligenceResponse {
  item_count: number;
  notices: CartInsightNotice[];
  complementary_items: CommerceProductRec[];
}

export interface ReplenishmentCandidate {
  product_id: string;
  slug: string;
  name: string;
  volume_ml?: number | null;
  shelf_life_months?: number | null;
  usage_ritual: string;
  note: string;
}

export interface PostPurchaseInsightsResponse {
  purchased_count: number;
  replenishment_candidates: ReplenishmentCandidate[];
  complementary_items: CommerceProductRec[];
  styling_note: string;
}



export interface MeasurementInstruction {
  field: string;
  label: string;
  how_to_measure: string;
}

export interface ReviewFitConsensus {
  sample_size: number;
  runs_small: number;
  true_to_size: number;
  runs_large: number;
  note: string;
}

export interface ProductFitGuide {
  product_id: string;
  product_slug: string;
  product_name: string;
  department_slug: string;
  category_slug: string;
  is_coming_soon: boolean;
  fit_classification: 'SLIM' | 'REGULAR' | 'RELAXED' | 'OVERSIZED';
  sizing_system: string;
  available_sizes: string[];
  in_stock_sizes: string[];
  has_verified_garment_chart: boolean;
  body_chart: SizeChartRow[];
  garment_chart: SizeChartRow[];
  measurement_instructions: MeasurementInstruction[];
  cut_and_fit_notes: string;
  required_measurements: string[];
  review_fit_consensus: ReviewFitConsensus;
}

export interface FitRecommendationResult {
  product_slug: string;
  recommended_size: string | null;
  alternative_size: string | null;
  confidence: 'HIGH' | 'MEDIUM' | 'INSUFFICIENT_DATA';
  explanation: string;
  used_saved_profile: boolean;
  missing_measurements: string[];
  unavailable_ideal_size: string | null;
}

export interface WishlistProduct {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  price_paise: number;
  currency: string;
  category_slug: string;
  category_name: string;
  department_slug?: string | null;
  is_new_arrival: boolean;
  is_coming_soon: boolean;
  in_stock: boolean;
  primary_image_path?: string | null;
  primary_image_alt?: string | null;
  added_at: string;
}

export interface SavedCollection {
  id: string;
  name: string;
  is_default: boolean;
  item_count: number;
  created_at: string;
  updated_at: string;
  items: WishlistProduct[];
}

export interface WishlistState {
  is_authenticated: boolean;
  default_count: number;
  distinct_product_count: number;
  collection_count: number;
  saved_product_ids: string[];
  collections: SavedCollection[];
}

export interface WishlistCount {
  default_count: number;
  distinct_product_count: number;
  collection_count: number;
}

export interface WishlistMergeResult {
  merged_items: number;
  merged_collections: number;
  state: WishlistState;
}

export interface DiscoveryProduct {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  price_paise: number;
  currency: string;
  category_slug: string;
  category_name: string;
  department_slug: string;
  is_new_arrival: boolean;
  is_coming_soon: boolean;
  in_stock: boolean;
  primary_image_path?: string | null;
  primary_image_alt?: string | null;
  viewed_at?: string | null;
}

export interface RecentlyViewedState {
  is_authenticated: boolean;
  count: number;
  items: DiscoveryProduct[];
}

export interface ComparisonAttributeRow {
  key: string;
  label: string;
  values: Record<string, string>;
  has_differences: boolean;
}

export interface ComparisonProduct extends DiscoveryProduct {
  available_sizes: string[];
  available_colors: string[];
  availability_label: string;
}

export interface ComparisonState {
  is_authenticated: boolean;
  count: number;
  max_items: number;
  department_mode: string;
  items: ComparisonProduct[];
  rows: ComparisonAttributeRow[];
}

export interface ConciergeProductCard {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  department_slug: string;
  category_name: string;
  price_paise: number;
  currency: string;
  is_coming_soon: boolean;
  in_stock: boolean;
  available_sizes: string[];
  available_colors: string[];
  primary_image_path?: string | null;
  primary_image_alt?: string | null;
}

export interface ConciergeEvidence {
  chunk_id: string;
  product_slug: string;
  doc_type: string;
  title: string;
  snippet: string;
  score: number;
  source_table: string;
  source_id: string;
}

export interface SessionMemory {
  preferred_department?: string | null;
  requested_occasion?: string | null;
  preferred_style?: string | null;
  color_preferences: string[];
  budget_max_paise?: number | null;
  recommended_slugs: string[];
  comparison_slugs: string[];
}

export interface PendingConciergeAction {
  action_type: "ADD_TO_WISHLIST";
  product_id: string;
  product_slug: string;
  product_name: string;
  confirmation_prompt: string;
}

export interface ConciergeChatResponse {
  session_id: string;
  answer: string;
  products: ConciergeProductCard[];
  evidence: ConciergeEvidence[];
  tools_used: string[];
  comparison?: ComparisonState | null;
  session_memory?: SessionMemory;
  pending_action?: PendingConciergeAction | null;
  grounded: boolean;
  refused: boolean;
  latency_ms: number;
  token_usage: Record<string, number>;
}

export interface ConciergePreferences {
  consent_granted: boolean;
  preferred_department?: string | null;
  preferred_style?: string | null;
  preferred_occasion?: string | null;
  color_preferences: string[];
  budget_max_paise?: number | null;
  updated_at?: string | null;
}

export interface FitProfileStatus {
  has_active_profile: boolean;
  profile_count: number;
  measurement_storage_consent: boolean;
  status: "ACTIVE_CONSENTED" | "NO_PROFILE" | "CONSENT_REQUIRED";
  last_updated_at?: string | null;
}

export interface FitIntelligenceRecommendResult {
  product_id: string;
  product_slug: string;
  product_name: string;
  category_name: string;
  recommended_size?: string | null;
  variant_available: boolean;
  fit_preference: string;
  fit_confidence: "HIGH" | "MEDIUM" | "INSUFFICIENT_DATA";
  explanation: string;
  alternative_size?: string | null;
  fit_warnings: string[];
  custom_fit_eligible: boolean;
  measurement_profile_status:
    | "ACTIVE_CONSENTED"
    | "NO_PROFILE"
    | "CONSENT_REQUIRED";
  used_saved_profile: boolean;
  trace_id?: string | null;
}

export interface CustomFitEligibility {
  product_id: string;
  product_slug: string;
  product_name: string;
  custom_fit_eligible: boolean;
  fulfillment_mode: string;
  reason: string;
  form_options?: Record<string, unknown> | null;
}

export interface SavedCustomConfig {
  id: string;
  product_id: string;
  product_slug: string;
  product_name: string;
  status: string;
  computed_unit_price_paise: number;
  currency: string;
  selected_options: Record<string, unknown>;
  price_breakdown: Record<string, unknown>;
  created_at: string;
}

export interface CareOrderItem {
  order_item_id: string;
  order_id: string;
  order_number: string;
  order_status: string;
  ordered_at: string;
  product_id?: string | null;
  product_slug?: string | null;
  product_name: string;
  variant_label: string;
  sku: string;
  quantity: number;
  primary_image_path?: string | null;
}

export interface CareOrderSummary {
  order_id: string;
  order_number: string;
  status: string;
  created_at: string;
  items: CareOrderItem[];
}

export interface ProductCareDetails {
  product_id: string;
  product_slug: string;
  product_name: string;
  variant_label?: string | null;
  fabric_composition?: string | null;
  washing_method?: string | null;
  max_washing_temp?: string | null;
  bleaching_restrictions?: string | null;
  drying_method?: string | null;
  ironing_temperature?: string | null;
  dry_cleaning_instructions?: string | null;
  storage_recommendations?: string | null;
  special_care_warnings: string[];
  stain_treatment_guidance?: string | null;
  raw_fabric_and_care: string;
  source_reference: string;
  verification_status:
    | "MANUFACTURER_VERIFIED"
    | "BRAND_VERIFIED"
    | "CUSTOMER_SUPPLIED"
    | "UNVERIFIED";
  has_verified_care: boolean;
  fallback_guidance: string;
}

export interface CareAskResult {
  answer: string;
  product_id: string;
  product_slug: string;
  product_name: string;
  verification_status: string;
  source_reference: string;
  has_verified_care: boolean;
  care_details: ProductCareDetails;
  trace_id: string;
}

export interface CareHistoryItem {
  id: string;
  order_id?: string | null;
  order_item_id?: string | null;
  product_id?: string | null;
  product_slug: string;
  product_name: string;
  interaction_type: string;
  question?: string | null;
  answer_summary?: string | null;
  verification_status: string;
  source_reference: string;
  trace_id?: string | null;
  created_at: string;
}

export interface CareReminder {
  id: string;
  order_id?: string | null;
  order_item_id?: string | null;
  product_id?: string | null;
  product_slug: string;
  product_name: string;
  title: string;
  note?: string | null;
  scheduled_at_utc: string;
  timezone: string;
  is_enabled: boolean;
  delivery_status: string;
  delivery_error?: string | null;
  created_at: string;
  updated_at: string;
}








export interface PersonalisationProfile {
  customer_id: string;
  personalisation_consent: boolean;
  behavioural_consent: boolean;
  preferred_categories: string[];
  preferred_colors: string[];
  preferred_styles: string[];
  preferred_fits: string[];
  preferred_occasions: string[];
  excluded_categories: string[];
  excluded_product_ids: string[];
  budget_min_paise?: number | null;
  budget_max_paise?: number | null;
  has_fit_profile: boolean;
  excluded_colors?: string[];
  preferred_materials?: string[];
  appearance_preferences?: Record<string, string>;
  preferred_units?: "cm" | "in";
  preferred_sizes?: Record<string, string>;
  attribute_provenance?: Record<string, AttributeProvenance>;
  completeness_percent?: number;
  confirmed_count?: number;
  inferred_count?: number;
  updated_at?: string | null;
}

export interface PersonalisedProduct {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  category_slug: string;
  category_name: string;
  price_paise: number;
  currency: string;
  primary_image_path?: string | null;
  score: number;
  explicit_reasons: string[];
  inferred_reasons: string[];
  explanation: string;
}

export interface PersonalisedRecommendations {
  is_personalised: boolean;
  is_cold_start: boolean;
  personalisation_consent: boolean;
  behavioural_consent: boolean;
  items: PersonalisedProduct[];
}



export interface CommerceProductRec {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  category_slug: string;
  category_name: string;
  price_paise: number;
  currency: string;
  primary_image_path?: string | null;
  reason: string;
  owned_in_wardrobe: boolean;
}

export interface CompleteLookResponse {
  anchor_product_id: string;
  anchor_product_name: string;
  items: CommerceProductRec[];
  owned_matching_count: number;
}

export interface CartInsightNotice {
  kind: "INCOMPLETE_OUTFIT" | "CONFIG_CHECK" | "FIT_GUIDANCE" | "CARE_NOTE";
  message: string;
}

export interface CartIntelligenceResponse {
  item_count: number;
  notices: CartInsightNotice[];
  complementary_items: CommerceProductRec[];
}

export interface ReplenishmentCandidate {
  product_id: string;
  slug: string;
  name: string;
  volume_ml?: number | null;
  shelf_life_months?: number | null;
  usage_ritual: string;
  note: string;
}

export interface PostPurchaseInsightsResponse {
  purchased_count: number;
  replenishment_candidates: ReplenishmentCandidate[];
  complementary_items: CommerceProductRec[];
  styling_note: string;
}



export interface PersonalisationProfile {
  customer_id: string;
  personalisation_consent: boolean;
  behavioural_consent: boolean;
  preferred_categories: string[];
  preferred_colors: string[];
  preferred_styles: string[];
  preferred_fits: string[];
  preferred_occasions: string[];
  excluded_categories: string[];
  excluded_product_ids: string[];
  budget_min_paise?: number | null;
  budget_max_paise?: number | null;
  has_fit_profile: boolean;
  excluded_colors?: string[];
  preferred_materials?: string[];
  appearance_preferences?: Record<string, string>;
  preferred_units?: "cm" | "in";
  preferred_sizes?: Record<string, string>;
  attribute_provenance?: Record<string, AttributeProvenance>;
  completeness_percent?: number;
  confirmed_count?: number;
  inferred_count?: number;
  updated_at?: string | null;
}

export interface PersonalisedProduct {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  category_slug: string;
  category_name: string;
  price_paise: number;
  currency: string;
  primary_image_path?: string | null;
  score: number;
  explicit_reasons: string[];
  inferred_reasons: string[];
  explanation: string;
}

export interface PersonalisedRecommendations {
  is_personalised: boolean;
  is_cold_start: boolean;
  personalisation_consent: boolean;
  behavioural_consent: boolean;
  items: PersonalisedProduct[];
}



export interface CommerceProductRec {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  category_slug: string;
  category_name: string;
  price_paise: number;
  currency: string;
  primary_image_path?: string | null;
  reason: string;
  owned_in_wardrobe: boolean;
}

export interface CompleteLookResponse {
  anchor_product_id: string;
  anchor_product_name: string;
  items: CommerceProductRec[];
  owned_matching_count: number;
}

export interface CartInsightNotice {
  kind: "INCOMPLETE_OUTFIT" | "CONFIG_CHECK" | "FIT_GUIDANCE" | "CARE_NOTE";
  message: string;
}

export interface CartIntelligenceResponse {
  item_count: number;
  notices: CartInsightNotice[];
  complementary_items: CommerceProductRec[];
}

export interface ReplenishmentCandidate {
  product_id: string;
  slug: string;
  name: string;
  volume_ml?: number | null;
  shelf_life_months?: number | null;
  usage_ritual: string;
  note: string;
}

export interface PostPurchaseInsightsResponse {
  purchased_count: number;
  replenishment_candidates: ReplenishmentCandidate[];
  complementary_items: CommerceProductRec[];
  styling_note: string;
}



export type AssistantPageContext =
  | "shop"
  | "pdp"
  | "wishlist"
  | "wardrobe"
  | "visualizer"
  | "cart"
  | "orders"
  | "account";

export interface AssistantProductCard {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  category_name: string;
  price_paise: number;
  currency: string;
  primary_image_path?: string | null;
  recommended_size?: string | null;
}

export interface AssistantPendingAction {
  proposal_id: string;
  payload_hash: string;
  action_type: "SAVE_OUTFIT" | "CREATE_CARE_REMINDER";
  summary: string;
  details: Record<string, unknown>;
}

export interface AssistantChatResponse {
  session_id: string;
  answer: string;
  specialists_used: string[];
  products: AssistantProductCard[];
  visualization_image_url?: string | null;
  pending_action?: AssistantPendingAction | null;
  warnings: string[];
  refused: boolean;
  workflow?: CommerceWorkflow | null;
  trace_id: string;
}

export interface AssistantConfirmResponse {
  proposal_id: string;
  status: string;
  message: string;
}

export interface PersonalisationProfile {
  customer_id: string;
  personalisation_consent: boolean;
  behavioural_consent: boolean;
  preferred_categories: string[];
  preferred_colors: string[];
  preferred_styles: string[];
  preferred_fits: string[];
  preferred_occasions: string[];
  excluded_categories: string[];
  excluded_product_ids: string[];
  budget_min_paise?: number | null;
  budget_max_paise?: number | null;
  has_fit_profile: boolean;
  excluded_colors?: string[];
  preferred_materials?: string[];
  appearance_preferences?: Record<string, string>;
  preferred_units?: "cm" | "in";
  preferred_sizes?: Record<string, string>;
  attribute_provenance?: Record<string, AttributeProvenance>;
  completeness_percent?: number;
  confirmed_count?: number;
  inferred_count?: number;
  updated_at?: string | null;
}

export interface PersonalisedProduct {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  category_slug: string;
  category_name: string;
  price_paise: number;
  currency: string;
  primary_image_path?: string | null;
  score: number;
  explicit_reasons: string[];
  inferred_reasons: string[];
  explanation: string;
}

export interface PersonalisedRecommendations {
  is_personalised: boolean;
  is_cold_start: boolean;
  personalisation_consent: boolean;
  behavioural_consent: boolean;
  items: PersonalisedProduct[];
}

export interface CommerceProductRec {
  product_id: string;
  slug: string;
  name: string;
  subtitle: string;
  category_slug: string;
  category_name: string;
  price_paise: number;
  currency: string;
  primary_image_path?: string | null;
  reason: string;
  owned_in_wardrobe: boolean;
}

export interface CompleteLookResponse {
  anchor_product_id: string;
  anchor_product_name: string;
  items: CommerceProductRec[];
  owned_matching_count: number;
}

export interface CartInsightNotice {
  kind: "INCOMPLETE_OUTFIT" | "CONFIG_CHECK" | "FIT_GUIDANCE" | "CARE_NOTE";
  message: string;
}

export interface CartIntelligenceResponse {
  item_count: number;
  notices: CartInsightNotice[];
  complementary_items: CommerceProductRec[];
}

export interface ReplenishmentCandidate {
  product_id: string;
  slug: string;
  name: string;
  volume_ml?: number | null;
  shelf_life_months?: number | null;
  usage_ritual: string;
  note: string;
}

export interface PostPurchaseInsightsResponse {
  purchased_count: number;
  replenishment_candidates: ReplenishmentCandidate[];
  complementary_items: CommerceProductRec[];
  styling_note: string;
}

export type WorkflowType =
  | "SHOPPING_LIST"
  | "OUTFIT_PLANNING"
  | "CARE_REMINDER_PLAN"
  | "PERSONAL_SHOPPING";

export interface WorkflowStep {
  id: string;
  step_index: number;
  step_key: string;
  title: string;
  requires_approval: boolean;
  status: string;
  attempts: number;
  result?: Record<string, unknown> | null;
  error_message?: string | null;
}

export interface CommerceWorkflow {
  id: string;
  workflow_type: WorkflowType;
  status: string;
  goal_prompt: string;
  plan_summary: string;
  plan_payload: Record<string, unknown>;
  payload_hash: string;
  proposal_id?: string | null;
  expires_at: string;
  error_message?: string | null;
  steps: WorkflowStep[];
  created_at: string;
  updated_at: string;
}

export type BodyProportionField =
  | "height_cm"
  | "shoulder_cm"
  | "chest_cm"
  | "waist_cm"
  | "hip_cm"
  | "inseam_cm"
  | "arm_length_cm";

export type GarmentArchetype =
  | "TOPS_SHIRT"
  | "TOPS_TEE"
  | "TOPS_KNITWEAR"
  | "OUTERWEAR"
  | "TROUSERS"
  | "DENIM"
  | "FOOTWEAR_LOW"
  | "FOOTWEAR_BOOT"
  | "UNDERWEAR_TOP"
  | "UNDERWEAR_BOTTOM"
  | "ACCESSORIES_BELT"
  | "UNSUPPORTED_3D";

export interface BodyMeasurementProvenance {
  profile_id?: string | null;
  source?: "CUSTOMER_CONFIRMED" | "CAMERA_ESTIMATED" | "MANUAL_DRAFT" | null;
  is_validated: boolean;
  confidence?: number | null;
  units: "cm" | "in";
  validated_at?: string | null;
  updated_at?: string | null;
}

export interface BodyProportions {
  height_cm?: number | null;
  shoulder_cm?: number | null;
  chest_cm?: number | null;
  waist_cm?: number | null;
  hip_cm?: number | null;
  inseam_cm?: number | null;
  arm_length_cm?: number | null;
}

export interface MeasurementConfidenceDetail {
  field: BodyProportionField;
  value?: number | null;
  unit: "cm" | "in";
  confidence: number;
  source?: "CUSTOMER_CONFIRMED" | "CAMERA_ESTIMATED" | "MANUAL_DRAFT" | null;
  is_validated: boolean;
  updated_at?: string | null;
  eligible_for_auto_sizing: boolean;
  exclusion_reason?: string | null;
}

export interface BodyModelResponse {
  measurement_storage_consent: boolean;
  camera_proportion_consent: boolean;
  has_profile: boolean;
  has_confirmed_measurements: boolean;
  completeness_pct: number;
  available_fields: BodyProportionField[];
  missing_fields: BodyProportionField[];
  proportions: BodyProportions;
  measurement_details?: MeasurementConfidenceDetail[];
  reconstructed_glb_url?: string | null;
  reconstruction_quality?: {
    fit_time_s?: number;
    views_submitted?: number;
    valid_views?: string[];
    mean_visibility?: number;
    mean_lighting?: number;
    vertices?: number;
    faces?: number;
  } | null;
  provenance: BodyMeasurementProvenance;
  privacy_notice: string;
}

export interface TryOnColorway {
  name: string;
  hex?: string | null;
  image_url?: string | null;
  in_stock: boolean;
}

export interface TryOnSizeOption {
  size: string;
  in_stock: boolean;
  stock_quantity: number;
  is_purchasable: boolean;
}

export interface TryOnFitZone {
  zone: "chest" | "shoulders" | "waist" | "hips" | "length" | "footwear";
  label: string;
  status: "OPTIMAL" | "SNUG" | "RELAXED" | "TIGHT" | "LOOSE" | "UNVERIFIED";
  delta_cm?: number | null;
  note: string;
}

export interface AppearanceProfile {
  complexion_hex: string;
  complexion_label: string;
  hair_style: "SHORT_TAPER" | "TEXTURED_CROP" | "SIDE_PART" | "BUZZ" | "LONG_SWEPT";
  hair_hex: string;
  source: "CUSTOMER_CONFIRMED" | "CAMERA_ESTIMATED" | "DEFAULT";
  is_confirmed: boolean;
}

export interface TryOnSession {
  product_id: string;
  product_slug: string;
  product_name: string;
  department: string;
  category: string;
  price_paise: number;
  is_enquiry_only: boolean;
  is_purchasable: boolean;
  supports_3d: boolean;
  archetype: GarmentArchetype;
  fit_classification: string;
  geometry_fidelity: "PROPORTIONAL_SHELL" | "UNSUPPORTED_2D_ONLY";
  limitation_note: string;
  selected_color?: string | null;
  selected_color_hex?: string | null;
  selected_size?: string | null;
  selected_variant_id?: string | null;
  garment_texture_url?: string | null;
  garment_glb_url?: string | null;
  appearance: AppearanceProfile;
  available_colors: TryOnColorway[];
  size_options: TryOnSizeOption[];
  suggested_size?: string | null;
  alternative_sizes: string[];
  recommendation_confidence?: "HIGH" | "MEDIUM" | "LOW" | null;
  recommendation_explanation: string;
  deterministic_vs_visual_note: string;
  tight_areas: string[];
  loose_areas: string[];
  fit_zones: TryOnFitZone[];
  body_model: BodyModelResponse;
}

export interface TryOnSavedItem {
  id: string;
  customer_id: string;
  title: string;
  product_id?: string | null;
  product_slug?: string | null;
  product_name: string;
  color_name?: string | null;
  size?: string | null;
  archetype?: string | null;
  suggested_size?: string | null;
  provenance_source?: string | null;
  image_url?: string | null;
  is_purchasable?: boolean | null;
  disclosure: string;
  created_at: string;
}

export interface UnifiedCustomerContext {
  customer_id: string;
  assembled_at: string;
  cache_hit: boolean;
  consents: {
    personalisation: boolean;
    measurement_storage: boolean;
    camera_proportion_capture: boolean;
    care_reminders: boolean;
  };
  confirmed_profile: {
    preferred_categories: string[];
    preferred_colors: string[];
    excluded_colors: string[];
    preferred_styles: string[];
    preferred_materials: string[];
    preferred_fits: string[];
    preferred_occasions: string[];
    excluded_product_ids: string[];
    budget_min_paise?: number | null;
    budget_max_paise?: number | null;
    preferred_units: "cm" | "in";
    preferred_sizes: Record<string, string>;
  };
  derived_signals: Array<{
    key: string;
    value: string;
    source: string;
    confidence: number;
    updated_at: string;
    explanation: string;
    confirmed: boolean;
  }>;
  measurement_status: {
    has_profile: boolean;
    has_confirmed_measurements: boolean;
    provenance_source?: string | null;
    completeness_pct: number;
  };
  wardrobe: {
    total_items: number;
    categories_owned: Record<string, number>;
    owned_product_ids: string[];
    wardrobe_gaps: string[];
  };
  purchases: {
    total_orders: number;
    purchased_product_ids: string[];
    recent_purchased_items: string[];
  };
  wishlist_product_ids: string[];
  comparison_product_ids: string[];
  recently_viewed_product_ids: string[];
  feedback: {
    total_events: number;
    useful_count: number;
    not_useful_count: number;
    fit_correct_count: number;
    fit_incorrect_count: number;
    rejected_product_ids: string[];
  };
}

export interface OccasionOutfitResponse {
  trace_id: string;
  occasion: string;
  formality: string;
  execution_mode: "ADK_ENHANCED" | "DETERMINISTIC_FALLBACK";
  total_catalogue_cost_paise: number;
  within_budget: boolean;
  budget_limit_paise?: number | null;
  slots: Array<{
    slot: string;
    source: "WARDROBE" | "CATALOGUE";
    item_id: string;
    slug?: string | null;
    name: string;
    category: string;
    color?: string | null;
    price_paise?: number | null;
    is_purchasable?: boolean | null;
    already_owned: boolean;
    rationale: string;
  }>;
  wardrobe_items_used: number;
  catalogue_items_recommended: number;
  excluded_reasons: string[];
  explanation: string;
  latency_ms: number;
}

export interface IntelligenceFeedbackResponse {
  recorded: boolean;
  feedback_type: string;
  consent_applied: boolean;
  cache_invalidated: boolean;
  message: string;
  context: UnifiedCustomerContext;
}

export type ProductAttributeProvenance =
  | "VERIFIED_PRODUCT_DATA"
  | "BRAND_EDITORIAL"
  | "ESTIMATED_PROPOSED"
  | "MISSING_UNCONFIRMED";

export interface ProductIntelligenceAttribute {
  key: string;
  label: string;
  value?: string | null;
  provenance: ProductAttributeProvenance;
  note?: string | null;
}

export interface ProductIntelligenceResponse {
  product_id: string;
  product_slug: string;
  product_name: string;
  department_slug: string;
  department_name: string;
  category_slug: string;
  category_name: string;
  price_paise: number;
  is_purchasable: boolean;
  is_enquiry_only: boolean;
  availability_label: string;
  product_story: ProductIntelligenceAttribute;
  design_and_construction: ProductIntelligenceAttribute;
  materials_and_composition: ProductIntelligenceAttribute;
  fit_and_sizing_guidance: ProductIntelligenceAttribute;
  care_guidance: ProductIntelligenceAttribute;
  occasions_and_seasons: string[];
  styling_notes: string;
  warnings_and_storage?: ProductIntelligenceAttribute | null;
  customisation_options?: ProductIntelligenceAttribute | null;
  attributes: ProductIntelligenceAttribute[];
  provenance_summary: {
    verified_product_data: number;
    brand_editorial: number;
    estimated_proposed: number;
    missing_unconfirmed: number;
  };
  related_products: Array<{
    id: string;
    slug: string;
    name: string;
    department: string;
    category: string;
    price_paise: number;
    is_purchasable: boolean;
    is_enquiry_only: boolean;
    image_url?: string | null;
    compatibility_reason: string;
  }>;
}
