"""Chrome Native Messaging host protocol implementation."""

from __future__ import annotations

import json
import os
import struct
import sys
from typing import Any, BinaryIO

from uuma.commerce_control import CommerceControlStore
from uuma.commerce_store import CommerceStore

PROTOCOL_VERSION = "1.0"
MAX_MESSAGE_BYTES = 1024 * 1024  # 1 MiB Chrome Native Messaging limit
DEFAULT_ALLOWED_ORIGIN = "chrome-extension://knldjmfmopnflpmmkcfjedmhhajpkgcl/"
DEFAULT_ALLOWED_ORIGINS = {
    "chrome-extension://ddgplcfilihohjdldgbcbempdfdiomlc",
    "chrome-extension://knldjmfmopnflpmmkcfjedmhhajpkgcl",
    "chrome-extension://mipahoghglfapomaagaobnfojpgacfog",
}


class NativeMessagingError(ValueError):
    pass


def read_message(stream: BinaryIO) -> dict[str, Any] | None:
    """Reads a 32-bit length-prefixed JSON message from the binary stream."""
    raw_length = stream.read(4)
    if not raw_length:
        return None
    if len(raw_length) < 4:
        raise NativeMessagingError(f"Incomplete length prefix: expected 4 bytes, got {len(raw_length)}.")

    (message_length,) = struct.unpack("<I", raw_length)
    if message_length == 0:
        return {}
    if message_length > MAX_MESSAGE_BYTES * 10:  # Allow inbound up to 10MB, outbound is capped at 1MB
        raise NativeMessagingError(f"Inbound message too large: {message_length} bytes.")

    raw_message = stream.read(message_length)
    if len(raw_message) < message_length:
        raise NativeMessagingError(
            f"Incomplete message body: expected {message_length} bytes, got {len(raw_message)}."
        )

    try:
        decoded = raw_message.decode("utf-8")
        return json.loads(decoded)
    except Exception as exc:
        raise NativeMessagingError(f"Failed to decode JSON message: {exc}") from exc


def write_message(message: dict[str, Any], stream: BinaryIO) -> None:
    """Writes a 32-bit length-prefixed JSON message to the binary stream, enforcing the 1 MiB limit."""
    serialized = json.dumps(message, ensure_ascii=False).encode("utf-8")
    if len(serialized) > MAX_MESSAGE_BYTES:
        raise NativeMessagingError(
            f"Outbound message exceeds 1 MiB limit: {len(serialized)} bytes > {MAX_MESSAGE_BYTES}."
        )

    length_prefix = struct.pack("<I", len(serialized))
    stream.write(length_prefix)
    stream.write(serialized)
    stream.flush()


