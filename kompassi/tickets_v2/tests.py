import json
import os
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from functools import cached_property
from types import SimpleNamespace
from typing import Any, Literal
from uuid import UUID, uuid4

import pydantic
import pytest
import requests
from django.core import mail
from django.test import override_settings
from django.utils import timezone

from kompassi.core.models.enums import ProgramRoleRetentionPolicy
from kompassi.core.models.event import Event
from kompassi.tickets_v2.graphql.mutations.confirm_order_cancellation import ConfirmOrderCancellation
from kompassi.tickets_v2.graphql.mutations.request_order_cancellation import RequestOrderCancellation
from kompassi.tickets_v2.models.meta import (
    DEFAULT_UNPAID_ORDER_CANCELLATION_DELAY_MINUTES,
    TicketsV2EventMeta,
)
from kompassi.tickets_v2.models.order import Order
from kompassi.tickets_v2.models.order_cancellation_token import OrderCancellationToken
from kompassi.tickets_v2.models.payment_stamp import PaymentStamp
from kompassi.tickets_v2.models.product import Product
from kompassi.tickets_v2.models.quota import Quota
from kompassi.tickets_v2.models.receipt import PendingReceipt
from kompassi.tickets_v2.models.ticket import Ticket
from kompassi.tickets_v2.optimized_server.excs import InvalidProducts
from kompassi.tickets_v2.optimized_server.excs import NotEnoughTickets as OptimizedNotEnoughTickets
from kompassi.tickets_v2.optimized_server.models.api import CreateOrderResponse, GetOrderResponse, GetProductsResponse
from kompassi.tickets_v2.optimized_server.models.customer import Customer
from kompassi.tickets_v2.optimized_server.models.enums import (
    PaymentProvider,
    PaymentStampType,
    PaymentStatus,
    ReceiptStatus,
    ReceiptType,
)
from kompassi.tickets_v2.optimized_server.models.order import CreateOrderRequest, OrderProduct, VatBreakdownLine
from kompassi.tickets_v2.optimized_server.models.product_validation import ProductValidationRow, _check_products
from kompassi.tickets_v2.optimized_server.providers.paytrail import PaymentCallback, PaytrailStatus
from kompassi.tickets_v2.optimized_server.utils.formatting import format_vat_rate
from kompassi.tickets_v2.optimized_server.utils.paytrail_hmac import calculate_hmac
from kompassi.tickets_v2.optimized_server.utils.uuid7 import uuid7
from kompassi.tickets_v2.reports.vat_by_month import VatByMonth
from kompassi.tickets_v2.utils.create_order import create_order

PAYTRAIL_TEST_ACCOUNT = "375917"
PAYTRAIL_TEST_SECRET = "SAIPPUAKAUPPIAS"


def test_paytrail_hmac():
    headers = {
        "checkout-account": PAYTRAIL_TEST_ACCOUNT,
        "checkout-algorithm": "sha256",
        "checkout-method": "POST",
        "checkout-nonce": "564635208570151",
        "checkout-timestamp": "2018-07-06T10:01:31.904Z",
    }

    body = {
        "stamp": "unique-identifier-for-merchant",
        "reference": "3759170",
        "amount": 1525,
        "currency": "EUR",
        "language": "FI",
        "items": [
            {
                "unitPrice": 1525,
                "units": 1,
                "vatPercentage": 24,
                "productCode": "#1234",
                "deliveryDate": "2018-09-01",
            }
        ],
        "customer": {"email": "test.customer@example.com"},
        "redirectUrls": {
            "success": "https://ecom.example.com/cart/success",
            "cancel": "https://ecom.example.com/cart/cancel",
        },
    }

    # encoded here without spaces in the output to match known hmac from examples
    # https://checkoutfinland.github.io/psp-api/#/examples?id=hmac-calculation-node-js
    body = json.dumps(body, separators=(",", ":"))

    assert (
        calculate_hmac(PAYTRAIL_TEST_SECRET, headers, body)
        == "3708f6497ae7cc55a2e6009fc90aa10c3ad0ef125260ee91b19168750f6d74f6"
    )


class TicketsV2Client:
    """
    Test client for the Tickets V2 API (Optimized Server).
    """

    event_slug: str
    api_url: str

    def __init__(self, event_slug: str, api_url: str = "http://localhost:7998/api/tickets-v2"):
        self.event_slug = event_slug
        self.api_url = api_url

    @cached_property
    def event(self) -> Event:
        return Event.objects.get(slug=self.event_slug)

    @cached_property
    def _headers(self) -> dict[str, str]:
        return {"x-api-key": os.environ.get("KOMPASSI_TICKETS_V2_API_KEY", "secret")}

    def _get_url(self, *path_components: Any):
        parts = [
            self.api_url,
            self.event_slug,
            *path_components,
            # trailing slash to avoid 307 redirect from Starlette
            "",
        ]
        return "/".join(str(part) for part in parts)

    def _get(self, *path_components: Any, query: dict[str, Any] | None = None):
        response = requests.get(self._get_url(*path_components), params=query, headers=self._headers)
        response.raise_for_status()
        return response.json()

    def _post(self, *path_components: Any, body: pydantic.BaseModel | None = None):
        response = requests.post(
            self._get_url(*path_components),
            json=body.model_dump(mode="json", by_alias=True) if body is not None else None,
            headers=self._headers,
        )
        response.raise_for_status()
        return response.json()

    def get_products(self):
        return GetProductsResponse.model_validate(self._get("products"))

    def create_order(self, request: CreateOrderRequest) -> CreateOrderResponse:
        # TODO mock Paytrail API use (currently actually calls Paytrail with test merchant)
        return CreateOrderResponse.model_validate(self._post("orders", body=request))

    def get_order(self, order_id: UUID):
        return GetOrderResponse.model_validate(self._get("orders", order_id))

    def pay(self, order_id: UUID) -> CreateOrderResponse:
        # TODO mock Paytrail API use (currently actually calls Paytrail with test merchant)
        return CreateOrderResponse.model_validate(self._post("orders", order_id, "payment", body=None))

    def payment_callback(
        self,
        order_id: UUID,
        status: PaytrailStatus,
        mode: Literal["redirect", "callback"] = "redirect",
    ):
        """
        NOTE: Always simulates redirect or callback for the *latest* payment attempt for now.
        If you need to test multiple concurrent payment attempts, need to select the correct
        payment stamp by `data["reference"]` or similar.
        """
        query = PaymentCallback(
            account=PAYTRAIL_TEST_ACCOUNT,
            algorithm="sha256",
            # NOTE: abusing the fact the implementation does not check the sum here
            amount_cents=0,
            # NOTE: may break if we harden the way stamps are handled to check that stamps match
            stamp=uuid7(),
            reference="impl does not care about reference",
            transaction_id=str(uuid4()),
            status=status,
            provider_name="dummy",
            signature="",
        ).model_dump(mode="json", by_alias=True)
        signature = calculate_hmac(PAYTRAIL_TEST_SECRET, query)
        query["signature"] = signature

        # can't use _get because body is not JSON
        response = requests.get(
            self._get_url("orders", order_id, mode),
            params=query,
            allow_redirects=False,
        )

        match mode:
            case "redirect":
                assert response.status_code == 303
                assert response.headers["location"]
            case "callback":
                assert response.status_code == 200
                assert response.text == ""
            case _:
                raise ValueError(f"Unknown mode: {mode}")


class GraphQLClient:
    event_slug: str
    api_url: str

    def __init__(self, event_slug: str, api_url: str = "http://localhost:8000/graphql"):
        self.event_slug = event_slug
        self.api_url = api_url

    def _query(self, query: str, variables: dict[str, Any] | None = None):
        if variables is None:
            variables = {}

        response = requests.post(self.api_url, json={"query": query, "variables": variables})
        response.raise_for_status()
        return response.json()

    def _mutate(self, mutation: str, variables: dict[str, Any] | None = None):
        if variables is None:
            variables = {}

        response = requests.post(self.api_url, json={"mutation": mutation, "variables": variables})
        response.raise_for_status()
        return response.json()


@pytest.fixture
def tickets_v2_client() -> TicketsV2Client:
    return TicketsV2Client("tracon2025")


@pytest.fixture
def graphql_client() -> GraphQLClient:
    return GraphQLClient("tracon2025")


@pytest.mark.integration_test
def test_make_order(tickets_v2_client: TicketsV2Client):
    """
    Exercises the whole order process through the API.
    """
    products = tickets_v2_client.get_products()
    assert len(products.products) > 0

    order_request = CreateOrderRequest(
        products={products.products[-1].id: 3},
        customer=Customer(
            first_name="John",
            last_name="Doe",
            email="john.doe@example.com",
        ),
        language="en",
    )

    order_response = tickets_v2_client.create_order(order_request)
    assert order_response.status == PaymentStatus.PENDING
    assert order_response.payment_redirect

    # first payment attempt cancelled
    tickets_v2_client.payment_callback(order_response.order_id, PaytrailStatus.FAIL)

    # user redirected to order page
    get_order_response = tickets_v2_client.get_order(order_response.order_id)
    assert get_order_response.order.status == PaymentStatus.FAILED

    # second payment attempt successful
    pay_response = tickets_v2_client.pay(order_response.order_id)
    assert pay_response.status == PaymentStatus.PENDING
    assert pay_response.payment_redirect

    # let's do it with a callback just to exercise that, too
    tickets_v2_client.payment_callback(pay_response.order_id, PaytrailStatus.OK, "callback")

    # user redirected to order page again
    get_order_response = tickets_v2_client.get_order(order_response.order_id)
    assert get_order_response.order.status == PaymentStatus.PAID

    # the dev environment event has cancellation_period_days = 0 (the default),
    # so customer self-service cancellation is not offered
    assert get_order_response.order.can_request_cancellation is False
    assert get_order_response.order.cancellation_deadline is None


@pytest.mark.integration_test
def test_pay_rejects_unpayable_order(tickets_v2_client: TicketsV2Client):
    """
    The payment endpoint must reject attempts to pay for an order that is not
    payable (eg. already cancelled) with 409 ORDER_NOT_PAYABLE, rather than
    opening a fresh payment session for it.
    """
    from kompassi.tickets_v2.models.order import Order as DjangoOrder
    from kompassi.tickets_v2.optimized_server.models.enums import RefundType

    products = tickets_v2_client.get_products()
    order_request = CreateOrderRequest(
        products={products.products[-1].id: 1},
        customer=Customer(
            first_name="Jane",
            last_name="Doe",
            email="jane.doe@example.com",
        ),
        language="en",
    )
    order_response = tickets_v2_client.create_order(order_request)

    order = DjangoOrder.objects.get(event=tickets_v2_client.event, id=order_response.order_id)
    order.cancel_and_refund(RefundType.NONE)

    with pytest.raises(requests.exceptions.HTTPError) as exc_info:
        tickets_v2_client.pay(order_response.order_id)

    response = exc_info.value.response
    assert response.status_code == 409
    assert response.json()["detail"] == "ORDER_NOT_PAYABLE"
    assert not order.payment_stamps.filter(type=PaymentStampType.CREATE_PAYMENT_REQUEST).exists()


# ---------------------------------------------------------------------------
# VAT formatting / breakdown unit tests
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "rate,expected_en,expected_fi",
    [
        (Decimal(0), "0", "0"),
        (Decimal("0.00"), "0", "0"),
        (Decimal("10.00"), "10", "10"),
        (Decimal("13.50"), "13.5", "13,5"),
        (Decimal("14.00"), "14", "14"),
        (Decimal("25.50"), "25.5", "25,5"),
        (Decimal("0.50"), "0.5", "0,5"),
        (Decimal("99.99"), "99.99", "99,99"),
    ],
)
def test_format_vat_rate(rate, expected_en, expected_fi):
    """
    Regression test: Decimal('10.00').normalize() returns Decimal('1E+1'),
    so a naive str(rate.normalize()) implementation would render '1E+1'
    instead of '10' in receipts.
    """
    assert format_vat_rate(rate, "en") == expected_en
    assert format_vat_rate(rate, "fi") == expected_fi
    # Swedish uses the same decimal separator as Finnish
    assert format_vat_rate(rate, "sv") == expected_fi


def test_vat_breakdown_empty():
    assert VatBreakdownLine.from_order_products([]) == []


def test_vat_breakdown_sums_per_rate_and_returns_sorted():
    products = [
        OrderProduct(title="A", price=Decimal("125.50"), quantity=2, vat_percentage=Decimal("25.50")),
        OrderProduct(title="B", price=Decimal("114.00"), quantity=1, vat_percentage=Decimal("14.00")),
        OrderProduct(title="C", price=Decimal("125.50"), quantity=1, vat_percentage=Decimal("25.50")),
    ]
    breakdown = VatBreakdownLine.from_order_products(products)

    # Two rates present, sorted ascending.
    assert [line.rate for line in breakdown] == [Decimal("14.00"), Decimal("25.50")]

    # 14% line: 1 * 114 = 114 gross, VAT = 114 * 14/114 = 14
    assert breakdown[0].gross == Decimal("114.00")
    assert breakdown[0].vat == Decimal("14.00")
    assert breakdown[0].net == Decimal("100.00")

    # 25.5% line: 3 * 125.50 = 376.50 gross, VAT = 376.50 * 25.5/125.5 = 76.50
    assert breakdown[1].gross == Decimal("376.50")
    assert breakdown[1].vat == Decimal("76.50")
    assert breakdown[1].net == Decimal("300.00")


