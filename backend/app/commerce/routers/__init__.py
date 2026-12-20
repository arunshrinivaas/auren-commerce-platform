"""Aggregate /api/v1 routers for AUREN commerce."""

from fastapi import APIRouter

from app.commerce.routers import (
    account,
    care,
    cart,
    catalog,
    checkout,
    commerce_intelligence,
    concierge,
    contact,
    curation,
    customer_intelligence,
    discovery,
    fit,
    fit_intelligence,
    form,
    health,
    intelligence,
    internal_recovery,
    inventory,
    membership,
    personalisation,
    privacy,
    product_intelligence,
    reviews,
    stylist,
    tryon,
    visualizer,
    wardrobe,
    wishlist,
    workflows,
)

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(health.router)
api_v1_router.include_router(catalog.router)
api_v1_router.include_router(cart.router)
api_v1_router.include_router(account.router)
api_v1_router.include_router(checkout.router)
api_v1_router.include_router(contact.router)
api_v1_router.include_router(privacy.router)
api_v1_router.include_router(membership.router)
api_v1_router.include_router(curation.router)
api_v1_router.include_router(inventory.router)
api_v1_router.include_router(form.router)
api_v1_router.include_router(reviews.router)
api_v1_router.include_router(fit.router)
api_v1_router.include_router(wishlist.router)
api_v1_router.include_router(discovery.router)
api_v1_router.include_router(concierge.router)
api_v1_router.include_router(intelligence.router)
api_v1_router.include_router(wardrobe.router)
api_v1_router.include_router(stylist.router)
api_v1_router.include_router(visualizer.router)
api_v1_router.include_router(tryon.router)
api_v1_router.include_router(customer_intelligence.router)
api_v1_router.include_router(product_intelligence.router)
api_v1_router.include_router(fit_intelligence.router)
api_v1_router.include_router(care.router)
api_v1_router.include_router(personalisation.router)
api_v1_router.include_router(commerce_intelligence.router)
api_v1_router.include_router(workflows.router)
api_v1_router.include_router(internal_recovery.router)