class NativeHost:
    def __init__(
        self,
        in_stream: BinaryIO | None = None,
        out_stream: BinaryIO | None = None,
        allowed_origin: str | None = None,
        control_store: CommerceControlStore | None = None,
        commerce_store: CommerceStore | None = None,
    ):
        self.in_stream = in_stream or sys.stdin.buffer
        self.out_stream = out_stream or sys.stdout.buffer
        if allowed_origin is not None:
            self.allowed_origins = {allowed_origin.strip().rstrip("/")}
        elif os.environ.get("UUMA_ALLOWED_ORIGIN"):
            self.allowed_origins = {os.environ["UUMA_ALLOWED_ORIGIN"].strip().rstrip("/")}
        else:
            self.allowed_origins = set(DEFAULT_ALLOWED_ORIGINS)
        self.allowed_origin = next(iter(self.allowed_origins)) if self.allowed_origins else None
        self.control_store = control_store or CommerceControlStore()
        self.commerce_store = commerce_store or CommerceStore()
        self.worker_id = f"native_host_{os.getpid()}"

    def validate_origin(self, origin: str) -> bool:
        if not self.allowed_origins:
            return True
        return origin.strip().rstrip("/") in self.allowed_origins

    def handle_request(self, req: dict[str, Any]) -> dict[str, Any]:
        req_id = req.get("request_id", "")
        action = str(req.get("action", "")).strip().lower()
        payload = req.get("payload", {})

        # Origin validation if supplied
        origin = req.get("origin")
        if origin and not self.validate_origin(origin):
            return {
                "protocol_version": PROTOCOL_VERSION,
                "request_id": req_id,
                "success": False,
                "error": f"Unauthorized origin: '{origin}'.",
            }

        try:
            if action == "ping":
                result = {"pong": True, "worker_id": self.worker_id}
            elif action == "claim_command":
                ttl = int(payload.get("ttl_seconds", 60))
                cmd = self.control_store.claim_command(self.worker_id, ttl_seconds=ttl)
                result = {"claimed": cmd is not None, "command": cmd}
            elif action == "renew_lease":
                task_id = payload["task_id"]
                lease_token = payload["lease_token"]
                fencing_token = int(payload["fencing_token"])
                ttl = int(payload.get("ttl_seconds", 60))
                result = self.control_store.renew_lease(
                    task_id, lease_token, fencing_token, ttl_seconds=ttl
                )
            elif action in {"submit_batch", "extract_orders"}:
                result = self.commerce_store.ingest_batch(payload)
            elif action in {"get_stored_order_ids", "get_stored_orders"}:
                platform = payload.get("platform", "shopee")
                account_id = payload.get("account_id")
                result = self.commerce_store.get_stored_order_ids(platform, account_id)
            elif action == "report_checkpoint":
                task_id = payload["task_id"]
                lease_token = payload["lease_token"]
                fencing_token = int(payload["fencing_token"])
                checkpoint = payload.get("checkpoint", {})
                status = payload.get("status")
                result = self.control_store.report_checkpoint(
                    task_id, lease_token, fencing_token, checkpoint, status=status
                )
            elif action == "get_task_status":
                task_id = payload["task_id"]
                result = self.control_store.get_task_status(task_id)
            elif action in {"create_task", "start_task"}:
                platform = payload.get("platform", "shopee")
                account_id = payload.get("account_id", "default_user")
                max_orders = int(payload.get("max_orders", 100)) if payload.get("max_orders") else None
                task_id = payload.get("task_id")
                result = self.control_store.create_task(
                    platform=platform,
                    account_id=account_id,
                    max_orders=max_orders,
                    task_id=task_id,
                )
            elif action == "get_enrichment_candidates":
                import sys
                import sqlite3
                from pathlib import Path
                labbot_dir = Path(r"C:\Users\Alandelone\CodeSpace_Local\labbot-commerce")
                bridge_dir = str(labbot_dir / "bridge")
                if bridge_dir not in sys.path:
                    sys.path.insert(0, bridge_dir)
                import inventory_persistence as inv

                inv_file = labbot_dir / "lab_inventory_components.json"
                existing_inv = inv.load_inventory(inv_file)
                enriched_keys = set()
                for e in existing_inv:
                    proc = e.get("procurement", {})
                    k = inv.build_procurement_key(
                        proc.get("platform", ""),
                        proc.get("order_id", ""),
                        proc.get("platform_order_line_id"),
                        e.get("part_name", ""),
                        e.get("purchased_variant", "")
                    )
                    enriched_keys.add(k)

                category_filter = payload.get("category", "electronics")
                platform_filter = payload.get("platform", "")
                limit = int(payload.get("limit", 200))

                conn = sqlite3.connect(self.commerce_store.database_path)
                conn.row_factory = sqlite3.Row
                cur = conn.cursor()

                query = "SELECT line_id, platform, order_id, product_name, variant_name, unit_price, quantity, category, item_url, shop_name, order_time FROM commerce_order_lines WHERE item_url != ''"
                params = []
                if category_filter and category_filter != "all":
                    query += " AND category = ?"
                    params.append(category_filter)
                if platform_filter and platform_filter != "all":
                    query += " AND platform = ?"
                    params.append(platform_filter)
                query += " ORDER BY rowid DESC LIMIT ?"
                params.append(limit)

                cur.execute(query, params)
                rows = [dict(r) for r in cur.fetchall()]

                pending = []
                for r in rows:
                    k = inv.build_procurement_key(
                        r["platform"], r["order_id"], r["line_id"],
                        r["product_name"], r["variant_name"]
                    )
                    if k not in enriched_keys:
                        pending.append(r)

                result = {
                    "total_pending": len(pending),
                    "enriched_count": len(existing_inv),
                    "items": pending
                }
            elif action == "enrich_single_item":
                import sys
                import base64
                from pathlib import Path
                labbot_dir = Path(r"C:\Users\Alandelone\CodeSpace_Local\labbot-commerce")
                bridge_dir = str(labbot_dir / "bridge")
                if bridge_dir not in sys.path:
                    sys.path.insert(0, bridge_dir)
                import inventory_persistence as inv
                import product_assets as assets

                item = payload.get("item", {})
                detail = payload.get("detail", {})

                root = labbot_dir / ".tmp-assets"
                root.mkdir(parents=True, exist_ok=True)
                variant = item.get("variant_name") or detail.get("selected_variant") or ""

                manifest_path = assets.archive(detail, root, variant)
                manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))

                for img_entry in manifest_data.get("images", []):
                    if img_entry.get("file") and (manifest_path.parent / img_entry["file"]).is_file():
                        try:
                            img_bytes = (manifest_path.parent / img_entry["file"]).read_bytes()
                            img_analysis = assets.analyze_image(img_bytes, img_entry["mime"], variant, source_type=detail.get("source_type", ""))
                            img_entry["analysis"] = img_analysis
                            img_entry["keep_as_engineering_diagram"] = bool(img_analysis.get("is_engineering_diagram"))
                            img_entry["state"] = "complete"
                        except Exception as ocr_err:
                            img_entry["state"] = "analysis_failed"
                            img_entry["error"] = str(ocr_err)

                assets.write_json(manifest_path, manifest_data)

                order_info = {
                    "platform": item.get("platform") or detail.get("platform"),
                    "order_id": item.get("order_id"),
                    "order_time": item.get("order_time"),
                    "shop_name": item.get("shop_name") or detail.get("shop")
                }
                inv_record = inv.build_inventory_record(order_info, item, detail, manifest_data)

                inv_file = labbot_dir / "lab_inventory_components.json"
                md_file = labbot_dir / "all_platforms_orders_combined.md"
                xlsx_file = labbot_dir / "commerce_tri_platform_orders.xlsx"
                pers_res = inv.execute_dual_track_persistence(md_file, xlsx_file, inv_file, [inv_record])

                assets.purge_raw_images(manifest_path, keep_thumbnail=True, preserve_engineering_diagrams=True)

                thumb_data_url = ""
                thumb_file = manifest_path.parent / manifest_data.get("thumbnail_file", "thumb.webp")
                if thumb_file.is_file():
                    thumb_data_url = "data:image/webp;base64," + base64.b64encode(thumb_file.read_bytes()).decode("ascii")

                result = {
                    "success": True,
                    "record": inv_record,
                    "thumbnail_url": thumb_data_url,
                    "persistence": pers_res
                }
            else:
                return {
                    "protocol_version": PROTOCOL_VERSION,
                    "request_id": req_id,
                    "success": False,
                    "error": f"Unknown action: '{action}'.",
                }

            return {
                "protocol_version": PROTOCOL_VERSION,
                "request_id": req_id,
                "success": True,
                "result": result,
            }
        except Exception as exc:  # noqa: BLE001
            return {
                "protocol_version": PROTOCOL_VERSION,
                "request_id": req_id,
                "success": False,
                "error": str(exc),
            }

    def run_loop(self) -> None:
        """Processes messages sequentially until EOF on in_stream."""
        while True:
            try:
                msg = read_message(self.in_stream)
                if msg is None:
                    # Clean EOF
                    break
                response = self.handle_request(msg)
                write_message(response, self.out_stream)
            except (KeyboardInterrupt, SystemExit):
                break
            except Exception as exc:  # noqa: BLE001
                err_resp = {
                    "protocol_version": PROTOCOL_VERSION,
                    "success": False,
                    "error": str(exc),
                }
                try:
                    write_message(err_resp, self.out_stream)
                except Exception:  # noqa: BLE001
                    break
