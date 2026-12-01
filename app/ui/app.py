from __future__ import annotations
import asyncio
from datetime import datetime, timezone
import flet as ft
from config import INQUIRY_TYPES, VIOLATIONS
from app.services.database import Database
from app.services.api_client import ApiClient, ApiError

COLORS = {"bg":"#101827", "surface":"#1B293B", "primary":"#2563EB",
          "accent":"#F5B942", "text":"#F8FAFC", "muted":"#A8B5C7"}

def main(page: ft.Page):
    page.title = "سامانه هوشمند استعلام و ثبت تخلف"
    page.rtl = True
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = COLORS["bg"]
    page.padding = 18
    page.window_min_width = 360
    page.window_min_height = 640

    db = Database()
    auto = bool(db.get_setting("auto_inquiry", False))
    api_urls = db.get_setting("api_urls", {k:"" for k in INQUIRY_TYPES})
    token = db.get_setting("api_token", "")
    state = {"type": "cargo", "plate": "", "national_id": "", "last_result": None}

    status = ft.Text("آماده به کار • حالت آفلاین در دسترس است", color=COLORS["muted"], size=12)
    content = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=14)

    def panel(title, body):
        return ft.Container(
            content=ft.Column([ft.Text(title, size=16, weight=ft.FontWeight.BOLD), body], spacing=12),
            bgcolor=COLORS["surface"], border_radius=18, padding=16,
        )

    def toast(message):
        page.snack_bar = ft.SnackBar(ft.Text(message))
        page.snack_bar.open = True
        page.update()

    def set_content(controls):
        content.controls = controls
        page.update()

    def header():
        return ft.Row([
            ft.Column([
                ft.Text("پایش هوشمند حمل‌ونقل", size=22, weight=ft.FontWeight.BOLD),
                ft.Text("استعلام • ثبت تخلف • پیگیری", size=12, color=COLORS["muted"]),
            ], expand=True),
            ft.Icon(ft.Icons.SHIELD_MOON, color=COLORS["accent"], size=30),
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)

    def home():
        pending = len(db.pending_violations())
        buttons = []
        for key, label in INQUIRY_TYPES.items():
            buttons.append(ft.Container(
                content=ft.Row([
                    ft.Icon(ft.Icons.LOCAL_SHIPPING if key == "cargo" else ft.Icons.DIRECTIONS_CAR,
                            color=COLORS["accent"]),
                    ft.Text(label, weight=ft.FontWeight.W_600, expand=True),
                    ft.Icon(ft.Icons.CHEVRON_LEFT),
                ]),
                bgcolor=COLORS["surface"], padding=16, border_radius=15,
                on_click=lambda e, k=key: inquiry(k),
            ))
        auto_switch = ft.Switch(
            label="استعلام خودکار پس از تشخیص پلاک",
            value=auto,
            on_change=lambda e: save_auto(e.control.value),
        )
        set_content([
            header(), status,
            ft.Text("خدمات استعلام", size=17, weight=ft.FontWeight.BOLD),
            *buttons,
            panel("تنظیم رفتار سامانه", auto_switch),
            panel("تخلفات ثبت‌شده", ft.Column([
                ft.Text(f"{pending} مورد در صف ارسال", color=COLORS["accent"]),
                ft.Row([
                    ft.OutlinedButton("بازبینی تخلفات", icon=ft.Icons.FACT_CHECK, on_click=lambda e: review()),
                    ft.OutlinedButton("همگام‌سازی", icon=ft.Icons.SYNC, on_click=lambda e: sync_now()),
                ], wrap=True)
            ])),
            ft.Row([ft.TextButton("تنظیمات و آدرس API", icon=ft.Icons.SETTINGS, on_click=lambda e: settings())],
                   alignment=ft.MainAxisAlignment.CENTER),
        ])

    def save_auto(value):
        nonlocal auto
        auto = value
        db.set_setting("auto_inquiry", value)
        toast("تنظیم استعلام خودکار ذخیره شد.")

    def inquiry(kind):
        state["type"] = kind
        plate = ft.TextField(label="شماره پلاک (قابل ویرایش)", text_direction=ft.TextDirection.RTL,
                             value=state["plate"], border_radius=12)
        national = ft.TextField(label="کد ملی راننده", max_length=10, keyboard_type=ft.KeyboardType.NUMBER,
                                visible=(kind == "driver"))
        result = ft.Container(visible=False)
        camera_note = ft.Container(
            content=ft.Column([
                ft.Icon(ft.Icons.CAMERA_ALT, size=38, color=COLORS["accent"]),
                ft.Text("نمای زنده دوربین و کادر تشخیص پلاک در این نسخه به آداپتر دوربین اندروید متصل نشده است.",
                        text_align=ft.TextAlign.CENTER, size=12),
                ft.Text("وضعیت کادر: آبی = آماده • سبز = پاسخ مجاز • قرمز = پاسخ غیرمجاز",
                        text_align=ft.TextAlign.CENTER, color=COLORS["muted"], size=11),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            bgcolor="#24364D", padding=20, border_radius=16,
        )

        async def do_inquiry(e=None):
            p = plate.value.strip()
            n = national.value.strip()
            if kind == "driver":
                if len(n) != 10 or not n.isdigit():
                    toast("کد ملی باید ۱۰ رقم باشد.")
                    return
                payload = {"inquiry_type": kind, "national_id": n}
            else:
                if not p:
                    toast("ابتدا پلاک را وارد کنید.")
                    return
                payload = {"inquiry_type": kind, "plate": p}
            url = api_urls.get(kind, "")
            try:
                response = await ApiClient(token).post_json(url, payload)
                allowed = bool(response.get("success", False))
                state["last_result"] = response
                result.bgcolor = "#14532D" if allowed else "#7F1D1D"
                result.content = ft.Column([
                    ft.Text("نتیجه استعلام", weight=ft.FontWeight.BOLD),
                    ft.Text(response.get("message", "پاسخ دریافت شد")),
                    ft.Text(str(response.get("data", {})), size=11),
                ])
                result.visible = True
                toast("استعلام انجام شد.")
            except ApiError as ex:
                toast(str(ex))
            page.update()

        actions = [ft.ElevatedButton("استعلام", icon=ft.Icons.SEARCH, on_click=do_inquiry)]
        if kind != "driver":
            actions.append(ft.OutlinedButton("ثبت تخلف", icon=ft.Icons.REPORT, on_click=lambda e: violation(kind, plate.value, "")))
        else:
            actions.append(ft.OutlinedButton("ثبت تخلف", icon=ft.Icons.REPORT,
                on_click=lambda e: violation(kind, "", national.value)))
        set_content([
            ft.Row([ft.IconButton(ft.Icons.ARROW_BACK, on_click=lambda e: home()),
                    ft.Text(INQUIRY_TYPES[kind], size=20, weight=ft.FontWeight.BOLD)]),
            camera_note, plate if kind != "driver" else ft.Container(),
            national, ft.Row(actions, wrap=True), result,
            ft.Text("برای استفاده عملیاتی، دوربین زنده و مدل ONNX باید به نسخه اندروید متصل شوند.",
                    color=COLORS["muted"], size=11),
        ])

    def violation(kind, plate_value, national_value):
        options = VIOLATIONS[kind]
        violation_type = ft.Dropdown(label="نوع تخلف", options=[ft.dropdown.Option(x) for x in options])
        report = ft.TextField(label="گزارش مأمور", multiline=True, min_lines=3, max_lines=6)
        lat = ft.TextField(label="عرض جغرافیایی (GPS)", keyboard_type=ft.KeyboardType.NUMBER)
        lon = ft.TextField(label="طول جغرافیایی (GPS)", keyboard_type=ft.KeyboardType.NUMBER)
        pfield = ft.TextField(label="پلاک", value=plate_value, visible=(kind != "driver"))
        nid = ft.TextField(label="کد ملی", value=national_value, visible=(kind == "driver"))
        media_info = ft.Text("پیوست عکس پلاک، دو تصویر و فایل صوتی: اتصال به افزونه‌های بومی در مرحله یکپارچه‌سازی",
                             size=11, color=COLORS["muted"])

        def save(e):
            if not violation_type.value:
                toast("نوع تخلف را انتخاب کنید.")
                return
            def number(v):
                try: return float(v) if v else None
                except ValueError: return None
            payload = {
                "created_at": datetime.now(timezone.utc).isoformat(),
                "inquiry_type": kind, "plate": pfield.value.strip() or None,
                "national_id": nid.value.strip() or None,
                "violation_type": violation_type.value, "latitude": number(lat.value),
                "longitude": number(lon.value), "officer_report": report.value,
                "plate_image": None, "photo1": None, "photo2": None, "audio_path": None,
            }
            db.save_violation(payload)
            toast("تخلف به‌صورت محلی ذخیره شد و در صف ارسال قرار گرفت.")
            home()

        set_content([
            ft.Row([ft.IconButton(ft.Icons.ARROW_BACK, on_click=lambda e: inquiry(kind)),
                    ft.Text("ثبت تخلف", size=20, weight=ft.FontWeight.BOLD)]),
            panel("مشخصات وسیله / راننده", ft.Column([pfield, nid])),
            panel("موقعیت مکانی", ft.Column([lat, lon,
                ft.Text("دریافت GPS به مجوز و افزونه بومی نیاز دارد.", size=11, color=COLORS["muted"])])),
            panel("جزئیات تخلف", ft.Column([violation_type, report])),
            panel("مستندات", media_info),
            ft.ElevatedButton("ذخیره آفلاین", icon=ft.Icons.SAVE, on_click=save),
        ])

    def review():
        rows = db.list_violations()
        cards = []
        for item in rows:
            cards.append(panel(
                f"#{item['id']} • {INQUIRY_TYPES.get(item['inquiry_type'], item['inquiry_type'])}",
                ft.Column([
                    ft.Text(f"پلاک/کد ملی: {item.get('plate') or item.get('national_id') or '—'}"),
                    ft.Text(f"تخلف: {item['violation_type']}"),
                    ft.Text(f"وضعیت: {'ارسال‌شده' if item['status']=='synced' else 'در انتظار ارسال'}",
                            color=COLORS["accent"]),
                    ft.Text(item["created_at"], size=10, color=COLORS["muted"]),
                ])
            ))
        set_content([
            ft.Row([ft.IconButton(ft.Icons.ARROW_BACK, on_click=lambda e: home()),
                    ft.Text("بازبینی تخلفات", size=20, weight=ft.FontWeight.BOLD)]),
            *(cards or [ft.Text("هنوز تخلفی ثبت نشده است.")]),
        ])

    def settings():
        fields = {}
        controls = []
        for key, label in INQUIRY_TYPES.items():
            field = ft.TextField(label=f"آدرس HTTPS — {label}", value=api_urls.get(key, ""),
                                 keyboard_type=ft.KeyboardType.URL)
            fields[key] = field
            controls.append(field)
        token_field = ft.TextField(label="توکن API (اختیاری)", value=token, password=True, can_reveal_password=True)
        def save(e):
            nonlocal api_urls, token
            for key, field in fields.items():
                value = field.value.strip()
                if value and not value.lower().startswith("https://"):
                    toast(f"آدرس {INQUIRY_TYPES[key]} باید HTTPS باشد.")
                    return
                api_urls[key] = value
            token = token_field.value.strip()
            db.set_setting("api_urls", api_urls)
            db.set_setting("api_token", token)
            toast("تنظیمات ذخیره شد.")
            home()
        set_content([
            ft.Row([ft.IconButton(ft.Icons.ARROW_BACK, on_click=lambda e: home()),
                    ft.Text("تنظیمات اتصال", size=20, weight=ft.FontWeight.BOLD)]),
            panel("نشانی سرویس‌ها", ft.Column(controls + [token_field])),
            ft.ElevatedButton("ذخیره تنظیمات", icon=ft.Icons.CHECK, on_click=save),
        ])

    async def sync_now():
        upload_url = api_urls.get("cargo", "")
        if not upload_url:
            toast("ابتدا آدرس API بارگذاری تخلف را در تنظیمات وارد کنید.")
            return
        from app.services.sync_service import SyncService
        sent, failed = await SyncService(db, ApiClient(token)).sync_pending(upload_url)
        toast(f"همگام‌سازی: {sent} ارسال موفق، {failed} ناموفق")
        home()

    page.add(content)
    home()
