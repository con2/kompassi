#!/usr/bin/env python3
"""
Check whether Paytrail accepts a merchant ID and secret, without creating a payment.

Calls GET /merchants/payment-providers signed with the given credentials, the same request
kompassi.tickets_v2.providers.paytrail.check_paytrail_credentials makes before saving a new
secret. The signature is built like kompassi/tickets_v2/optimized_server/utils/paytrail_hmac.py:
the checkout- headers sorted by name as "name:value" lines, then the body (an empty string for
GET), joined with newlines.

Standard library only, so it runs without the project's virtualenv.

The secret is read from a hidden prompt (or from stdin when not on a terminal), never from the
command line, so it stays out of shell history.

Usage:
    scripts/check-paytrail-credentials.py --merchant-id 123456
    scripts/check-paytrail-credentials.py --test-merchant
    scripts/check-paytrail-credentials.py --test-merchant --wrong-secret
    pass show paytrail/foo | scripts/check-paytrail-credentials.py -m 123456

Exit codes: 0 accepted, 1 refused (401), 2 any other error, including usage errors.
"""

import argparse
import getpass
import hmac
import math
import sys
import threading
import urllib.error
import urllib.request
import uuid
from datetime import UTC, datetime

# Paytrail's public test merchant, also in kompassi.payments META_DEFAULTS.
TEST_MERCHANT_ID = "375917"
TEST_MERCHANT_SECRET = "SAIPPUAKAUPPIAS"

# Paytrail has a single API host; test merchants use the same one.
DEFAULT_BASE_URL = "https://services.paytrail.com"
PATH = "/merchants/payment-providers"


class NoRedirects(urllib.request.HTTPRedirectHandler):
    """
    Never follow redirects: the signed headers must not go to another host, and a redirect target's
    200 must not read as Paytrail accepting the credentials. A redirect then surfaces as an HTTPError.
    """

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = urllib.request.build_opener(NoRedirects)


def hmac_payload(headers: dict[str, str], body: str) -> str:
    lines = [f"{key}:{value}" for key, value in sorted(headers.items()) if key.startswith("checkout-")]
    lines.append(body)
    return "\n".join(lines)


def sign(secret: str, headers: dict[str, str], body: str) -> str:
    return hmac.new(secret.encode(), hmac_payload(headers, body).encode(), "sha256").hexdigest()


def read_secret() -> str:
    if sys.stdin.isatty():
        return getpass.getpass("Paytrail secret: ")
    return sys.stdin.readline()


def main() -> int:
    parser = argparse.ArgumentParser(description=f"Check a Paytrail merchant ID and secret against GET {PATH}")
    who = parser.add_mutually_exclusive_group(required=True)
    who.add_argument("-m", "--merchant-id", help="Paytrail merchant ID (checkout-account)")
    who.add_argument(
        "-t",
        "--test-merchant",
        action="store_true",
        help=f"use Paytrail's public test merchant {TEST_MERCHANT_ID} and its published secret; no prompt",
    )
    parser.add_argument(
        "--wrong-secret",
        action="store_true",
        help="with --test-merchant: sign with a deliberately wrong secret, expect 401",
    )
    parser.add_argument(
        "-u",
        "--base-url",
        default=DEFAULT_BASE_URL,
        help=f"Paytrail API base URL, for a different (test) instance (default: {DEFAULT_BASE_URL})",
    )
    parser.add_argument("--timeout", type=float, default=10, help="request timeout in seconds (default: 10)")
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="print the signed payload, request and response (never the secret)",
    )
    args = parser.parse_args()

    if not (math.isfinite(args.timeout) and 0 < args.timeout <= threading.TIMEOUT_MAX):
        parser.error("--timeout must be a positive number of seconds")

    if args.wrong_secret and not args.test_merchant:
        parser.error("--wrong-secret only works with --test-merchant")

    if args.test_merchant:
        merchant = TEST_MERCHANT_ID
        secret = TEST_MERCHANT_SECRET + ("X" if args.wrong_secret else "")
    else:
        merchant = args.merchant_id
        secret = read_secret().strip()
        if not secret:
            print("Empty secret.", file=sys.stderr)
            return 2

    url = args.base_url.rstrip("/") + PATH
    headers = {
        "checkout-account": merchant,
        "checkout-algorithm": "sha256",
        "checkout-method": "GET",
        "checkout-nonce": str(uuid.uuid4()),
        "checkout-timestamp": datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "platform-name": "kompassi",
    }
    signature = sign(secret, headers, "")

    if args.verbose:
        print("GET", url)
        for key, value in sorted(headers.items()):
            print(f"  {key}: {value}")
        print("  signature:", signature)
        print("Signed payload (\\n shown as ⏎):")
        print(">>>" + hmac_payload(headers, "").replace("\n", "⏎") + "<<<")

    request = urllib.request.Request(url, headers={**headers, "signature": signature}, method="GET")

    def fetch() -> tuple[int, str, dict[str, str]]:
        try:
            with OPENER.open(request, timeout=args.timeout) as response:
                return (
                    response.status,
                    response.read().decode(),
                    {key.lower(): value for key, value in response.headers.items()},
                )
        except urllib.error.HTTPError as e:
            return (
                e.code,
                e.read().decode(errors="replace"),
                {key.lower(): value for key, value in e.headers.items()},
            )

    # urlopen's timeout applies to each socket operation, not to the whole request, so a slowly
    # trickling body could outlast it. Run the request in a daemon thread and give up at the deadline.
    outcome: dict[str, object] = {}

    def run() -> None:
        try:
            outcome["result"] = fetch()
        except Exception as e:
            outcome["error"] = e

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    thread.join(args.timeout)

    if thread.is_alive():
        print(f"Could not reach Paytrail: no complete response in {args.timeout:g} seconds", file=sys.stderr)
        return 2
    if "error" in outcome:
        print("Could not reach Paytrail:", outcome["error"], file=sys.stderr)
        return 2
    status, body, response_headers = outcome["result"]  # type: ignore

    if args.verbose:
        print("HTTP", status)
        for key, value in sorted(response_headers.items()):
            print(f"  {key}: {value}")
        print(body[:2000])

    if status == 200:
        received = response_headers.get("signature")
        if received is None:
            print(f"ACCEPTED: Paytrail returned 200 for merchant {merchant} (response carried no signature to verify).")
        elif hmac.compare_digest(sign(secret, response_headers, body), received):
            print(
                f"ACCEPTED: Paytrail returned 200 for merchant {merchant} "
                "and the response signature verifies with this secret."
            )
        else:
            print(
                f"ACCEPTED (HTTP 200) for merchant {merchant} "
                "but the response signature did NOT verify with this secret."
            )
        return 0

    detail = f"\nBody: {body}" if body.strip() else ""
    if status == 401:
        print(
            f"REFUSED: HTTP 401 for merchant {merchant}. Either the secret is wrong, "
            f"or this merchant has no access to {PATH} (Paytrail uses 401 for both).{detail}",
            file=sys.stderr,
        )
        return 1

    print(f"ERROR: HTTP {status} for merchant {merchant}.{detail}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
