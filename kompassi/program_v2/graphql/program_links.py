from __future__ import annotations

from typing import TYPE_CHECKING, Self

import graphene
from django.conf import settings
from django.http import HttpRequest
from django.utils.timezone import now

from kompassi.core.utils.locale_utils import get_message_in_language
from kompassi.dimensions.models.annotation_dto import AnnotationDTO
from kompassi.graphql_api.language import DEFAULT_LANGUAGE
from kompassi.program_v2.integrations.konsti import get_konsti_signup_url

from ..models import Program

if TYPE_CHECKING:
    from ..models import ScheduleItem


class ProgramLinkType(graphene.Enum):
    SIGNUP = "SIGNUP"
    RESERVATION = "RESERVATION"
    TICKETS = "TICKETS"
    RECORDING = "RECORDING"
    MATERIAL = "MATERIAL"
    REMOTE = "REMOTE"
    FEEDBACK = "FEEDBACK"
    CALENDAR = "CALENDAR"
    OTHER = "OTHER"
    GUIDE_V2_LIGHT = "GUIDE_V2_LIGHT"
    GUIDE_V2_EMBEDDED = "GUIDE_V2_EMBEDDED"


# This is an interim solution until Program V2 has an editing UI.
DEFAULT_LINK_TITLES = dict(
    en={
        ProgramLinkType.SIGNUP: "Sign up",
        ProgramLinkType.RESERVATION: "Reserve seats",
        ProgramLinkType.TICKETS: "Buy tickets",
        ProgramLinkType.RECORDING: "Watch recording",
        ProgramLinkType.MATERIAL: "View presentation materials",
        ProgramLinkType.REMOTE: "Participate remotely",
        ProgramLinkType.FEEDBACK: "Give feedback",
        ProgramLinkType.OTHER: "Link",
        ProgramLinkType.CALENDAR: "Add to calendar",
        ProgramLinkType.GUIDE_V2_LIGHT: "This program in Kompassi",
        ProgramLinkType.GUIDE_V2_EMBEDDED: "This program at the event website",
    },
    fi={
        ProgramLinkType.SIGNUP: "Ilmoittaudu",
        ProgramLinkType.RESERVATION: "Varaa paikkoja",
        ProgramLinkType.TICKETS: "Osta liput",
        ProgramLinkType.RECORDING: "Katso tallenne",
        ProgramLinkType.MATERIAL: "View presentation materials",
        ProgramLinkType.REMOTE: "Osallistu etänä",
        ProgramLinkType.FEEDBACK: "Anna palautetta",
        ProgramLinkType.OTHER: "Linkki",
        ProgramLinkType.CALENDAR: "Lisää kalenteriin",
        ProgramLinkType.GUIDE_V2_LIGHT: "Tämä ohjelma Kompassissa",
        ProgramLinkType.GUIDE_V2_EMBEDDED: "Tämä ohjelma tapahtuman web-sivuilla",
    },
    sv={
        ProgramLinkType.SIGNUP: "Anmäl dig",
        ProgramLinkType.RESERVATION: "Reservera platser",
        ProgramLinkType.TICKETS: "Köp biljetter",
        ProgramLinkType.RECORDING: "Se inspelningen",
        ProgramLinkType.MATERIAL: "Se presentationsmaterial",  # UNSURE
        ProgramLinkType.REMOTE: "Delta på distans",
        ProgramLinkType.FEEDBACK: "Ge feedback",
        ProgramLinkType.OTHER: "Länk",
        ProgramLinkType.CALENDAR: "Lägg till i kalendern",
        ProgramLinkType.GUIDE_V2_LIGHT: "Detta program i programguiden",
        ProgramLinkType.GUIDE_V2_EMBEDDED: "Detta program på evenemangets webbsida",
    },
)

PROGRAM_LINKS_ANNOTATION_DTOS = [
    AnnotationDTO(
        slug="internal:links:signup",
        title=dict(
            fi="Ilmoittautumislinkki",
            en="Signup link",
            sv="Anmälningslänk",
        ),
        is_public=False,
        is_shown_in_detail=False,
    ),
    AnnotationDTO(
        slug="internal:links:tickets",
        title=dict(
            fi="Lipunmyyntilinkki",
            en="Ticket sales link",
            sv="Biljettförsäljningslänk",
        ),
        is_public=False,
        is_shown_in_detail=False,
    ),
    AnnotationDTO(
        slug="internal:links:recording",
        title=dict(
            fi="Nauhoitelinkki",
            en="Recording link",
            sv="Inspelningslänk",
        ),
        is_public=False,
        is_shown_in_detail=False,
    ),
    AnnotationDTO(
        slug="internal:links:feedback",
        title=dict(
            fi="Palautelinkki",
            en="Feedback link",
        ),
        is_public=False,
        is_shown_in_detail=False,
    ),
]