def test_vat_breakdown_zero_rate_kept():
    """
    The breakdown itself preserves 0% rates (used in receipts to itemize
    zero-rated lines). Filtering of 0% is the VAT-by-month report's concern.
    """
    products = [
        OrderProduct(title="Free", price=Decimal("5.00"), quantity=1, vat_percentage=Decimal(0)),
    ]
    breakdown = VatBreakdownLine.from_order_products(products)
    assert len(breakdown) == 1
    assert breakdown[0].rate == Decimal(0)
    assert breakdown[0].gross == Decimal("5.00")
    assert breakdown[0].vat == Decimal("0.00")
    assert breakdown[0].net == Decimal("5.00")


# ---------------------------------------------------------------------------
# VAT-by-month report integration tests
# ---------------------------------------------------------------------------


def _make_order(
    event: Event,
    when: datetime,
    product_data: dict[int, int],
    status: PaymentStatus = PaymentStatus.PAID,
    total_price: Decimal = Decimal(0),
) -> UUID:
    """
    Insert a tickets_v2_order row directly via SQL.

    Bypasses the ORM because tickets_v2_order.order_number is GENERATED ALWAYS
    AS IDENTITY at the DB layer, so Django can't INSERT through the column;
    the production code path goes through create_order.sql for the same reason.
    Returns the order id.
    """
    from django.db import connection

    order_id = uuid7(when)
    with connection.cursor() as cursor:
        cursor.execute(
            """
            insert into tickets_v2_order
                (id, event_id, cached_status, cached_price, language, product_data,
                 first_name, last_name, email, phone)
            values
                (%s, %s, %s, %s, %s, %s::jsonb, %s, %s, %s, %s)
            """,
            [
                str(order_id),
                event.id,
                status.value,
                str(total_price),
                "en",
                json.dumps({str(pid): qty for pid, qty in product_data.items()}),
                "Test",
                "Customer",
                "test@example.com",
                "",
            ],
        )
    return order_id


@pytest.fixture
def vat_report_event(db):
    from kompassi.tickets_v2.models.receipt import Receipt

    event, _ = Event.get_or_create_dummy(name="VAT report test event")
    # Sanity-check the timezone the report relies on for month bucketing.
    assert event.timezone_name == "Europe/Helsinki"
    Order.ensure_partition(event)
    PaymentStamp.ensure_partition(event)
    Receipt.ensure_partition(event)
    return event


@pytest.mark.django_db
def test_vat_by_month_report_empty(vat_report_event: Event):
    """No orders → no rows, but the report still renders with the fixed columns."""
    report = VatByMonth.report(vat_report_event, "en")
    assert report.slug == "vat_by_month"
    assert report.rows == []
    assert [c.slug for c in report.columns] == ["month", "vat_rate", "sold", "returned", "net", "vat"]
    assert report.total_row is None  # has_total_row is False when there are no rows


@pytest.mark.django_db
def test_vat_by_month_report_basic(vat_report_event: Event):
    """
    Multiple VAT rates across multiple months, with an unpaid order and a
    zero-VAT order included to verify both filters.
    """
    # Prices chosen so VAT comes out to clean Decimals:
    #  - 125.50 @ 25.5% → VAT/unit = 125.50 * 25.5 / 125.5 = 25.50
    #  - 114.00 @ 14%   → VAT/unit = 114.00 * 14 / 114   = 14.00
    standard = Product.objects.create(
        event=vat_report_event,
        title="Standard product",
        description="",
        price=Decimal("125.50"),
        vat_percentage=Decimal("25.50"),
    )
    reduced = Product.objects.create(
        event=vat_report_event,
        title="Food product",
        description="",
        price=Decimal("114.00"),
        vat_percentage=Decimal("14.00"),
    )
    zero_rated = Product.objects.create(
        event=vat_report_event,
        title="Free product",
        description="",
        price=Decimal("5.00"),
        vat_percentage=Decimal(0),
    )

    # Jan 2026 (Helsinki): 1× standard, paid at order time → 25.5% row = 125.50
    jan_when = datetime(2026, 1, 15, 12, 0, tzinfo=UTC)
    jan_order = _make_order(vat_report_event, jan_when, {standard.id: 1})
    _add_stamp(vat_report_event, jan_order, status=PaymentStatus.PAID, when=jan_when)

    # Feb 2026 (Helsinki): 1× standard + 2× reduced, paid at order time
    feb_when = datetime(2026, 2, 10, 12, 0, tzinfo=UTC)
    feb_order = _make_order(vat_report_event, feb_when, {standard.id: 1, reduced.id: 2})
    _add_stamp(vat_report_event, feb_order, status=PaymentStatus.PAID, when=feb_when)

    # Unpaid Feb order (no PAID stamp, must be excluded)
    _make_order(
        vat_report_event,
        datetime(2026, 2, 20, 12, 0, tzinfo=UTC),
        {standard.id: 1},
        status=PaymentStatus.PENDING,
    )
    # Paid zero-VAT Feb order (must be excluded, its only line has vat_percentage=0)
    zero_when = datetime(2026, 2, 25, 12, 0, tzinfo=UTC)
    zero_order = _make_order(vat_report_event, zero_when, {zero_rated.id: 1})
    _add_stamp(vat_report_event, zero_order, status=PaymentStatus.PAID, when=zero_when)

    report = VatByMonth.report(vat_report_event, "en")

    column_slugs = [c.slug for c in report.columns]
    assert column_slugs == ["month", "vat_rate", "sold", "returned", "net", "vat"]

    assert report.rows == [
        ["2026-01", "25.5%", 125.50, 0.00, 125.50, 25.50],
        ["2026-02", "14%", 228.00, 0.00, 228.00, 28.00],
        ["2026-02", "25.5%", 125.50, 0.00, 125.50, 25.50],
    ]

    assert report.total_row == ["Total", "", 479.00, 0.00, 479.00, 79.00]


@pytest.mark.django_db
def test_vat_by_month_report_refund_lands_in_refund_month(vat_report_event: Event):
    """
    A sale belongs to the month of its first PAID stamp, a return to the month
    of its first REFUNDED stamp — they can land in different months and the
    sale's month is not touched by the later refund. A REFUND_REQUESTED stamp
    (CREATE_REFUND_SUCCESS type) alone does not make an order a return yet:
    the money has not been confirmed returned.
    """
    product = Product.objects.create(
        event=vat_report_event,
        title="Standard",
        description="",
        price=Decimal("125.50"),
        vat_percentage=Decimal("25.50"),
    )

    refunded_order = _make_order(vat_report_event, datetime(2026, 1, 15, 12, 0, tzinfo=UTC), {product.id: 1})
    _add_stamp(
        vat_report_event, refunded_order, status=PaymentStatus.PAID, when=datetime(2026, 1, 15, 12, 0, tzinfo=UTC)
    )
    _add_stamp(
        vat_report_event,
        refunded_order,
        status=PaymentStatus.REFUNDED,
        type=PaymentStampType.MANUAL_REFUND,
        when=datetime(2026, 2, 10, 12, 0, tzinfo=UTC),
    )

    pending_refund_order = _make_order(vat_report_event, datetime(2026, 1, 20, 12, 0, tzinfo=UTC), {product.id: 1})
    _add_stamp(
        vat_report_event,
        pending_refund_order,
        status=PaymentStatus.PAID,
        when=datetime(2026, 1, 20, 12, 0, tzinfo=UTC),
    )
    _add_stamp(
        vat_report_event,
        pending_refund_order,
        status=PaymentStatus.REFUND_REQUESTED,
        type=PaymentStampType.CREATE_REFUND_SUCCESS,
        when=datetime(2026, 2, 15, 12, 0, tzinfo=UTC),
    )

    report = VatByMonth.report(vat_report_event, "en")
    assert report.rows == [
        ["2026-01", "25.5%", 251.00, 0.00, 251.00, 51.00],
        ["2026-02", "25.5%", 0.00, -125.50, -125.50, -25.50],
    ]


@pytest.mark.django_db
def test_vat_by_month_report_sale_month_is_payment_month(vat_report_event: Event):
    """
    An order created just before midnight UTC but paid a bit later, once the
    payment moment has already rolled over into February in Helsinki (UTC+2),
    is bucketed by the payment month, not the order's creation month.
    """
    product = Product.objects.create(
        event=vat_report_event,
        title="Standard",
        description="",
        price=Decimal("125.50"),
        vat_percentage=Decimal("25.50"),
    )
    order_id = _make_order(vat_report_event, datetime(2026, 1, 31, 22, 0, tzinfo=UTC), {product.id: 1})
    # UTC moment that is already in February when projected into Europe/Helsinki.
    _add_stamp(vat_report_event, order_id, status=PaymentStatus.PAID, when=datetime(2026, 1, 31, 23, 30, tzinfo=UTC))

    report = VatByMonth.report(vat_report_event, "en")
    assert [row[0] for row in report.rows] == ["2026-02"]


@pytest.mark.django_db
def test_vat_by_month_report_paid_then_cancelled_without_refund_stays_a_sale(vat_report_event: Event):
    """
    A paid order later cancelled without a refund keeps its money: the sale
    stays counted and nothing is subtracted as a return.
    """
    product = Product.objects.create(
        event=vat_report_event,
        title="Standard",
        description="",
        price=Decimal("125.50"),
        vat_percentage=Decimal("25.50"),
    )
    when = datetime(2026, 1, 15, 12, 0, tzinfo=UTC)
    order_id = _make_order(vat_report_event, when, {product.id: 1})
    _add_stamp(vat_report_event, order_id, status=PaymentStatus.PAID, when=when)
    _add_stamp(
        vat_report_event,
        order_id,
        status=PaymentStatus.CANCELLED,
        type=PaymentStampType.CANCEL_WITHOUT_REFUND,
        when=datetime(2026, 1, 20, 12, 0, tzinfo=UTC),
    )

    report = VatByMonth.report(vat_report_event, "en")
    assert report.rows == [["2026-01", "25.5%", 125.50, 0.00, 125.50, 25.50]]


@pytest.mark.django_db
def test_vat_by_month_report_duplicate_paid_stamps_count_once(vat_report_event: Event):
    """
    A Paytrail payment produces both a redirect and a callback PAID stamp for
    the same payment. The order's gross must not be double-counted, and the
    month is decided by the earlier of the two stamps.
    """
    product = Product.objects.create(
        event=vat_report_event,
        title="Standard",
        description="",
        price=Decimal("125.50"),
        vat_percentage=Decimal("25.50"),
    )
    order_id = _make_order(vat_report_event, datetime(2026, 1, 15, 12, 0, tzinfo=UTC), {product.id: 1})
    _add_stamp(
        vat_report_event,
        order_id,
        status=PaymentStatus.PAID,
        type=PaymentStampType.PAYMENT_REDIRECT,
        when=datetime(2026, 1, 15, 12, 0, tzinfo=UTC),
    )
    _add_stamp(
        vat_report_event,
        order_id,
        status=PaymentStatus.PAID,
        type=PaymentStampType.PAYMENT_CALLBACK,
        when=datetime(2026, 2, 1, 12, 0, tzinfo=UTC),
    )

    report = VatByMonth.report(vat_report_event, "en")
    assert report.rows == [["2026-01", "25.5%", 125.50, 0.00, 125.50, 25.50]]


@pytest.mark.django_db
def test_vat_by_month_report_localized_titles(vat_report_event: Event):
    """The VAT rate cell and the new column titles follow the requested locale."""
    product = Product.objects.create(
        event=vat_report_event,
        title="Standard",
        description="",
        price=Decimal("125.50"),
        vat_percentage=Decimal("25.50"),
    )
    when = datetime(2026, 3, 15, 12, 0, tzinfo=UTC)
    order_id = _make_order(vat_report_event, when, {product.id: 1})
    _add_stamp(vat_report_event, order_id, status=PaymentStatus.PAID, when=when)

    en_report = VatByMonth.report(vat_report_event, "en")
    fi_report = VatByMonth.report(vat_report_event, "fi")

    assert en_report.rows[0][1] == "25.5%"
    assert fi_report.rows[0][1] == "25,5%"

    en_titles = {c.slug: c.title for c in en_report.columns}
    fi_titles = {c.slug: c.title for c in fi_report.columns}
    assert en_titles["vat_rate"]["en"] == "VAT rate"
    assert fi_titles["vat_rate"]["fi"] == "ALV-kanta"
    assert en_titles["sold"]["en"] == "Sold"
    assert fi_titles["sold"]["fi"] == "Myynti"
    assert en_titles["returned"]["en"] == "Returned"
    assert fi_titles["returned"]["fi"] == "Palautukset"
    assert en_titles["net"]["en"] == "Net"
    assert fi_titles["net"]["fi"] == "Netto"
    assert en_titles["vat"]["en"] == "Tax payable"
    assert fi_titles["vat"]["fi"] == "Maksettava vero"


