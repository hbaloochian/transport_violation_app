from __future__ import annotations
from dataclasses import dataclass, field

INQUIRY_TYPES = {
    "cargo": "استعلام باری",
    "passenger": "استعلام مسافری",
    "international": "استعلام بین‌المللی",
    "permit": "استعلام پروانه تردد",
    "driver": "استعلام رانندگان",
}

VIOLATIONS = {
    "cargo": ["اضافه‌بار", "نداشتن بارنامه", "تردد غیرمجاز", "سایر"],
    "passenger": ["ظرفیت غیرمجاز", "نداشتن صورت‌وضعیت", "تردد غیرمجاز", "سایر"],
    "international": ["نداشتن مجوز بین‌المللی", "مغایرت مدارک", "سایر"],
    "permit": ["نداشتن پروانه تردد", "تردد خارج از محدوده", "اعتبار منقضی", "سایر"],
    "driver": ["نداشتن گواهینامه معتبر", "مغایرت هویتی", "سایر"],
}

@dataclass
class Settings:
    auto_inquiry: bool = False
    api_urls: dict[str, str] = field(default_factory=lambda: {
        key: "" for key in INQUIRY_TYPES
    })
    api_token: str = ""
