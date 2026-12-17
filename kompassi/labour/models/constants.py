# FIXME this shit must die

from django.utils.translation import gettext_lazy as _

SIGNUP_STATE_NAMES = dict(
    new=_("New"),
    accepted=_("Accepted, awaiting shifts"),
    confirmation=_("Accepted, awaiting confirmation"),
    finished=_("Accepted, shifts sent"),
    complained=_("Accepted, shifts disputed"),
    rejected=_("Rejected"),
    cancelled=_("Cancelled"),
    arrived=_("Arrived at the event"),
    honr_discharged=_("Work completed satisfactorily"),
    dish_discharged=_("Work completed with a reprimand"),
    no_show=_("Did not show up"),
    relieved=_("Relieved of duty"),
    beyond_logic=_("In an inconsistent state"),
    archived=_("Archived"),
)

NUM_FIRST_CATEGORIES = 8

SIGNUP_STATE_CLASSES = dict(
    new="default",
    accepted="info",
    confirmation="warning",
    finished="success",
    complained="warning",
    rejected="danger",
    cancelled="danger",
    arrived="success",
    honr_discharged="success",
    dish_discharged="danger",
    no_show="danger",
    beyond_logic="danger",
    relieved="danger",
    archived="default",
)

SIGNUP_STATE_LABEL_CLASSES = {
    state_name: f"label-{generic_class}" for (state_name, generic_class) in SIGNUP_STATE_CLASSES.items()
}

SIGNUP_STATE_BUTTON_CLASSES = {
    state_name: f"btn-{generic_class}" for (state_name, generic_class) in SIGNUP_STATE_CLASSES.items()
}

SIGNUP_STATE_DESCRIPTIONS = dict(
    new=_(
        "Your application has been received and the volunteer managers will process it shortly. You will be notified by email whether your application is accepted or rejected."
    ),
    accepted=_(
        "The volunteer managers have preliminarily accepted you as a volunteer for this event, but you have not been assigned shifts yet. You will be notified of your shifts later by email."
    ),
    confirmation=_(
        "You are asked to confirm your participation in the event. If you do not confirm your participation by the deadline, your application will be cancelled and another applicant will take your place."
    ),
)

SIGNUP_STATE_IMPERATIVES = dict(
    new="Palauta tilaan Uusi",
    accepted="Hyväksy hakemus",
    confirmation="Vaadi vahvistusta",
    finished="Lähetä vuorot",
    arrived="Merkitse saapuneeksi",
    complained="Kirjaa reklamaatio vuoroista",
    honr_discharged="Teki työnsä hyväksytysti",
    dish_discharged="Teki työnsä moitittavasti",
    no_show="Ei saapunut paikalle",
    relieved="Vapauta tehtävästään",
    rejected="Hylkää",
    cancelled="Merkitse peruutetuksi",
    beyond_logic="Aseta perätilaan",
)

# Flags need to be in the Grand Order
STATE_FLAGS_BY_NAME = dict(
    #                active accept confir ready  compla arrive workac reprim reject cancel
    new=(True, False, False, False, False, False, False, False, False, False),
    accepted=(True, True, False, False, False, False, False, False, False, False),
    confirmation=(True, True, True, False, False, False, False, False, False, False),
    finished=(True, True, False, True, False, False, False, False, False, False),
    complained=(True, True, False, True, True, False, False, False, False, False),
    arrived=(True, True, False, True, False, True, False, False, False, False),
    honr_discharged=(True, True, False, True, False, True, True, False, False, False),
    dish_discharged=(True, True, False, True, False, True, False, True, False, False),
    no_show=(True, True, False, True, False, False, False, True, False, False),
    rejected=(False, False, False, False, False, False, False, False, True, False),
    relieved=(False, True, False, False, False, False, False, False, False, True),
    cancelled=(False, False, False, False, False, False, False, False, False, True),
    beyond_logic=(False, False, False, False, False, False, False, False, False, False),
)

STATE_NAME_BY_FLAGS = {flags: name for (name, flags) in STATE_FLAGS_BY_NAME.items()}

# These need to be in the Grand Order (with created_at substituted for is_active)
STATE_TIME_FIELDS = [
    "created_at",
    "time_accepted",
    "time_confirmation_requested",
    "time_finished",
    "time_complained",
    "time_arrived",
    "time_work_accepted",
    "time_reprimanded",
    "time_rejected",
    "time_cancelled",
]

GROUP_VERBOSE_NAMES_BY_SUFFIX = dict(
    admins="Työvoimavastaavat",
    applicants="Aktiiviset",
    new="Uudet hakijat",
    processed="Käsitellyt",
    accepted="Hyväksytyt",
    confirmation="Vahvistusta odottavat",
    finished="Työvuorotetut",
    complained="Reklamoidut",
    cancelled="Peruutetut",
    rejected="Hylätyt",
    arrived="Saapuneet",
    workaccepted="Työnsä hyväksytysti suorittaneet",
    reprimanded="Työnsä moitittavasti suorittaneet",
    spam="Potentiaaliset hakijat",
    afterparty="Kaatajaisten osallistujat",
    afterparteh="Kaatajaisiin oikeutetut",
)

SIGNUP_STATE_GROUPS = [
    "applicants",
    "new",
    "processed",
    "accepted",
    "confirmation",
    "finished",
    "complained",
    "cancelled",
    "rejected",
    "arrived",
    "workaccepted",
    "reprimanded",
]

JOB_TITLE_LENGTH = 63