# ---------------------------------------------------------------------------
# Order filtering tests
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_filter_orders_by_product_includes_superseded_versions(vat_report_event: Event):
    """
    Editing a product creates a new revision (superseded_by), but old orders keep
    referencing the old product id in product_data. Filtering orders by the
    current product id must still return orders made against an older, superseded
    version of that product (see update_product.py:137-155 for how revisions are created).
    """
    old_product = Product.objects.create(
        event=vat_report_event,
        title="Seminar ticket",
        description="",
        price=Decimal("10.00"),
        vat_percentage=Decimal("25.50"),
    )
    old_order_id = _make_order(vat_report_event, datetime(2026, 1, 1, 12, 0, tzinfo=UTC), {old_product.id: 1})

    new_product = Product.objects.create(
        event=vat_report_event,
        title="Seminar ticket",
        description="",
        price=Decimal("12.00"),
        vat_percentage=Decimal("25.50"),
    )
    old_product.superseded_by = new_product
    old_product.save()
    new_order_id = _make_order(vat_report_event, datetime(2026, 2, 1, 12, 0, tzinfo=UTC), {new_product.id: 1})

    filters = [SimpleNamespace(dimension="product", values=[str(new_product.id)])]
    filtered_order_ids = set(
        Order.filter_orders(Order.objects.filter(event=vat_report_event), filters=filters).values_list("id", flat=True)
    )

    assert filtered_order_ids == {old_order_id, new_order_id}


# ---------------------------------------------------------------------------
# Customer self-service cancellation tests
# ---------------------------------------------------------------------------


def _add_provider_paid_stamp(event: Event, order_id: UUID):
    """
    Simulate a successful payment via a payment provider. The payment stamp
    trigger updates the cached status of the order to PAID.
    """
    PaymentStamp(
        event=event,
        order_id=order_id,
        correlation_id=uuid7(),
        provider=PaymentProvider.PAYTRAIL,
        type=PaymentStampType.PAYMENT_CALLBACK,
        status=PaymentStatus.PAID,
        data={},
    ).save()


def _add_stamp(
    event: Event,
    order_id: UUID,
    *,
    status: PaymentStatus,
    provider: PaymentProvider = PaymentProvider.PAYTRAIL,
    type: PaymentStampType = PaymentStampType.PAYMENT_CALLBACK,
    correlation_id: UUID | None = None,
    when: datetime | None = None,
) -> PaymentStamp:
    stamp = PaymentStamp(
        event=event,
        id=uuid7(when) if when is not None else uuid7(),
        order_id=order_id,
        correlation_id=correlation_id or uuid7(),
        provider=provider,
        type=type,
        status=status,
        data={},
    )
    stamp.save()
    return stamp


@pytest.fixture
def quota_product(cancellation_event):
    """
    A product tied to a quota with a controllable number of free tickets, for
    exercising tickets_v2_ensure_tickets via payment stamps and Order.fulfil().
    """
    event = cancellation_event
    quota = Quota.objects.create(event=event, name="Test quota")
    product = Product.objects.create(
        event=event,
        title="Test ticket",
        description="",
        price=Decimal("10.00"),
        vat_percentage=Decimal("25.50"),
    )
    product.quotas.add(quota)
    return event, product, quota


def _request_input(event: Event, order_id: UUID):
    return SimpleNamespace(event_slug=event.slug, order_id=str(order_id))


def _confirm_input(event: Event, order_id: UUID, code: str):
    return SimpleNamespace(event_slug=event.slug, order_id=str(order_id), code=code)


@pytest.fixture
def cancellation_event(db):
    from kompassi.event_log_v2.models.entry import Entry

    event, _ = Event.get_or_create_dummy(name="Cancellation test event")
    (admin_group,) = TicketsV2EventMeta.get_or_create_groups(event, ["admins"])
    meta, _ = TicketsV2EventMeta.objects.update_or_create(
        event=event,
        defaults=dict(
            admin_group=admin_group,
            contact_email="Test Ticket Sales <tickets@example.com>",
            cancellation_period_days=14,
        ),
    )
    meta.ensure_partitions()
    Entry.ensure_partitions()
    return event


def _get_order(event: Event, order_id: UUID) -> Order:
    return Order.objects.get(event=event, id=order_id)


@pytest.mark.django_db
def test_can_be_cancelled_by_customer_zero_price(cancellation_event: Event):
    event = cancellation_event
    now = datetime.now(UTC)

    order_id = _make_order(event, now, {}, status=PaymentStatus.PAID)
    order = _get_order(event, order_id)

    # event starts in 60 days, so the deadline comes from the cancellation period
    assert order.cancellation_deadline == order.timestamp + timedelta(days=14)
    assert order.can_be_cancelled_by_customer()


@pytest.mark.django_db
def test_can_be_cancelled_by_customer_provider_paid(cancellation_event: Event):
    event = cancellation_event
    now = datetime.now(UTC)

    order_id = _make_order(event, now, {}, status=PaymentStatus.PENDING, total_price=Decimal("10.00"))
    _add_provider_paid_stamp(event, order_id)

    order = _get_order(event, order_id)
    assert order.status == PaymentStatus.PAID
    assert order.can_be_cancelled_by_customer()


@pytest.mark.django_db
def test_can_be_cancelled_by_customer_manually_paid(cancellation_event: Event):
    """
    A paid order with money paid outside a payment provider (eg. marked as paid
    by an admin) cannot be self-service cancelled because the money cannot be
    automatically refunded.
    """
    event = cancellation_event
    now = datetime.now(UTC)

    order_id = _make_order(event, now, {}, status=PaymentStatus.PAID, total_price=Decimal("10.00"))
    assert not _get_order(event, order_id).can_be_cancelled_by_customer()


def _make_paid_eticket_order(event: Event) -> tuple[Order, Product]:
    """
    A zero-price paid order of one product with one e-ticket, with the
    Lippukala order and code created as the receipt worker would.
    """
    product = Product.objects.create(
        event=event,
        title="Test e-ticket",
        description="",
        price=Decimal(0),
        vat_percentage=Decimal(0),
        etickets_per_product=1,
    )
    order_id = _make_order(event, datetime.now(UTC), {product.id: 1}, status=PaymentStatus.PAID)
    order = _get_order(event, order_id)

    PendingReceipt.event_cache_refreshed_at = None
    lippukala_order = PendingReceipt.from_order(order).get_or_create_lippukala_order()
    assert lippukala_order is not None
    assert lippukala_order.code_set.count() == 1

    return order, product


@pytest.mark.django_db
def test_can_be_cancelled_by_customer_used_eticket(cancellation_event: Event):
    """
    Once any e-ticket of the order has been checked in at the door, the order
    can no longer be self-service cancelled. Ticket sales decide about refunds.
    """
    event = cancellation_event
    order, _ = _make_paid_eticket_order(event)

    assert not order.has_used_etickets
    assert order.can_be_cancelled_by_customer()

    PendingReceipt.event_cache_refreshed_at = None
    assert PendingReceipt.from_order(order).is_customer_cancellable

    order.lippukala_codes.get().set_used(used_at="test station")

    order = _get_order(event, order.id)
    assert order.has_used_etickets
    assert not order.can_be_cancelled_by_customer()

    PendingReceipt.event_cache_refreshed_at = None
    assert not PendingReceipt.from_order(order).is_customer_cancellable

    with pytest.raises(ValueError):
        RequestOrderCancellation.mutate(None, None, _request_input(event, order.id))
    assert not OrderCancellationToken.objects.filter(event=event, order_id=order.id).exists()


@pytest.mark.django_db
def test_confirm_order_cancellation_eticket_used_after_request(cancellation_event: Event):
    """
    Eligibility is re-checked at confirmation time: a ticket that is checked in
    between requesting and confirming the cancellation blocks the cancellation.
    """
    event = cancellation_event
    order, _ = _make_paid_eticket_order(event)

    RequestOrderCancellation.mutate(None, None, _request_input(event, order.id))
    token = OrderCancellationToken.objects.get(event=event, order_id=order.id, state="valid")

    order.lippukala_codes.get().set_used(used_at="test station")

    with pytest.raises(ValueError):
        ConfirmOrderCancellation.mutate(None, None, _confirm_input(event, order.id, token.code))

    assert _get_order(event, order.id).status == PaymentStatus.PAID


@pytest.mark.django_db
def test_optimized_server_get_order_reports_used_etickets(cancellation_event: Event):
    """
    The anonymous order API computes has_used_etickets in SQL. Exercise the query
    against the same schema the Django models use.
    """
    from django.db import connection

    from kompassi.tickets_v2.optimized_server.models.order import Order as OptimizedOrder

    event = cancellation_event
    order, _ = _make_paid_eticket_order(event)

    def has_used_etickets_via_sql() -> bool:
        with connection.cursor() as cursor:
            cursor.execute(OptimizedOrder.query.decode(), dict(event_id=event.id, order_id=order.id))
            rows = cursor.fetchall()
        assert len(rows) == 1
        return rows[0][-1]

    assert has_used_etickets_via_sql() is False

    order.lippukala_codes.get().set_used(used_at="test station")
    assert has_used_etickets_via_sql() is True


@pytest.mark.django_db
def test_can_be_cancelled_by_customer_period_expired(cancellation_event: Event):
    event = cancellation_event
    when = datetime.now(UTC) - timedelta(days=15)

    order_id = _make_order(event, when, {}, status=PaymentStatus.PAID)
    assert not _get_order(event, order_id).can_be_cancelled_by_customer()


@pytest.mark.django_db
def test_can_be_cancelled_by_customer_event_started(cancellation_event: Event):
    event = cancellation_event
    event.start_time = datetime.now(UTC) - timedelta(hours=1)
    event.save(update_fields=["start_time"])

    order_id = _make_order(event, datetime.now(UTC), {}, status=PaymentStatus.PAID)
    assert not _get_order(event, order_id).can_be_cancelled_by_customer()


@pytest.mark.django_db
def test_can_be_cancelled_by_customer_no_start_time(cancellation_event: Event):
    event = cancellation_event
    event.start_time = None
    event.end_time = None
    event.save(update_fields=["start_time", "end_time"])

    order_id = _make_order(event, datetime.now(UTC), {}, status=PaymentStatus.PAID)
    order = _get_order(event, order_id)
    assert order.cancellation_deadline == order.timestamp + timedelta(days=14)
    assert order.can_be_cancelled_by_customer()


@pytest.mark.django_db
def test_can_be_cancelled_by_customer_disabled(cancellation_event: Event):
    event = cancellation_event
    meta = TicketsV2EventMeta.objects.get(event=event)
    meta.cancellation_period_days = 0
    meta.save(update_fields=["cancellation_period_days"])

    order_id = _make_order(event, datetime.now(UTC), {}, status=PaymentStatus.PAID)
    order = _get_order(event, order_id)
    assert order.cancellation_deadline is None
    assert not order.can_be_cancelled_by_customer()


@pytest.mark.django_db
@pytest.mark.parametrize(
    "status",
    [
        PaymentStatus.NOT_STARTED,
        PaymentStatus.PENDING,
        PaymentStatus.FAILED,
        PaymentStatus.CANCELLED,
        PaymentStatus.REFUND_REQUESTED,
        PaymentStatus.REFUND_FAILED,
        PaymentStatus.REFUNDED,
    ],
)
def test_can_be_cancelled_by_customer_wrong_status(cancellation_event: Event, status: PaymentStatus):
    event = cancellation_event
    order_id = _make_order(event, datetime.now(UTC), {}, status=status)
    assert not _get_order(event, order_id).can_be_cancelled_by_customer()


@pytest.mark.django_db
def test_request_order_cancellation(cancellation_event: Event):
    event = cancellation_event
    order_id = _make_order(event, datetime.now(UTC), {}, status=PaymentStatus.PAID)

    RequestOrderCancellation.mutate(None, None, _request_input(event, order_id))

    token = OrderCancellationToken.objects.get(event=event, order_id=order_id, state="valid")
    assert len(mail.outbox) == 1
    message = mail.outbox[0]
    assert token.confirmation_url in message.body
    assert message.to == ["Test Customer <test@example.com>"]
    assert message.reply_to == ["Test Ticket Sales <tickets@example.com>"]

    # requesting again right away is throttled (email bombing prevention)
    with pytest.raises(ValueError):
        RequestOrderCancellation.mutate(None, None, _request_input(event, order_id))
    token.refresh_from_db()
    assert token.state == "valid"
    assert len(mail.outbox) == 1

    # once the throttle period has passed, requesting again
    # revokes the previous token and sends a new one
    OrderCancellationToken.objects.filter(pk=token.pk).update(created_at=datetime.now(UTC) - timedelta(minutes=2))
    RequestOrderCancellation.mutate(None, None, _request_input(event, order_id))
    token.refresh_from_db()
    assert token.state == "revoked"
    assert OrderCancellationToken.objects.filter(event=event, order_id=order_id, state="valid").count() == 1
    assert len(mail.outbox) == 2


@pytest.mark.django_db
def test_request_order_cancellation_ineligible(cancellation_event: Event):
    event = cancellation_event
    order_id = _make_order(event, datetime.now(UTC), {}, status=PaymentStatus.PENDING)

    with pytest.raises(ValueError):
        RequestOrderCancellation.mutate(None, None, _request_input(event, order_id))

    assert not OrderCancellationToken.objects.filter(event=event, order_id=order_id).exists()
    assert len(mail.outbox) == 0


@pytest.mark.django_db
def test_confirm_order_cancellation(cancellation_event: Event):
    event = cancellation_event
    order_id = _make_order(event, datetime.now(UTC), {}, status=PaymentStatus.PAID)

    RequestOrderCancellation.mutate(None, None, _request_input(event, order_id))
    token = OrderCancellationToken.objects.get(event=event, order_id=order_id, state="valid")

    # wrong code is rejected
    with pytest.raises(OrderCancellationToken.DoesNotExist):
        ConfirmOrderCancellation.mutate(None, None, _confirm_input(event, order_id, "bogus"))

    ConfirmOrderCancellation.mutate(None, None, _confirm_input(event, order_id, token.code))

    token.refresh_from_db()
    assert token.state == "used"
    assert _get_order(event, order_id).status == PaymentStatus.CANCELLED

    # the token cannot be used again
    with pytest.raises(OrderCancellationToken.DoesNotExist):
        ConfirmOrderCancellation.mutate(None, None, _confirm_input(event, order_id, token.code))


