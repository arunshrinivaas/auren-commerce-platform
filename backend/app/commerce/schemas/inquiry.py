"""Pydantic v2 schemas for contact inquiry endpoints."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ContactInquiryIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=160)
    email: EmailStr
    subject: str = Field(..., min_length=1, max_length=200)
    message: str = Field(..., min_length=10, max_length=4000)


class ContactInquiryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    email: EmailStr
    subject: str
    status: str
    created_at: datetime


class ProductEnquiryIn(BaseModel):
    variant_id: str | None = None
    customer_name: str = Field(..., min_length=1, max_length=160)
    customer_email: EmailStr
    message: str = Field(default="", max_length=2000)
    consent_granted: bool = Field(...)


class ProductEnquiryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    product_id: str
    variant_id: str | None = None
    customer_name: str
    customer_email: EmailStr
    message: str
    consent_granted: bool
    status: str
    created_at: datetime