class ProgramLink(graphene.ObjectType):
    type = graphene.NonNull(ProgramLinkType)
    href = graphene.NonNull(graphene.String)
    title = graphene.NonNull(graphene.String)

    @classmethod
    def _build(
        cls,
        link_type: ProgramLinkType,
        href: str | None,
        annotations: dict,
        language: str,
    ) -> Self | None:
        """
        Shared tail of `from_program` / `from_schedule_item`: given a resolved `href`
        and the annotation source to read titles from, build the link (or None).
        """
        if not href:
            return None

        link_type_str = link_type.value  # type: ignore[attr-defined]
        link_annotation = f"internal:links:{link_type_str.lower()}"

        titles = get_message_in_language(DEFAULT_LINK_TITLES, language) or {}
        title = (
            annotations.get(f"{link_annotation}:title:{language}")
            or annotations.get(f"{link_annotation}:title:{DEFAULT_LANGUAGE}")
            or annotations.get(f"{link_annotation}:title")
            or titles.get(link_type_str, "")
        )

        return cls(type=link_type, href=href, title=title)  # type: ignore[call-arg]

    @classmethod
    def from_program(
        cls,
        request: HttpRequest,
        program: Program,
        link_type: ProgramLinkType,
        language: str = DEFAULT_LANGUAGE,
        include_expired: bool = False,
    ) -> Self | None:
        """
        TODO should this be pushed into the Program model?
        TODO should this be cached? (probably not, as some links are time-sensitive)
        """
        event = program.event
        meta = event.program_v2_event_meta

        if meta is None:
            # This should not happen, but appease the type checker
            return None

        link_type_str = link_type.value  # type: ignore[attr-defined]
        link_annotation = f"internal:links:{link_type_str.lower()}"

        match link_type:
            case ProgramLinkType.CALENDAR:
                # Do not show these links if the program has ended
                if not include_expired and program.cached_latest_end_time and now() > program.cached_latest_end_time:
                    href = ""
                else:
                    href = program.get_calendar_export_link(request)
            case (
                ProgramLinkType.SIGNUP | ProgramLinkType.RESERVATION | ProgramLinkType.TICKETS | ProgramLinkType.REMOTE
            ):
                # Do not show these links if the program has ended
                if not include_expired and program.cached_latest_end_time and now() > program.cached_latest_end_time:
                    href = ""
                else:
                    href = program.annotations.get(link_annotation, "")
            case ProgramLinkType.FEEDBACK:
                if program.is_accepting_feedback(request):
                    href = program.annotations.get(link_annotation, "") or (
                        settings.KOMPASSI_V2_BASE_URL + f"/{event.slug}/programs/{program.slug}/feedback"
                    )
                else:
                    href = None
            case ProgramLinkType.GUIDE_V2_LIGHT:
                href = settings.KOMPASSI_V2_BASE_URL + f"/{event.slug}/programs/{program.slug}"
            case ProgramLinkType.GUIDE_V2_EMBEDDED:
                href = program.annotations.get(link_annotation, "")
                if not href and meta.guide_v2_embedded_url:
                    href = meta.guide_v2_embedded_url + "#prog:" + program.slug
            case _:
                href = program.annotations.get(link_annotation, "")

        return cls._build(
            link_type,  # type: ignore
            href,
            program.annotations,
            language,
        )

    @classmethod
    def from_schedule_item(
        cls,
        request: HttpRequest,
        schedule_item: ScheduleItem,
        link_type: ProgramLinkType,
        language: str = DEFAULT_LANGUAGE,
        include_expired: bool = False,
        own_only: bool = False,
    ) -> Self | None:
        """
        Schedule-item-specific counterpart of `from_program`. The signup link is
        generated on the fly from the Konsti dimension when it is not otherwise set.

        With `own_only`, only links set directly on the schedule item (its own
        `annotations`) are considered; otherwise links inherited from the program
        (via `cached_combined_annotations`) are included as well.
        """

        event = schedule_item.event
        meta = event.program_v2_event_meta

        if meta is None:
            # This should not happen, but appease the type checker
            return None

        annotations = schedule_item.annotations if own_only else schedule_item.cached_combined_annotations
        link_type_str = link_type.value  # type: ignore[attr-defined]
        link_annotation = f"internal:links:{link_type_str.lower()}"

        # Do not show time-sensitive links if the schedule item has ended
        expired = not include_expired and schedule_item.cached_end_time and now() > schedule_item.cached_end_time

        match link_type:
            case ProgramLinkType.SIGNUP:
                if expired:
                    href = ""
                else:
                    href = annotations.get(link_annotation, "")
                    if not href and schedule_item.cached_combined_dimensions.get("konsti"):
                        href = get_konsti_signup_url(schedule_item)
            case ProgramLinkType.RESERVATION | ProgramLinkType.TICKETS | ProgramLinkType.REMOTE:
                href = "" if expired else annotations.get(link_annotation, "")
            case (
                ProgramLinkType.CALENDAR
                | ProgramLinkType.GUIDE_V2_LIGHT
                | ProgramLinkType.GUIDE_V2_EMBEDDED
                | ProgramLinkType.FEEDBACK
            ):
                # These links are only meaningful at the program level.
                href = ""
            case _:
                href = annotations.get(link_annotation, "")

        return cls._build(
            link_type,  # type: ignore
            href,
            annotations,
            language,
        )