@pytest.mark.django_db
def test_confirm_order_cancellation_no_longer_eligible(cancellation_event: Event):
    """
    Eligibility is re-checked at confirmation time. If the order is no longer
    eligible (eg. the cancellation period was changed or the event has started),
    the token is rejected and remains valid (so that nothing happened is clear).
    """
    event = cancellation_event
    order_id = _make_order(event, datetime.now(UTC), {}, status=PaymentStatus.PAID)

    RequestOrderCancellation.mutate(None, None, _request_input(event, order_id))
    token = OrderCancellationToken.objects.get(event=event, order_id=order_id, state="valid")

    meta = TicketsV2EventMeta.objects.get(event=event)
    meta.cancellation_period_days = 0
    meta.save(update_fields=["cancellation_period_days"])

    with pytest.raises(ValueError):
        ConfirmOrderCancellation.mutate(None, None, _confirm_input(event, order_id, token.code))

    token.refresh_from_db()
    assert token.state == "valid"
    assert _get_order(event, order_id).status == PaymentStatus.PAID


@pytest.mark.django_db
def test_receipt_cancellation_link(cancellation_event: Event):
    event = cancellation_event
    product = Product.objects.create(
        event=event,
        title="Test ticket",
        description="",
        price=Decimal("10.00"),
        vat_percentage=Decimal("25.50"),
    )
    order_id = _make_order(
        event,
        datetime.now(UTC),
        {product.id: 1},
        status=PaymentStatus.PENDING,
        total_price=Decimal("10.00"),
    )
    _add_provider_paid_stamp(event, order_id)
    order = _get_order(event, order_id)

    PendingReceipt.event_cache_refreshed_at = None
    receipt = PendingReceipt.from_order(order)
    assert receipt.is_customer_cancellable
    assert f"/orders/{order_id}/cancel" in receipt.body

    # when self-service cancellation is disabled, the receipt has no cancellation link
    meta = TicketsV2EventMeta.objects.get(event=event)
    meta.cancellation_period_days = 0
    meta.save(update_fields=["cancellation_period_days"])

    PendingReceipt.event_cache_refreshed_at = None
    receipt = PendingReceipt.from_order(order)
    assert not receipt.is_customer_cancellable
    assert "/cancel" not in receipt.body


@pytest.mark.django_db
def test_confirm_order_cancellation_expired_token(cancellation_event: Event):
    """
    A confirmation link can only be used for a limited time after it was
    requested, even if the order remains cancellable. A new link can always
    be requested.
    """
    event = cancellation_event
    order_id = _make_order(event, datetime.now(UTC), {}, status=PaymentStatus.PAID)

    RequestOrderCancellation.mutate(None, None, _request_input(event, order_id))
    token = OrderCancellationToken.objects.get(event=event, order_id=order_id, state="valid")
    OrderCancellationToken.objects.filter(pk=token.pk).update(created_at=datetime.now(UTC) - timedelta(hours=25))

    with pytest.raises(ValueError):
        ConfirmOrderCancellation.mutate(None, None, _confirm_input(event, order_id, token.code))

    assert _get_order(event, order_id).status == PaymentStatus.PAID


# The optimized server's event cache is an async-lru (alru_cache) wrapped loader.
# These tests stub the DB loader (_do_load) and drive the cache through Event.get(),
# so they exercise alru_cache's real TTL/single-flight machinery. alru_cache binds to
# the running event loop, so asyncio.run()'s throwaway loop triggers a (harmless)
# AlruCacheLoopResetWarning we silence here.
_ALRU_LOOP_RESET_WARNING = "ignore:alru_cache detected event loop change"


@pytest.mark.filterwarnings(_ALRU_LOOP_RESET_WARNING)
def test_optimized_server_event_cache_single_flight():
    """
    The optimized server serves hundreds of requests concurrently on a single event
    loop. When the event cache is cold or its TTL has expired, only one request should
    load it from the database; the rest must coalesce onto that single load rather than
    each kicking off its own (a cache stampede).
    """
    import asyncio
    from unittest.mock import patch

    from kompassi.tickets_v2.optimized_server.models.event import Event as OptimizedEvent

    async def scenario():
        load_calls = 0

        async def fake_load():
            nonlocal load_calls
            load_calls += 1
            # Yield control to let every other queued request pile up while this one
            # is "hitting the database"; without single-flight they would each load too.
            await asyncio.sleep(0.05)
            return {"tracon": object()}

        OptimizedEvent._load_all.cache_clear()  # type: ignore[attr-defined]  # alru_cache wrapper
        with patch.object(OptimizedEvent, "_do_load", staticmethod(fake_load)):
            results = await asyncio.gather(*(OptimizedEvent.get("tracon") for _ in range(200)))

        return load_calls, results

    load_calls, results = asyncio.run(scenario())

    assert load_calls == 1
    assert all(result is not None for result in results)


@pytest.mark.filterwarnings(_ALRU_LOOP_RESET_WARNING)
def test_optimized_server_event_cache_refresh_survives_waiter_cancellation():
    """
    A request that gives up while waiting for an in-flight cache load (e.g. the client
    disconnected, cancelling the asyncio task) must not abort that load for the requests
    still waiting on it, nor cause a duplicate load. An earlier hand-rolled shared-Future
    approach broke here: cancelling any waiter cancelled the single shared task, failing
    every other in-flight request. This guards that alru_cache does not regress that.
    """
    import asyncio
    from unittest.mock import patch

    from kompassi.tickets_v2.optimized_server.models.event import Event as OptimizedEvent

    async def scenario():
        load_calls = 0

        async def fake_load():
            nonlocal load_calls
            load_calls += 1
            await asyncio.sleep(0.05)
            return {"tracon": object()}

        OptimizedEvent._load_all.cache_clear()  # type: ignore[attr-defined]  # alru_cache wrapper
        with patch.object(OptimizedEvent, "_do_load", staticmethod(fake_load)):
            tasks = [asyncio.ensure_future(OptimizedEvent.get("tracon")) for _ in range(50)]
            # Let the first task start the load while the rest coalesce behind it.
            await asyncio.sleep(0.01)
            # The latter half of the waiters "disconnect" and give up mid-load.
            for task in tasks[25:]:
                task.cancel()
            results = await asyncio.gather(*tasks, return_exceptions=True)

        return load_calls, results

    load_calls, results = asyncio.run(scenario())

    # Exactly one load, despite half the waiters bailing out.
    assert load_calls == 1
    # The waiters that did not cancel still got a valid result.
    survivors = results[:25]
    assert all(not isinstance(result, BaseException) and result is not None for result in survivors)


@pytest.mark.django_db
def test_confirm_order_cancellation_creates_cancellation_receipt(cancellation_event: Event):
    """
    Confirming a customer cancellation must leave a final "order cancelled" receipt
    in the Receipt table, which the receipt worker emails to the customer and the
    admin UI shows. (The confirmation-request email is sent directly and is
    deliberately not a receipt.)
    """
    from kompassi.tickets_v2.models.receipt import Receipt
    from kompassi.tickets_v2.optimized_server.models.enums import ReceiptType

    event = cancellation_event
    # A free (zero-price) order: paid via a NONE-provider stamp, refunded via NONE.
    order_id = _make_order(event, datetime.now(UTC), {}, status=PaymentStatus.NOT_STARTED)
    PaymentStamp(
        event=event,
        order_id=order_id,
        correlation_id=uuid7(),
        provider=PaymentProvider.NONE,
        type=PaymentStampType.PAYMENT_CALLBACK,
        status=PaymentStatus.PAID,
        data={},
    ).save()

    RequestOrderCancellation.mutate(None, None, _request_input(event, order_id))
    token = OrderCancellationToken.objects.get(event=event, order_id=order_id, state="valid")
    ConfirmOrderCancellation.mutate(None, None, _confirm_input(event, order_id, token.code))

    assert _get_order(event, order_id).status == PaymentStatus.CANCELLED

    cancellation_receipts = Receipt.objects.filter(
        event=event,
        order_id=order_id,
        type=ReceiptType.CANCELLED,
    )
    assert cancellation_receipts.count() == 1


@pytest.mark.django_db
def test_auto_cancelled_unpaid_order_creates_no_receipt(cancellation_event: Event):
    """
    The cron that auto-cancels abandoned *unpaid* orders must not create a receipt
    (and thus must not email the customer). Only orders that were actually paid get
    a cancellation receipt. Guards the intent of migration 0007.
    """
    from kompassi.tickets_v2.models.enums import ActorType
    from kompassi.tickets_v2.models.receipt import Receipt
    from kompassi.tickets_v2.optimized_server.models.enums import RefundType

    event = cancellation_event
    order_id = _make_order(event, datetime.now(UTC), {}, status=PaymentStatus.NOT_STARTED)

    _get_order(event, order_id).cancel_and_refund(RefundType.NONE, actor_type=ActorType.SYSTEM)

    assert _get_order(event, order_id).status == PaymentStatus.CANCELLED
    assert not Receipt.objects.filter(event=event, order_id=order_id).exists()


@pytest.mark.django_db
def test_provider_refund_creates_single_refunded_receipt(cancellation_event: Event):
    """
    A provider refund records CREATE_REFUND_SUCCESS synchronously (status
    REFUND_REQUESTED) and a REFUNDED stamp later via Paytrail's async refund
    callback, both sharing one correlation_id. The customer must get exactly one
    REFUNDED receipt, created as soon as the refund is accepted rather than being
    deferred to the callback (which never arrives in dev).
    """
    from kompassi.tickets_v2.models.receipt import Receipt
    from kompassi.tickets_v2.optimized_server.models.enums import ReceiptType

    event = cancellation_event
    order_id = _make_order(
        event,
        datetime.now(UTC),
        {},
        status=PaymentStatus.NOT_STARTED,
        total_price=Decimal("10.00"),
    )
    _add_provider_paid_stamp(event, order_id)
    refund_correlation = uuid7()

    # Provider accepted the refund (recorded synchronously at confirmation time).
    PaymentStamp(
        event=event,
        order_id=order_id,
        correlation_id=refund_correlation,
        provider=PaymentProvider.PAYTRAIL,
        type=PaymentStampType.CREATE_REFUND_SUCCESS,
        status=PaymentStatus.REFUND_REQUESTED,
        data={},
    ).save()

    refunded_receipts = Receipt.objects.filter(event=event, order_id=order_id, type=ReceiptType.REFUNDED)
    assert refunded_receipts.count() == 1

    # The async refund callback (same correlation_id) must not create a second receipt.
    PaymentStamp(
        event=event,
        order_id=order_id,
        correlation_id=refund_correlation,
        provider=PaymentProvider.PAYTRAIL,
        type=PaymentStampType.REFUND_CALLBACK,
        status=PaymentStatus.REFUNDED,
        data={},
    ).save()

    assert refunded_receipts.count() == 1


@pytest.mark.django_db
def test_order_cancellation_token_cleanup(cancellation_event: Event):
    """
    Expired cancellation tokens are swept by the scheduled cleanup. Filtering on
    created_at (not used_at) means even never-clicked valid tokens are removed once
    they are long past their 24h validity; recent tokens are kept.
    """
    from kompassi.core.utils.cleanup import perform_cleanup

    event = cancellation_event
    order_id = _make_order(event, datetime.now(UTC), {}, status=PaymentStatus.PAID)

    recent = OrderCancellationToken.objects.create(event=event, order_id=order_id, language="en")
    old = OrderCancellationToken.objects.create(event=event, order_id=order_id, language="en")
    # auto_now_add prevents setting created_at on create, so backdate it afterwards.
    OrderCancellationToken.objects.filter(pk=old.pk).update(created_at=datetime.now(UTC) - timedelta(days=31))

    perform_cleanup()

    assert OrderCancellationToken.objects.filter(pk=recent.pk).exists()
    assert not OrderCancellationToken.objects.filter(pk=old.pk).exists()


# ---------------------------------------------------------------------------
# Native enum / declaration order guard
# ---------------------------------------------------------------------------


@pytest.mark.django_db
@pytest.mark.parametrize(
    "enum_class,db_type_name",
    [
        (PaymentProvider, "tickets_v2_paymentprovider"),
        (PaymentStampType, "tickets_v2_paymentstamptype"),
        (PaymentStatus, "tickets_v2_paymentstatus"),
        (ReceiptType, "tickets_v2_receipttype"),
        (ReceiptStatus, "tickets_v2_receiptstatus"),
        (ProgramRoleRetentionPolicy, "core_programroleretentionpolicy"),
    ],
)
def test_enum_declaration_order_matches_database(enum_class, db_type_name):
    """
    OrderedEnum derives Python-side comparison (<, <=) from declaration order,
    while the database compares the corresponding native enum type by label
    declaration order. These must agree, or eg. `cached_status < PaymentStatus.PAID`
    would silently disagree between Python and SQL (as used by the payment stamp
    triggers and cancel_unpaid_orders).
    """
    from django.db import connection

    with connection.cursor() as cursor:
        cursor.execute(f"select enum_range(null::{db_type_name})::text[]")
        (db_order,) = cursor.fetchone()

    assert db_order == [member.name for member in enum_class]


