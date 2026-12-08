from kompassi.event_log_v2 import registry

registry.register(
    name="tickets_v2.order.viewed",
    message="Order {order_number} in {event} was viewed by {actor}",
)

registry.register(
    name="tickets_v2.order.created",
    message="Order {order_number} in {event} was created by {actor}",
)

registry.register(
    name="tickets_v2.order.updated",
    message="Order {order_number} in {event} was updated by {actor}",
)

registry.register(
    name="tickets_v2.order.cancelled",
    message="Order {order_number} in {event} was cancelled by {actor_type} {actor}",
)

registry.register(
    name="tickets_v2.order.cancellation_requested",
    message="Cancellation of order {order_number} in {event} was requested by the customer",
)

registry.register(
    name="tickets_v2.order.refunded.provider",
    message="Order {order_number} in {event} was provider refunded by {actor_type} {actor}",
)

registry.register(
    name="tickets_v2.order.refunded.manual",
    message="Order {order_number} in {event} was manually marked as refunded by {actor_type} {actor}",
)

registry.register(
    name="tickets_v2.order.marked_as_paid",
    message="Order {order_number} in {event} was manually marked as paid by {actor_type} {actor}",
)

registry.register(
    name="tickets_v2.order.fulfilled",
    message="Order {order_number} in {event} was fulfilled by {actor_type} {actor}",
)

registry.register(
    name="tickets_v2.paytrail_secret.updated",
    message="The Paytrail secret of {organization} was changed by {actor} from {event}",
)

for data_type in ["product", "quota"]:
    for action in ["created", "updated", "deleted"]:
        registry.register(
            name=f"tickets_v2.{data_type}.{action}",
            message=f"{data_type.capitalize()} {{{data_type}}} in {{event}} was {action} by {{actor}}",
        )