# ---------------------------------------------------------------------------
# Paid-after-cancellation
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_payment_after_cancellation_with_quota_available(quota_product):
    """
    A PAID stamp landing on a cancelled order re-reserves its tickets from the
    free pool when there is room: the order becomes PAID (not flagged), holds
    its full complement, and gets exactly one PAID receipt.
    """
    from kompassi.tickets_v2.models.receipt import Receipt
    from kompassi.tickets_v2.optimized_server.models.enums import ReceiptType

    event, product, quota = quota_product
    quota.create_tickets(3)

    order_id = _make_order(
        event,
        datetime.now(UTC),
        {product.id: 1},
        status=PaymentStatus.CANCELLED,
        total_price=Decimal("10.00"),
    )
    _add_stamp(event, order_id, status=PaymentStatus.PAID)

    order = _get_order(event, order_id)
    assert order.status == PaymentStatus.PAID
    assert order.tickets.count() == 1
    assert Receipt.objects.filter(event=event, order_id=order_id, type=ReceiptType.PAID).count() == 1


@pytest.mark.django_db
def test_ordinary_payment_creates_paid_receipt(quota_product):
    """
    The common path, and the one trigger_90_create_receipt's new "is the order actually
    PAID?" guard touches: a PAID stamp on a PENDING order must still produce exactly one
    PAID receipt. The guard reads cached_status as trigger_00_update_order just left it,
    so this also pins the dependency on trigger name ordering (00 before 90).
    """
    from kompassi.tickets_v2.models.receipt import Receipt

    event, product, quota = quota_product
    quota.create_tickets(1)

    order_id = _make_order(
        event,
        datetime.now(UTC),
        {product.id: 1},
        status=PaymentStatus.PENDING,
        total_price=Decimal("10.00"),
    )
    # Simulate the reservation create_order.sql would have made.
    quota.tickets.update(order_id=order_id)

    _add_stamp(event, order_id, status=PaymentStatus.PAID)

    order = _get_order(event, order_id)
    assert order.status == PaymentStatus.PAID
    assert Receipt.objects.filter(event=event, order_id=order_id, type=ReceiptType.PAID).count() == 1


@pytest.mark.django_db
def test_payment_after_cancellation_with_quota_exhausted(quota_product):
    """
    A PAID stamp landing on a cancelled order with nothing left in the free
    pool flags it PAID_AFTER_CANCELLATION rather than PAID: it holds no
    tickets, and — the direct regression test for the e-ticket leak this plan
    fixes — no receipt is created, so no e-ticket PDF can be emailed for it.
    """
    from kompassi.tickets_v2.models.receipt import Receipt

    event, product, _quota = quota_product
    # no tickets created: the quota is exhausted

    order_id = _make_order(
        event,
        datetime.now(UTC),
        {product.id: 1},
        status=PaymentStatus.CANCELLED,
        total_price=Decimal("10.00"),
    )
    _add_stamp(event, order_id, status=PaymentStatus.PAID)

    order = _get_order(event, order_id)
    assert order.status == PaymentStatus.PAID_AFTER_CANCELLATION
    assert order.tickets.count() == 0
    assert not Receipt.objects.filter(event=event, order_id=order_id).exists()


@pytest.mark.django_db
def test_payment_after_cancellation_redirect_and_callback_idempotent(quota_product):
    """
    A Paytrail redirect and its later callback both record a PAID stamp for
    the same payment (sharing one correlation_id). The second must not
    double-reserve tickets or create a second receipt.
    """
    from kompassi.tickets_v2.models.receipt import Receipt

    event, product, quota = quota_product
    quota.create_tickets(1)

    order_id = _make_order(
        event,
        datetime.now(UTC),
        {product.id: 1},
        status=PaymentStatus.CANCELLED,
        total_price=Decimal("10.00"),
    )

    shared_correlation_id = uuid7()
    _add_stamp(
        event,
        order_id,
        status=PaymentStatus.PAID,
        type=PaymentStampType.PAYMENT_REDIRECT,
        correlation_id=shared_correlation_id,
    )
    _add_stamp(
        event,
        order_id,
        status=PaymentStatus.PAID,
        type=PaymentStampType.PAYMENT_CALLBACK,
        correlation_id=shared_correlation_id,
    )

    order = _get_order(event, order_id)
    assert order.status == PaymentStatus.PAID
    assert order.tickets.count() == 1
    assert Receipt.objects.filter(event=event, order_id=order_id).count() == 1


@pytest.mark.django_db
def test_fulfil_flagged_order_grows_quota(quota_product):
    """
    Order.fulfil() on a flagged order mints exactly the shortfall into the
    quota, reaches PAID, gets its receipt, and leaves tickets_v2_fsck happy.
    """
    from kompassi.tickets_v2.management.commands.tickets_v2_fsck import Command as FsckCommand
    from kompassi.tickets_v2.models.quota import QuotaCounters
    from kompassi.tickets_v2.models.receipt import Receipt
    from kompassi.tickets_v2.optimized_server.models.enums import ReceiptType

    event, product, quota = quota_product
    # no tickets: quota exhausted, so the payment below flags the order
    order_id = _make_order(
        event,
        datetime.now(UTC),
        {product.id: 2},
        status=PaymentStatus.CANCELLED,
        total_price=Decimal("20.00"),
    )
    _add_stamp(event, order_id, status=PaymentStatus.PAID)
    order = _get_order(event, order_id)
    assert order.status == PaymentStatus.PAID_AFTER_CANCELLATION

    order.fulfil(from_status=PaymentStatus.PAID_AFTER_CANCELLATION)

    order = _get_order(event, order_id)
    assert order.status == PaymentStatus.PAID
    assert order.tickets.count() == 2
    assert Receipt.objects.filter(event=event, order_id=order_id, type=ReceiptType.PAID).count() == 1

    counters = QuotaCounters.get_for_event(event.id, None)[quota.id]
    assert counters.count_total == 2

    assert not FsckCommand.check_event(event)


@pytest.mark.django_db
def test_fulfil_pending_order_no_quota_growth(quota_product):
    """
    Order.fulfil() on a PENDING order (today's mark-as-paid) must not mint
    anything: the order already holds its ticket, reserved at creation time.
    """
    from kompassi.tickets_v2.models.quota import QuotaCounters

    event, product, quota = quota_product
    quota.create_tickets(1)
    quota.tickets.update(order_id=None)

    order_id = _make_order(
        event,
        datetime.now(UTC),
        {product.id: 1},
        status=PaymentStatus.PENDING,
        total_price=Decimal("10.00"),
    )
    # Simulate the reservation create_order.sql would have made.
    quota.tickets.update(order_id=order_id)

    counters_before = QuotaCounters.get_for_event(event.id, None)[quota.id].count_total

    order = _get_order(event, order_id)
    order.fulfil(from_status=PaymentStatus.PENDING)

    order = _get_order(event, order_id)
    assert order.status == PaymentStatus.PAID
    assert order.tickets.count() == 1

    counters_after = QuotaCounters.get_for_event(event.id, None)[quota.id].count_total
    assert counters_after == counters_before


@pytest.mark.django_db
def test_fulfil_stale_from_status_raises(quota_product):
    """
    Order.fulfil() with a stale fromPaymentStatus must raise OrderStateChanged
    and touch nothing: not the order, not its stamps, not the quota.
    """
    from kompassi.tickets_v2.models.order import OrderStateChanged
    from kompassi.tickets_v2.models.quota import QuotaCounters

    event, product, quota = quota_product
    order_id = _make_order(
        event,
        datetime.now(UTC),
        {product.id: 1},
        status=PaymentStatus.PAID_AFTER_CANCELLATION,
        total_price=Decimal("10.00"),
    )
    order = _get_order(event, order_id)
    counters_before = QuotaCounters.get_for_event(event.id, None).get(quota.id, QuotaCounters.ALL_ZERO).count_total

    with pytest.raises(OrderStateChanged):
        order.fulfil(from_status=PaymentStatus.PENDING)

    order.refresh_from_db()
    assert order.status == PaymentStatus.PAID_AFTER_CANCELLATION
    assert not order.payment_stamps.exists()
    counters_after = QuotaCounters.get_for_event(event.id, None).get(quota.id, QuotaCounters.ALL_ZERO).count_total
    assert counters_after == counters_before


@pytest.mark.django_db
def test_cancel_and_refund_stale_from_status_raises(cancellation_event):
    """
    cancel_and_refund() with a stale fromPaymentStatus must raise
    OrderStateChanged and leave the order untouched, same as Order.fulfil().
    """
    from kompassi.tickets_v2.models.order import OrderStateChanged
    from kompassi.tickets_v2.optimized_server.models.enums import RefundType

    event = cancellation_event
    order_id = _make_order(event, datetime.now(UTC), {}, status=PaymentStatus.PAID)
    order = _get_order(event, order_id)

    with pytest.raises(OrderStateChanged):
        order.cancel_and_refund(RefundType.NONE, from_status=PaymentStatus.PENDING)

    order.refresh_from_db()
    assert order.status == PaymentStatus.PAID
    assert not order.payment_stamps.exists()


@pytest.mark.django_db
def test_retry_paid_after_cancellation_picks_up_freed_tickets(quota_product):
    """
    The frequent-cron retry fulfils a flagged order for free as soon as
    tickets free up, without ever growing the quota; until then it leaves no
    partial reservation and no extra payment stamp behind.
    """
    event, product, quota = quota_product
    order_id = _make_order(
        event,
        datetime.now(UTC),
        {product.id: 1},
        status=PaymentStatus.CANCELLED,
        total_price=Decimal("10.00"),
    )
    _add_stamp(event, order_id, status=PaymentStatus.PAID)
    order = _get_order(event, order_id)
    assert order.status == PaymentStatus.PAID_AFTER_CANCELLATION
    stamps_before = order.payment_stamps.count()

    # Nothing free yet: retry must be a no-op.
    Order.retry_paid_after_cancellation()

    order.refresh_from_db()
    assert order.status == PaymentStatus.PAID_AFTER_CANCELLATION
    assert order.payment_stamps.count() == stamps_before
    assert order.tickets.count() == 0

    # A ticket frees up (eg. another unpaid order was cancelled).
    quota.create_tickets(1)

    Order.retry_paid_after_cancellation()

    order.refresh_from_db()
    assert order.status == PaymentStatus.PAID
    assert order.tickets.count() == 1

    # The stamp the retry added is a fulfilment, not a forged provider callback, and it
    # is logged. (The only PAYMENT_CALLBACK is the simulated Paytrail one from setup.)
    from kompassi.event_log_v2.models.entry import Entry

    assert order.payment_stamps.count() == stamps_before + 1
    assert order.payment_stamps.filter(type=PaymentStampType.MANUAL_FULFILMENT).count() == 1
    assert (
        Entry.objects.filter(
            entry_type="tickets_v2.order.fulfilled",
            other_fields__event=event.slug,
        ).count()
        == 1
    )


@pytest.mark.django_db
def test_cancel_without_refund_refuses_flagged_order(quota_product):
    """
    trigger_00_update_order will not ratchet a CANCELLED stamp onto a
    PAID_AFTER_CANCELLATION order (CANCELLED sorts below it), so cancel_and_refund
    must refuse rather than release tickets and invalidate codes for an order that
    would stay flagged — and that the cron would then happily re-fulfil.
    """
    from kompassi.tickets_v2.optimized_server.models.enums import RefundType

    event, product, _quota = quota_product
    order_id = _make_order(
        event,
        datetime.now(UTC),
        {product.id: 1},
        status=PaymentStatus.CANCELLED,
        total_price=Decimal("10.00"),
    )
    _add_stamp(event, order_id, status=PaymentStatus.PAID)
    order = _get_order(event, order_id)
    assert order.status == PaymentStatus.PAID_AFTER_CANCELLATION
    stamps_before = order.payment_stamps.count()

    with pytest.raises(ValueError, match="PAID_AFTER_CANCELLATION"):
        order.cancel_and_refund(RefundType.NONE, from_status=PaymentStatus.PAID_AFTER_CANCELLATION)

    order.refresh_from_db()
    assert order.status == PaymentStatus.PAID_AFTER_CANCELLATION
    assert order.payment_stamps.count() == stamps_before


@pytest.mark.django_db
def test_fulfil_raises_when_tickets_cannot_be_secured(quota_product, monkeypatch):
    """
    If the order still cannot be covered after minting, fulfil() must roll everything
    back and raise rather than stamp the order PAID and report success — the order
    would otherwise stay flagged with no receipt while the admin saw a green result.
    """
    from kompassi.tickets_v2.models.order import TicketsUnavailable
    from kompassi.tickets_v2.models.quota import Quota as QuotaModel
    from kompassi.tickets_v2.models.quota import QuotaCounters

    event, product, quota = quota_product
    order_id = _make_order(
        event,
        datetime.now(UTC),
        {product.id: 1},
        status=PaymentStatus.CANCELLED,
        total_price=Decimal("10.00"),
    )
    _add_stamp(event, order_id, status=PaymentStatus.PAID)
    order = _get_order(event, order_id)
    assert order.status == PaymentStatus.PAID_AFTER_CANCELLATION
    stamps_before = order.payment_stamps.count()
    counters_before = QuotaCounters.get_for_event(event.id, None).get(quota.id, QuotaCounters.ALL_ZERO).count_total

    # Minting silently does nothing, so the second _ensure_tickets() still finds a shortfall.
    monkeypatch.setattr(QuotaModel, "create_tickets", lambda self, num_tickets: None)

    with pytest.raises(TicketsUnavailable):
        order.fulfil(from_status=PaymentStatus.PAID_AFTER_CANCELLATION)

    order.refresh_from_db()
    assert order.status == PaymentStatus.PAID_AFTER_CANCELLATION
    assert order.payment_stamps.count() == stamps_before
    assert order.tickets.count() == 0
    counters_after = QuotaCounters.get_for_event(event.id, None).get(quota.id, QuotaCounters.ALL_ZERO).count_total
    assert counters_after == counters_before


@pytest.mark.django_db
def test_fulfil_refuses_non_fulfillable_status(cancellation_event):
    """
    The mutation checks is_fulfillable on an unlocked read taken before the lock, so
    fulfil() must re-check under the lock: otherwise a caller naming a status the order
    only reaches mid-request (eg. racing a refund) gets tickets minted for it.
    """
    event = cancellation_event
    order_id = _make_order(event, datetime.now(UTC), {}, status=PaymentStatus.REFUNDED)
    order = _get_order(event, order_id)

    with pytest.raises(ValueError, match="cannot be fulfilled"):
        order.fulfil(from_status=PaymentStatus.REFUNDED)

    order.refresh_from_db()
    assert order.status == PaymentStatus.REFUNDED
    assert not order.payment_stamps.exists()


@pytest.mark.django_db
def test_provider_refund_of_flagged_order_reaches_refund_requested(quota_product):
    """
    Guards that PAID_AFTER_CANCELLATION was declared before REFUND_REQUESTED:
    trigger_00_update_order only ratchets forward, so if the ordering were
    wrong a REFUND_REQUESTED stamp landing on a PAID_AFTER_CANCELLATION order
    would be silently ignored instead of advancing the order.
    """
    event, product, _quota = quota_product
    order_id = _make_order(
        event,
        datetime.now(UTC),
        {product.id: 1},
        status=PaymentStatus.CANCELLED,
        total_price=Decimal("10.00"),
    )
    _add_stamp(event, order_id, status=PaymentStatus.PAID)
    order = _get_order(event, order_id)
    assert order.status == PaymentStatus.PAID_AFTER_CANCELLATION

    _add_stamp(event, order_id, status=PaymentStatus.REFUND_REQUESTED, type=PaymentStampType.CREATE_REFUND_REQUEST)

    order.refresh_from_db()
    assert order.status == PaymentStatus.REFUND_REQUESTED


@pytest.mark.django_db
def test_fulfil_writes_exactly_one_event_log_entry(cancellation_event):
    """
    Regression test for the double-logged mark-as-paid event: fulfilling an
    order must write exactly one event log entry, not two.
    """
    from kompassi.event_log_v2.models.entry import Entry

    event = cancellation_event
    order_id = _make_order(event, datetime.now(UTC), {}, status=PaymentStatus.PENDING)
    order = _get_order(event, order_id)

    order.fulfil(from_status=PaymentStatus.PENDING)

    assert (
        Entry.objects.filter(
            entry_type="tickets_v2.order.fulfilled",
            other_fields__event=event.slug,
        ).count()
        == 1
    )


# ---------------------------------------------------------------------------
# Configurable unpaid-order cancellation window
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_cancel_unpaid_orders_honours_per_event_delay(cancellation_event):
    """
    unpaid_order_cancellation_delay_minutes gives each event its own precise
    cancellation window.
    """
    event = cancellation_event
    meta = TicketsV2EventMeta.objects.get(event=event)
    meta.unpaid_order_cancellation_delay_minutes = 30
    meta.save(update_fields=["unpaid_order_cancellation_delay_minutes"])

    now = datetime.now(UTC)
    old_order_id = _make_order(event, now - timedelta(minutes=31), {}, status=PaymentStatus.PENDING)
    fresh_order_id = _make_order(event, now - timedelta(minutes=10), {}, status=PaymentStatus.PENDING)

    Order.cancel_unpaid_orders(now=now)

    assert _get_order(event, old_order_id).status == PaymentStatus.CANCELLED
    assert _get_order(event, fresh_order_id).status == PaymentStatus.PENDING


def test_get_payment_deadline_disabled_by_default():
    from kompassi.tickets_v2.optimized_server.utils.cancellation import get_payment_deadline

    now = datetime.now(UTC)
    assert get_payment_deadline(now, 0) is None


def test_get_payment_deadline_computed_from_minutes():
    from kompassi.tickets_v2.optimized_server.utils.cancellation import get_payment_deadline

    now = datetime.now(UTC)
    assert get_payment_deadline(now, 15) == now + timedelta(minutes=15)


@pytest.mark.django_db
def test_cancel_unpaid_orders_skips_when_delay_zero(cancellation_event):
    """
    unpaid_order_cancellation_delay_minutes = 0 means automatic cancellation is
    disabled for the event: no unpaid order is ever swept, however old.
    """
    event = cancellation_event
    meta = TicketsV2EventMeta.objects.get(event=event)
    meta.unpaid_order_cancellation_delay_minutes = 0
    meta.save(update_fields=["unpaid_order_cancellation_delay_minutes"])

    now = datetime.now(UTC)
    ancient_order_id = _make_order(event, now - timedelta(days=90), {}, status=PaymentStatus.PENDING)

    Order.cancel_unpaid_orders(now=now)

    assert _get_order(event, ancient_order_id).status == PaymentStatus.PENDING


@pytest.mark.django_db
def test_cancel_unpaid_orders_default_delay_is_84_hours(cancellation_event):
    """
    Events that never touch the setting get the 84 h default, applied as a precise
    window rather than the old "before midnight three days ago" sweep.
    """
    event = cancellation_event
    meta = TicketsV2EventMeta.objects.get(event=event)
    assert meta.unpaid_order_cancellation_delay_minutes == DEFAULT_UNPAID_ORDER_CANCELLATION_DELAY_MINUTES

    now = datetime.now(UTC)
    old_order_id = _make_order(event, now - timedelta(hours=85), {}, status=PaymentStatus.PENDING)
    fresh_order_id = _make_order(event, now - timedelta(hours=83), {}, status=PaymentStatus.PENDING)

    Order.cancel_unpaid_orders(now=now)

    assert _get_order(event, old_order_id).status == PaymentStatus.CANCELLED
    assert _get_order(event, fresh_order_id).status == PaymentStatus.PENDING


# ---------------------------------------------------------------------------
# GraphQL surface of the paid-after-cancellation flow
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_event_meta_provider_serialises(cancellation_event: Event):
    """
    provider is declared with graphene.Enum.from_enum rather than left to Meta.fields:
    graphene-django would build its own enum from the field's choices, and serialising
    a PaymentProvider member against that enum's value lookup raises (members of two
    distinct Enum classes hash alike but never compare equal).
    """
    from kompassi.graphql_api.schema import schema

    result = schema.execute(
        """
          query TicketsProvider($eventSlug: String!) {
            event(slug: $eventSlug) {
              tickets {
                provider
                unpaidOrderCancellationDelayMinutes
              }
            }
          }
        """,
        None,
        SimpleNamespace(context=SimpleNamespace(user=None)),
        variable_values=dict(eventSlug=cancellation_event.slug),
    )

    assert not result.errors
    assert result.data is not None
    tickets = result.data["event"]["tickets"]
    assert tickets["provider"] == PaymentProvider.NONE.name
    assert tickets["unpaidOrderCancellationDelayMinutes"] == DEFAULT_UNPAID_ORDER_CANCELLATION_DELAY_MINUTES


def test_order_errors_carry_machine_readable_codes():
    """
    The admin UI branches on extensions.code. graphql-core copies extensions from a
    resolver's GraphQLError onto the error it wraps it in, and graphene-django
    serialises them via GraphQLError.formatted, so the code reaches the client.

    The message is asserted too: it is both what the UI shows when it does not
    recognise the code, and the substring the UI falls back on matching.
    """
    from graphql import GraphQLError

    from kompassi.tickets_v2.graphql.errors import (
        ORDER_STATE_CHANGED,
        TICKETS_UNAVAILABLE,
        order_errors_as_graphql_errors,
    )
    from kompassi.tickets_v2.models.order import OrderStateChanged, TicketsUnavailable

    with pytest.raises(GraphQLError) as exc_info, order_errors_as_graphql_errors():
        raise OrderStateChanged(PaymentStatus.PAID)

    assert exc_info.value.extensions == {"code": ORDER_STATE_CHANGED}
    assert "no longer in the expected status" in exc_info.value.message

    with pytest.raises(GraphQLError) as exc_info, order_errors_as_graphql_errors():
        raise TicketsUnavailable(PaymentStatus.PAID_AFTER_CANCELLATION)

    assert exc_info.value.extensions == {"code": TICKETS_UNAVAILABLE}


# ---------------------------------------------------------------------------
# Reporting: flagged orders are paid for but hold no tickets
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_flagged_orders_counted_separately(quota_product):
    """
    A flagged order's units belong in neither count_paid nor count_reserved (it holds no
    tickets, so it must not affect availability arithmetic) but must not vanish either.
    """
    from kompassi.tickets_v2.models.product import ProductCounters

    event, product, _quota = quota_product
    order_id = _make_order(
        event,
        datetime.now(UTC),
        {product.id: 2},
        status=PaymentStatus.CANCELLED,
        total_price=Decimal("20.00"),
    )
    _add_stamp(event, order_id, status=PaymentStatus.PAID)
    assert _get_order(event, order_id).status == PaymentStatus.PAID_AFTER_CANCELLATION

    counters = ProductCounters.get_for_event(event.id, None)[product.id]
    assert counters.count_flagged == 2
    assert counters.count_paid == 0
    assert counters.count_reserved == 0
    assert counters.count_ever_reserved == 2


@pytest.mark.django_db
def test_receipt_type_refused_for_flagged_order(quota_product):
    """
    PAID_AFTER_CANCELLATION sorts above PAID but is owed no receipt: a receipt here
    would email an e-ticket PDF for an order that owns nothing. to_receipt_type() is
    the single authority on that, so PendingReceipt.from_order must go through it.
    """
    event, product, _quota = quota_product
    order_id = _make_order(
        event,
        datetime.now(UTC),
        {product.id: 1},
        status=PaymentStatus.CANCELLED,
        total_price=Decimal("10.00"),
    )
    _add_stamp(event, order_id, status=PaymentStatus.PAID)
    order = _get_order(event, order_id)
    assert order.status == PaymentStatus.PAID_AFTER_CANCELLATION

    with pytest.raises(ValueError, match="paid after cancellation"):
        PendingReceipt.from_order(order)


# ---------------------------------------------------------------------------
# Product data validation on order creation (#841)
# ---------------------------------------------------------------------------


def _dummy_customer() -> Customer:
    return Customer(first_name="John", last_name="Doe", email="john.doe@example.com")


def _make_validation_product(event: Event, quota: Quota | None = None, **kwargs) -> Product:
    product = Product.objects.create(
        event=event,
        title="Test product",
        description="",
        price=Decimal("10.00"),
        vat_percentage=Decimal("25.50"),
        **kwargs,
    )
    if quota is not None:
        product.quotas.add(quota)
    return product


@pytest.fixture
def validation_event(cancellation_event: Event):
    """
    A quota with one free ticket, so create_order() (admin path) can be exercised
    end to end: past validation and through to a successful ticket reservation.
    """
    event = cancellation_event
    quota = Quota.objects.create(event=event, name="Validation quota")
    Ticket.objects.create(event=event, quota=quota)
    return event, quota


@pytest.mark.django_db
def test_create_order_admin_rejects_foreign_event_product(validation_event):
    event, _quota = validation_event
    other_event, _ = Event.get_or_create_dummy(name="Other event #841 foreign")
    foreign_product = _make_validation_product(other_event)

    with pytest.raises(InvalidProducts):
        create_order(event, _dummy_customer(), {foreign_product.id: 1})

    assert not Order.objects.filter(event=event).exists()


@pytest.mark.django_db
def test_create_order_admin_rejects_mixed_foreign_and_own_products(validation_event):
    event, quota = validation_event
    own_product = _make_validation_product(event, quota)
    other_event, _ = Event.get_or_create_dummy(name="Other event #841 mixed")
    foreign_product = _make_validation_product(other_event)

    with pytest.raises(InvalidProducts):
        create_order(event, _dummy_customer(), {own_product.id: 1, foreign_product.id: 1})

    assert not Order.objects.filter(event=event).exists()


@pytest.mark.django_db
def test_create_order_admin_rejects_superseded_product(validation_event):
    event, quota = validation_event
    old_product = _make_validation_product(event, quota)
    new_product = _make_validation_product(event, quota)
    old_product.superseded_by = new_product
    old_product.save(update_fields=["superseded_by"])

    with pytest.raises(InvalidProducts):
        create_order(event, _dummy_customer(), {old_product.id: 1})

    assert not Order.objects.filter(event=event).exists()


@pytest.mark.django_db
def test_create_order_admin_ignores_availability_window(validation_event):
    """
    Per the module docstring of kompassi.tickets_v2.utils.create_order, the admin
    path intentionally does not enforce the availability window, so a product with
    no sale window configured must still be orderable here.
    """
    event, quota = validation_event
    product = _make_validation_product(event, quota, available_from=None, available_until=None)

    order = create_order(event, _dummy_customer(), {product.id: 1})

    assert Order.objects.filter(event=event, id=order.id).exists()


@pytest.mark.django_db
def test_create_order_admin_rejects_product_with_no_quota_links(validation_event):
    """
    A product that belongs to the event and is not superseded, but has no quotas
    linked to it, must be rejected rather than crashing with the KeyError that
    get_expected_tickets_for_products used to propagate. create_order() only
    documents that it must run inside a transaction (as its real caller,
    CreateOrder.mutate, does via @transaction.atomic) rather than wrapping itself,
    so the test must reproduce that same wrapping to see the insert rolled back.
    """
    from django.db import transaction

    event, _quota = validation_event
    product = _make_validation_product(event, quota=None)

    with pytest.raises(InvalidProducts), transaction.atomic():
        create_order(event, _dummy_customer(), {product.id: 1})

    assert not Order.objects.filter(event=event).exists()


@pytest.mark.django_db
def test_create_order_admin_rejects_all_zero_quantities(validation_event):
    event, quota = validation_event
    product = _make_validation_product(event, quota)

    with pytest.raises(InvalidProducts):
        create_order(event, _dummy_customer(), {product.id: 0})

    assert not Order.objects.filter(event=event).exists()


@pytest.mark.django_db
def test_create_order_admin_happy_path_unaffected(validation_event):
    event, quota = validation_event
    product = _make_validation_product(event, quota)

    order = create_order(event, _dummy_customer(), {product.id: 1})

    assert Order.objects.filter(event=event, id=order.id).exists()


@pytest.mark.django_db
def test_create_order_admin_not_enough_tickets_unaffected(validation_event):
    """
    A product with quota links but no free tickets must still surface as
    NotEnoughTickets, not get swallowed by the new InvalidProducts handling.
    """
    event, _quota = validation_event
    exhausted_quota = Quota.objects.create(event=event, name="Exhausted quota")
    product = _make_validation_product(event, exhausted_quota)

    with pytest.raises(OptimizedNotEnoughTickets):
        create_order(event, _dummy_customer(), {product.id: 1})


def test_check_products_rejects_unknown_product():
    with pytest.raises(InvalidProducts):
        _check_products({1: 1}, {}, enforce_availability=True, now=datetime.now(UTC))


def test_check_products_rejects_superseded_product():
    rows = {1: ProductValidationRow(superseded_by_id=2, available_from=None, available_until=None)}

    with pytest.raises(InvalidProducts):
        _check_products({1: 1}, rows, enforce_availability=True, now=datetime.now(UTC))


def test_check_products_rejects_all_zero_quantities():
    now = datetime.now(UTC)
    rows = {
        1: ProductValidationRow(superseded_by_id=None, available_from=now - timedelta(days=1), available_until=None)
    }

    with pytest.raises(InvalidProducts):
        _check_products({1: 0}, rows, enforce_availability=True, now=now)


def test_check_products_public_policy_enforces_availability_window():
    now = datetime.now(UTC)

    not_yet_on_sale = {
        1: ProductValidationRow(superseded_by_id=None, available_from=now + timedelta(days=1), available_until=None)
    }
    with pytest.raises(InvalidProducts):
        _check_products({1: 1}, not_yet_on_sale, enforce_availability=True, now=now)

    no_longer_on_sale = {
        1: ProductValidationRow(
            superseded_by_id=None, available_from=now - timedelta(days=2), available_until=now - timedelta(days=1)
        )
    }
    with pytest.raises(InvalidProducts):
        _check_products({1: 1}, no_longer_on_sale, enforce_availability=True, now=now)

    on_sale_open_ended = {
        1: ProductValidationRow(superseded_by_id=None, available_from=now - timedelta(days=1), available_until=None)
    }
    _check_products({1: 1}, on_sale_open_ended, enforce_availability=True, now=now)  # must not raise


def test_check_products_admin_policy_ignores_availability_window():
    now = datetime.now(UTC)
    never_on_sale = {1: ProductValidationRow(superseded_by_id=None, available_from=None, available_until=None)}

    _check_products({1: 1}, never_on_sale, enforce_availability=False, now=now)  # must not raise


# ---------------------------------------------------------------------------
# Receipt delivery through the task queue
# ---------------------------------------------------------------------------


@pytest.mark.django_db
@override_settings(TASKS={"default": {"BACKEND": "kompassi.task_queue.backend.PostgresTaskBackend"}})
def test_paid_order_receipt_is_sent_via_task_queue(cancellation_event: Event):
    """
    A provider PAID stamp makes the database triggers request a receipt, and the
    receipt request in turn enqueues a send_receipt task for the generic worker.
    """
    from kompassi.task_queue.models import QueuedTask
    from kompassi.task_queue.worker import Worker
    from kompassi.tickets_v2.models.receipt import Receipt

    event = cancellation_event
    order_id = _make_order(event, datetime.now(UTC), {}, status=PaymentStatus.PENDING, total_price=Decimal(10))

    _add_provider_paid_stamp(event, order_id)

    receipt = Receipt.objects.get(event=event, order_id=order_id)
    assert receipt.status == ReceiptStatus.REQUESTED
    queued_task = QueuedTask.objects.get(func_path="kompassi.tickets_v2.tasks.send_receipt")
    assert queued_task.args == [event.id, str(receipt.id)]
    assert queued_task.max_attempts == 3

    PendingReceipt.event_cache_refreshed_at = None
    Worker().run_until_empty()

    receipt.refresh_from_db()
    assert receipt.status == ReceiptStatus.SUCCESS
    queued_task.refresh_from_db()
    assert queued_task.status == "SUCCESSFUL"
    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == ["Test Customer <test@example.com>"]
    assert "Order confirmation" in mail.outbox[0].subject


@pytest.mark.django_db
@override_settings(TASKS={"default": {"BACKEND": "kompassi.task_queue.backend.PostgresTaskBackend"}})
def test_receipt_is_marked_failed_when_its_task_lease_expires(cancellation_event: Event):
    """
    A worker that dies mid-send leaves the receipt PROCESSING and the task RUNNING.
    Once the task's final attempt is written off by lease expiry, the receipt must
    not stay PROCESSING forever.
    """
    from kompassi.task_queue.models import QueuedTask
    from kompassi.task_queue.worker import Worker
    from kompassi.tickets_v2.models.receipt import Receipt

    event = cancellation_event
    order_id = _make_order(event, datetime.now(UTC), {}, status=PaymentStatus.PENDING, total_price=Decimal(10))
    _add_provider_paid_stamp(event, order_id)
    receipt = Receipt.objects.get(event=event, order_id=order_id)
    Receipt.objects.filter(id=receipt.id).update(status=ReceiptStatus.PROCESSING)
    QueuedTask.objects.filter(func_path="kompassi.tickets_v2.tasks.send_receipt").update(
        status="RUNNING",
        attempts=3,
        lease_expires_at=timezone.now() - timedelta(minutes=1),
    )

    Worker().reclaim_stale()

    receipt.refresh_from_db()
    assert receipt.status == ReceiptStatus.FAILURE
    assert len(mail.outbox) == 0


@pytest.mark.django_db
@override_settings(TASKS={"default": {"BACKEND": "kompassi.task_queue.backend.PostgresTaskBackend"}})
def test_receipt_is_marked_failed_after_last_attempt(cancellation_event: Event, monkeypatch: pytest.MonkeyPatch):
    from kompassi.task_queue.models import QueuedTask
    from kompassi.task_queue.worker import Worker
    from kompassi.tickets_v2.models.receipt import Receipt

    event = cancellation_event
    order_id = _make_order(event, datetime.now(UTC), {}, status=PaymentStatus.PENDING, total_price=Decimal(10))
    _add_provider_paid_stamp(event, order_id)
    receipt = Receipt.objects.get(event=event, order_id=order_id)
    monkeypatch.setattr(PendingReceipt, "send_receipt", lambda self: (_ for _ in ()).throw(RuntimeError("smtp down")))

    Worker().run_until_empty()
    receipt.refresh_from_db()
    assert receipt.status == ReceiptStatus.PROCESSING

    # Postgres now() is frozen for the duration of the test transaction, so retries
    # must be moved clearly into the past to become due.
    for _ in range(2):
        QueuedTask.objects.update(run_after=timezone.now() - timedelta(minutes=1))
        Worker().run_until_empty()

    receipt.refresh_from_db()
    assert receipt.status == ReceiptStatus.FAILURE
    assert QueuedTask.objects.get().status == "FAILED"


# --- UpdatePaytrailSecret ---------------------------------------------------------------------------

PAYTRAIL_SECRET_MUTATION = """
  mutation UpdatePaytrailSecret($input: UpdatePaytrailSecretInput!) {
    updatePaytrailSecret(input: $input) {
      paymentSettings {
        organizationName
        isSecretSet
      }
    }
  }
"""

PAYMENT_SETTINGS_QUERY = """
  query PaymentSettings($eventSlug: String!) {
    event(slug: $eventSlug) {
      tickets {
        paymentSettings {
          organizationName
          isSecretSet
        }
      }
    }
  }
"""

NEW_PAYTRAIL_SECRET = "n3w-s3cret-value-not-in-any-log"
OLD_PAYTRAIL_SECRET = "0ld-s3cret"
CHECK_CREDENTIALS_PATH = "kompassi.tickets_v2.graphql.mutations.update_paytrail_secret.check_paytrail_credentials"


def _paytrail_graphql_request(user):
    from django.contrib.auth.models import AnonymousUser
    from django.test import RequestFactory

    request = RequestFactory().post("/graphql")
    request.user = user if user is not None else AnonymousUser()
    return request


def _make_tickets_event(slug: str, organization):
    from kompassi.core.models.venue import Venue
    from kompassi.event_log_v2.models.entry import Entry

    venue, _ = Venue.get_or_create_dummy()
    event = Event.objects.create(
        name=f"Paytrail secret test event {slug}",
        slug=slug,
        organization=organization,
        venue=venue,
        start_time=timezone.now(),
        end_time=timezone.now() + timedelta(days=1),
    )
    (admin_group,) = TicketsV2EventMeta.get_or_create_groups(event, ["admins"])
    meta = TicketsV2EventMeta.objects.create(event=event, admin_group=admin_group)
    meta.ensure_partitions()
    Entry.ensure_partitions()
    return event, meta


def _make_ticket_admin(meta: TicketsV2EventMeta, event: Event, username: str):
    from django.contrib.auth import get_user_model

    from kompassi.access.models.cbac_entry import CBACEntry

    user = get_user_model().objects.create_user(username=username, password="x")
    meta.admin_group.user_set.add(user)
    CBACEntry.ensure_admin_group_privileges_for_event(event)
    return user


@pytest.fixture
def paytrail_secret_setup(db):
    """
    Organisation Y with one event, a user who is a tickets admin of it, and organisation Z
    (also with a payments row and an event and an admin) to try crossing the tenant boundary.
    """
    from kompassi.core.models.organization import Organization
    from kompassi.payments.models import PaymentsOrganizationMeta

    org_y, _ = Organization.get_or_create_dummy()
    org_z = Organization.objects.create(slug="other-org", name="Other organization")

    pom_y, _ = PaymentsOrganizationMeta.objects.update_or_create(
        organization=org_y,
        defaults=dict(checkout_merchant="123456", checkout_password=OLD_PAYTRAIL_SECRET),
    )
    pom_z, _ = PaymentsOrganizationMeta.objects.update_or_create(
        organization=org_z,
        defaults=dict(checkout_merchant="654321", checkout_password=OLD_PAYTRAIL_SECRET),
    )

    event_y, meta_y = _make_tickets_event("paytrail-secret-y", org_y)
    event_z, meta_z = _make_tickets_event("paytrail-secret-z", org_z)

    return SimpleNamespace(
        org_y=org_y,
        org_z=org_z,
        pom_y=pom_y,
        pom_z=pom_z,
        event_y=event_y,
        event_z=event_z,
        admin_y=_make_ticket_admin(meta_y, event_y, "admin_y"),
        admin_z=_make_ticket_admin(meta_z, event_z, "admin_z"),
    )


def _update_secret(user, event_slug: str, secret: str = NEW_PAYTRAIL_SECRET):
    from kompassi.graphql_api.schema import schema

    return schema.execute(
        PAYTRAIL_SECRET_MUTATION,
        None,
        _paytrail_graphql_request(user),
        variable_values=dict(input=dict(eventSlug=event_slug, secret=secret)),
    )


def _error_code(result) -> str:
    assert result.errors
    return result.errors[0].extensions["code"]


def _stored_secret(organization) -> str:
    from kompassi.payments.models import PaymentsOrganizationMeta

    return PaymentsOrganizationMeta.objects.get(organization=organization).checkout_password


def test_update_paytrail_secret_allowed_for_own_organization(paytrail_secret_setup, monkeypatch):
    from unittest import mock

    from kompassi.event_log_v2.models.entry import Entry
    from kompassi.payments.models import PaymentsOrganizationMeta

    s = paytrail_secret_setup
    emitted = []

    from kompassi.tickets_v2.graphql.mutations import update_paytrail_secret as mutation_module

    real_emit = mutation_module.emit

    def spy_emit(*args, **kwargs):
        emitted.append((args, kwargs))
        return real_emit(*args, **kwargs)

    monkeypatch.setattr(mutation_module, "emit", spy_emit)

    # surrounding whitespace is stripped
    with mock.patch(CHECK_CREDENTIALS_PATH) as check:
        result = _update_secret(s.admin_y, s.event_y.slug, f"  {NEW_PAYTRAIL_SECRET}\n")

    assert not result.errors
    assert result.data == {
        "updatePaytrailSecret": {"paymentSettings": {"organizationName": s.org_y.name, "isSecretSet": True}}
    }
    check.assert_called_once_with("123456", NEW_PAYTRAIL_SECRET)

    pom = PaymentsOrganizationMeta.objects.get(organization=s.org_y)
    assert pom.checkout_password == NEW_PAYTRAIL_SECRET
    assert pom.checkout_merchant == "123456"
    assert _stored_secret(s.org_z) == OLD_PAYTRAIL_SECRET

    # emit() was called once, without the value anywhere in its arguments
    assert len(emitted) == 1
    assert NEW_PAYTRAIL_SECRET not in repr(emitted)
    entry = Entry.objects.get(entry_type="tickets_v2.paytrail_secret.updated")
    assert NEW_PAYTRAIL_SECRET not in json.dumps(entry.other_fields)
    assert entry.actor == s.admin_y
    assert entry.event == s.event_y
    assert entry.other_fields["organization"] == s.org_y.slug

    # the response never carries the secret
    assert NEW_PAYTRAIL_SECRET not in json.dumps(result.data)


def test_update_paytrail_secret_works_from_another_event_of_same_organization(paytrail_secret_setup):
    from unittest import mock

    s = paytrail_secret_setup
    event_y2, _meta = _make_tickets_event("paytrail-secret-y2", s.org_y)

    with mock.patch(CHECK_CREDENTIALS_PATH):
        result = _update_secret(s.admin_y, event_y2.slug)

    assert not result.errors
    assert _stored_secret(s.org_y) == NEW_PAYTRAIL_SECRET


def test_update_paytrail_secret_denied_for_other_organization(paytrail_secret_setup):
    from unittest import mock

    s = paytrail_secret_setup

    with mock.patch(CHECK_CREDENTIALS_PATH) as check:
        result = _update_secret(s.admin_z, s.event_y.slug)

    assert _error_code(result) == "CBAC_PERMISSION_DENIED"
    check.assert_not_called()
    assert _stored_secret(s.org_y) == OLD_PAYTRAIL_SECRET
    assert _stored_secret(s.org_z) == OLD_PAYTRAIL_SECRET


def test_update_paytrail_secret_denied_for_anonymous(paytrail_secret_setup):
    from unittest import mock

    s = paytrail_secret_setup

    with mock.patch(CHECK_CREDENTIALS_PATH) as check:
        result = _update_secret(None, s.event_y.slug)

    assert _error_code(result) == "CBAC_PERMISSION_DENIED"
    check.assert_not_called()
    assert _stored_secret(s.org_y) == OLD_PAYTRAIL_SECRET


def test_update_paytrail_secret_denied_without_grant(paytrail_secret_setup):
    from unittest import mock

    from django.contrib.auth import get_user_model

    s = paytrail_secret_setup
    stranger = get_user_model().objects.create_user(username="stranger", password="x")

    with mock.patch(CHECK_CREDENTIALS_PATH) as check:
        result = _update_secret(stranger, s.event_y.slug)

    assert _error_code(result) == "CBAC_PERMISSION_DENIED"
    check.assert_not_called()
    assert _stored_secret(s.org_y) == OLD_PAYTRAIL_SECRET


def test_update_paytrail_secret_unknown_event(paytrail_secret_setup):
    from unittest import mock

    s = paytrail_secret_setup

    with mock.patch(CHECK_CREDENTIALS_PATH) as check:
        result = _update_secret(s.admin_y, "no-such-event")

    assert _error_code(result) == "CBAC_PERMISSION_DENIED"
    check.assert_not_called()


def test_update_paytrail_secret_not_configured(paytrail_secret_setup):
    from unittest import mock

    from kompassi.payments.models import PaymentsOrganizationMeta

    s = paytrail_secret_setup
    PaymentsOrganizationMeta.objects.filter(organization=s.org_y).delete()

    with mock.patch(CHECK_CREDENTIALS_PATH) as check:
        result = _update_secret(s.admin_y, s.event_y.slug)

    assert _error_code(result) == "PAYMENTS_NOT_CONFIGURED"
    check.assert_not_called()
    assert not PaymentsOrganizationMeta.objects.filter(organization=s.org_y).exists()


@pytest.mark.parametrize(
    "exception_class,code",
    [
        ("InvalidPaytrailSecret", "PAYTRAIL_SECRET_REFUSED"),
        ("PaytrailCheckFailed", "PAYTRAIL_SECRET_REFUSED"),
        ("PaytrailUnreachable", "PAYTRAIL_UNREACHABLE"),
    ],
)
def test_update_paytrail_secret_refused_when_paytrail_refuses(paytrail_secret_setup, exception_class, code):
    from unittest import mock

    from kompassi.event_log_v2.models.entry import Entry
    from kompassi.tickets_v2.providers import paytrail

    s = paytrail_secret_setup

    with mock.patch(CHECK_CREDENTIALS_PATH, side_effect=getattr(paytrail, exception_class)("boom")):
        result = _update_secret(s.admin_y, s.event_y.slug)

    assert _error_code(result) == code
    assert NEW_PAYTRAIL_SECRET not in json.dumps([str(e) for e in result.errors])
    assert _stored_secret(s.org_y) == OLD_PAYTRAIL_SECRET
    assert not Entry.objects.filter(entry_type="tickets_v2.paytrail_secret.updated").exists()


@pytest.mark.parametrize("secret", ["", "   ", "x" * 256, "two words", "tab\tinside"])
def test_update_paytrail_secret_validation(paytrail_secret_setup, secret):
    from unittest import mock

    s = paytrail_secret_setup

    with mock.patch(CHECK_CREDENTIALS_PATH) as check:
        result = _update_secret(s.admin_y, s.event_y.slug, secret)

    assert _error_code(result) == "INVALID_PAYTRAIL_SECRET_INPUT"
    check.assert_not_called()
    assert _stored_secret(s.org_y) == OLD_PAYTRAIL_SECRET


def test_update_paytrail_secret_accepts_255_characters(paytrail_secret_setup):
    from unittest import mock

    s = paytrail_secret_setup

    with mock.patch(CHECK_CREDENTIALS_PATH):
        result = _update_secret(s.admin_y, s.event_y.slug, "x" * 255)

    assert not result.errors
    assert _stored_secret(s.org_y) == "x" * 255


def test_payment_settings_query(paytrail_secret_setup):
    from kompassi.graphql_api.schema import schema
    from kompassi.payments.models import PaymentsOrganizationMeta

    s = paytrail_secret_setup

    result = schema.execute(
        PAYMENT_SETTINGS_QUERY,
        None,
        _paytrail_graphql_request(s.admin_y),
        variable_values=dict(eventSlug=s.event_y.slug),
    )
    assert not result.errors
    assert result.data == {
        "event": {"tickets": {"paymentSettings": {"organizationName": s.org_y.name, "isSecretSet": True}}}
    }
    assert OLD_PAYTRAIL_SECRET not in json.dumps(result.data)

    PaymentsOrganizationMeta.objects.filter(organization=s.org_y).update(checkout_password="")
    result = schema.execute(
        PAYMENT_SETTINGS_QUERY,
        None,
        _paytrail_graphql_request(s.admin_y),
        variable_values=dict(eventSlug=s.event_y.slug),
    )
    assert result.data["event"]["tickets"]["paymentSettings"]["isSecretSet"] is False

    # no payments row: null
    PaymentsOrganizationMeta.objects.filter(organization=s.org_y).delete()
    result = schema.execute(
        PAYMENT_SETTINGS_QUERY,
        None,
        _paytrail_graphql_request(s.admin_y),
        variable_values=dict(eventSlug=s.event_y.slug),
    )
    assert not result.errors
    assert result.data["event"]["tickets"]["paymentSettings"] is None


def test_payment_settings_query_denied_for_other_organization(paytrail_secret_setup):
    from kompassi.graphql_api.schema import schema

    s = paytrail_secret_setup

    for user in (s.admin_z, None):
        result = schema.execute(
            PAYMENT_SETTINGS_QUERY,
            None,
            _paytrail_graphql_request(user),
            variable_values=dict(eventSlug=s.event_y.slug),
        )
        assert result.errors
        assert result.errors[0].extensions["code"] == "CBAC_PERMISSION_DENIED"


def test_no_graphql_field_exposes_paytrail_secret():
    from graphene_django import DjangoObjectType

    from kompassi.graphql_api.schema import schema
    from kompassi.payments.models import PaymentsOrganizationMeta

    graphene_types = [
        t.graphene_type for t in schema.graphql_schema.type_map.values() if getattr(t, "graphene_type", None)
    ]
    for graphene_type in graphene_types:
        if isinstance(graphene_type, type) and issubclass(graphene_type, DjangoObjectType):
            assert graphene_type._meta.model is not PaymentsOrganizationMeta

    payment_settings = schema.graphql_schema.type_map["PaymentSettingsType"]
    assert set(payment_settings.fields) == {"organizationName", "isSecretSet", "isTestMerchant"}

    # the secret is only ever an input
    mutation_result = schema.graphql_schema.type_map["UpdatePaytrailSecret"]
    assert set(mutation_result.fields) == {"paymentSettings"}


def test_check_paytrail_credentials_signs_request():
    from unittest import mock

    from kompassi.tickets_v2.providers.paytrail import check_paytrail_credentials

    with (
        override_settings(DEBUG=False),
        mock.patch("kompassi.tickets_v2.providers.paytrail.requests.get") as get,
    ):
        get.return_value.status_code = 200
        check_paytrail_credentials("123456", "s3cret")

    (url,), kwargs = get.call_args
    assert url == "https://services.paytrail.com/merchants/payment-providers"
    assert kwargs["timeout"] == 10
    headers = kwargs["headers"]
    assert headers["checkout-account"] == "123456"
    assert headers["checkout-method"] == "GET"
    assert headers["signature"] == calculate_hmac("s3cret", headers, "")
    assert "s3cret" not in json.dumps(headers)


@pytest.mark.parametrize(
    "status_code,exception_name",
    [
        (401, "InvalidPaytrailSecret"),
        (400, "PaytrailCheckFailed"),
        (403, "PaytrailCheckFailed"),
        (503, "PaytrailUnreachable"),
    ],
)
def test_check_paytrail_credentials_maps_status_codes(status_code, exception_name):
    from unittest import mock

    from kompassi.tickets_v2.providers import paytrail

    with (
        override_settings(DEBUG=False),
        mock.patch("kompassi.tickets_v2.providers.paytrail.requests.get") as get,
    ):
        get.return_value.status_code = status_code
        get.return_value.text = "nope"
        with pytest.raises(getattr(paytrail, exception_name)):
            paytrail.check_paytrail_credentials("123456", "s3cret")


@pytest.mark.parametrize("exception", [requests.Timeout, requests.ConnectionError])
def test_check_paytrail_credentials_network_errors(exception):
    from unittest import mock

    from kompassi.tickets_v2.providers import paytrail

    with (
        override_settings(DEBUG=False),
        mock.patch("kompassi.tickets_v2.providers.paytrail.requests.get", side_effect=exception("x")),
        pytest.raises(paytrail.PaytrailUnreachable),
    ):
        paytrail.check_paytrail_credentials("123456", "s3cret")


def test_check_paytrail_credentials_skipped_with_debug():
    from unittest import mock

    from kompassi.tickets_v2.providers.paytrail import check_paytrail_credentials

    with (
        override_settings(DEBUG=True),
        mock.patch("kompassi.tickets_v2.providers.paytrail.requests.get") as get,
    ):
        check_paytrail_credentials("123456", "s3cret")

    get.assert_not_called()


def test_update_paytrail_secret_refused_for_test_merchant(paytrail_secret_setup, settings):
    from unittest import mock

    from kompassi.graphql_api.schema import schema
    from kompassi.payments.models import PaymentsOrganizationMeta
    from kompassi.payments.models.payments_organization_meta import META_DEFAULTS

    s = paytrail_secret_setup
    settings.DEBUG = False
    PaymentsOrganizationMeta.objects.filter(organization=s.org_y).update(**META_DEFAULTS)

    result = schema.execute(
        PAYMENT_SETTINGS_QUERY.replace("isSecretSet", "isSecretSet isTestMerchant"),
        None,
        _paytrail_graphql_request(s.admin_y),
        variable_values=dict(eventSlug=s.event_y.slug),
    )
    assert not result.errors
    assert result.data["event"]["tickets"]["paymentSettings"]["isTestMerchant"] is True

    with mock.patch(CHECK_CREDENTIALS_PATH) as check:
        result = _update_secret(s.admin_y, s.event_y.slug, NEW_PAYTRAIL_SECRET)

    assert result.errors
    assert result.errors[0].extensions["code"] == "PAYTRAIL_TEST_MERCHANT"
    check.assert_not_called()
    assert _stored_secret(s.org_y) == META_DEFAULTS["checkout_password"]

    # in development the test merchant is the norm and is not flagged
    settings.DEBUG = True
    result = schema.execute(
        PAYMENT_SETTINGS_QUERY.replace("isSecretSet", "isSecretSet isTestMerchant"),
        None,
        _paytrail_graphql_request(s.admin_y),
        variable_values=dict(eventSlug=s.event_y.slug),
    )
    assert result.data["event"]["tickets"]["paymentSettings"]["isTestMerchant"] is False
