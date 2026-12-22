from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from itertools import chain
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth.hashers import identify_hasher, is_password_usable
from django.contrib.auth.models import AnonymousUser
from django.core import signing
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.crypto import constant_time_compare, salted_hmac
from django.utils.translation import gettext, gettext_lazy, override
from django_otp import devices_for_user, user_has_device
from mjml import mjml2html

from hexa.analytics.api import track
from hexa.core.utils import build_email, get_email_attachments, send_mail
from hexa.user_management.models import (
    Organization,
    OrganizationInvitation,
    OrganizationInvitationStatus,
    ServiceAccount,
    SignupRequest,
    SignupRequestStatus,
    User,
)
from hexa.workspaces.models import WorkspaceInvitation, WorkspaceInvitationStatus

USER_DEFAULT_DEVICE_ATTR_NAME = "_default_device"
DEVICE_DEFAULT_NAME = "default"
LOGIN_LINK_SALT = "hexa.user_management.login_link"
LOGIN_LINK_MAX_AGE = timedelta(minutes=15)


def default_device(user, confirmed=True):
    """
    confirmed: Pass None to get all devices
    """
    if hasattr(user, USER_DEFAULT_DEVICE_ATTR_NAME):
        return getattr(user, USER_DEFAULT_DEVICE_ATTR_NAME)
    for device in devices_for_user(user, confirmed=confirmed):
        if device.name == DEVICE_DEFAULT_NAME:
            setattr(user, USER_DEFAULT_DEVICE_ATTR_NAME, device)
            return device


def send_two_factor_code(device):
    """Replaces EmailDevice.generate_challenge(), whose email can't embed our logo.

    Like the original, it sends nothing if the previous code was requested less than
    OTP_EMAIL_COOLDOWN_DURATION ago. It doesn't use send_mail, which would store the code
    in a FailedEmail when the email can't be sent.
    """
    allowed, _ = device.generate_is_allowed()
    if not allowed:
        return

    device.cooldown_set(commit=False)
    device.generate_token(valid_secs=settings.OTP_EMAIL_TOKEN_VALIDITY)

    variables = {
        "token": device.token,
        "validity_minutes": settings.OTP_EMAIL_TOKEN_VALIDITY // 60,
    }
    with override(device.user.language):
        build_email(
            title=str(settings.OTP_EMAIL_SUBJECT),
            recipient_list=[device.email or device.user.email],
            text_message=render_to_string(
                settings.OTP_EMAIL_BODY_TEMPLATE_PATH, variables
            ),
            html_message=mjml2html(
                render_to_string(
                    "user_management/mails/two_factor_code.mjml", variables
                )
            ),
            attachments=get_email_attachments(),
            from_email=settings.OTP_EMAIL_SENDER,
        ).send()


def has_configured_two_factor(user):
    return user.is_authenticated and user_has_device(user)


def is_two_factor_required(user):
    """Service accounts are exempt: they use a token and can't enter an emailed code."""
    return (
        settings.SUPERUSER_TWO_FACTOR_REQUIRED
        and user.is_authenticated
        and user.is_superuser
        and not isinstance(user, ServiceAccount)
    )


def is_two_factor_pending(request):
    """Whether the user must still enter their code, or set up 2FA if it is required for them."""
    if getattr(request, "bypass_two_factor", False):
        return False
    user = request.user
    if not user.is_authenticated:
        return getattr(request, "two_factor_pending_user", None) is not None
    if not has_configured_two_factor(user):
        return is_two_factor_required(user)
    is_verified = getattr(user, "is_verified", None)
    return is_verified is None or not is_verified()


def set_aside_two_factor_pending_user(request):
    """Make a session still waiting for its second factor anonymous for the rest of the request.

    Fields open to anonymous callers give more to a logged-in user, and that user is not
    yet proven to be who the session says. `is_two_factor_pending` stays true, and
    `restore_two_factor_pending_user` brings the user back for the fields that complete
    the login.
    """
    if request.user.is_authenticated and is_two_factor_pending(request):
        request.two_factor_pending_user = request.user
        request.user = AnonymousUser()


def restore_two_factor_pending_user(request):
    user = getattr(request, "two_factor_pending_user", None)
    if user is not None:
        request.two_factor_pending_user = None
        if not request.user.is_authenticated:
            request.user = user


def is_two_factor_pending_for_request(request) -> bool:
    """`is_two_factor_pending`, looked up once per request.

    For checks that run on every field of a response: looking for the devices of the
    user costs a query each time.
    """
    pending = getattr(request, "_two_factor_pending", None)
    if pending is None:
        pending = is_two_factor_pending(request)
        request._two_factor_pending = pending
    return pending


def get_organization_invite_url(
    invitation: OrganizationInvitation, first_name: str = "", last_name: str = ""
) -> str:
    """Registration link for an organization invitation (the token is valid for 48 hours), with the names known so far pre-filled."""
    params = {"email": invitation.email, "token": invitation.generate_token()}
    names = {"first_name": first_name, "last_name": last_name}
    params.update({key: value for key, value in names.items() if value})
    return f"{settings.NEW_FRONTEND_DOMAIN}/register?{urlencode(params)}"


def is_known_password_hash(password_hash: str) -> bool:
    """
    Whether ``password_hash`` can be stored as is: one of OpenHEXA's password hashers can check passwords against it,
    or it is an unusable password (owner without one, e.g. Google signup) and Google sign-in is configured. Without it,
    such an owner could not log in again.
    """
    if not is_password_usable(password_hash):
        return any(provider["id"] == "google" for provider in settings.OIDC_PROVIDERS)
    try:
        hasher = identify_hasher(password_hash)
        # A hasher can be registered without its library installed (argon2, bcrypt), and would only fail at login
        if hasher.library:
            hasher._load_library()
    except ValueError:
        return False
    return True


def get_login_url(user: User, organization: Organization) -> str:
    """Single-use link that logs ``user`` in and opens ``organization``, valid for ``LOGIN_LINK_MAX_AGE``."""
    token = signing.dumps(
        {
            "user": str(user.id),
            "organization": str(organization.id),
            "state": _login_link_state(user),
        },
        salt=LOGIN_LINK_SALT,
    )
    return f"{settings.NEW_FRONTEND_DOMAIN}{reverse('login_link', args=[token])}"


@dataclass(frozen=True)
class LoginLink:
    user: User | None
    organization_id: str
    usable: bool  # False once the link has expired or been used


def read_login_link(token: str) -> LoginLink | None:
    """The link created by ``get_login_url``, or None if it was not (tampered with or forged)."""
    try:
        payload = signing.loads(token, salt=LOGIN_LINK_SALT, max_age=LOGIN_LINK_MAX_AGE)
        expired = False
    except signing.SignatureExpired:
        payload = signing.loads(token, salt=LOGIN_LINK_SALT)
        expired = True
    except signing.BadSignature:
        return None
    user = User.objects.filter(id=payload["user"], is_active=True).first()
    usable = (
        not expired
        and user is not None
        # Links are for owners the console just created: logging in once uses them up, and an account that has
        # already been used can never be opened with one
        and user.last_login is None
        and constant_time_compare(_login_link_state(user), payload["state"])
    )
    return LoginLink(user=user, organization_id=payload["organization"], usable=usable)


def _login_link_state(user: User) -> str:
    # The password hash never leaves the database, so SECRET_KEY alone is not enough to forge a link
    return salted_hmac(LOGIN_LINK_SALT, user.password).hexdigest()


def send_organization_invite(invitation):
    """Send invitation email to organization"""
    action_url = get_organization_invite_url(invitation)
    invited_by = invitation.invited_by
    invited_by_user = None if isinstance(invited_by, ServiceAccount) else invited_by

    with override(invitation.language):
        title = gettext(
            "You've been invited to join the organization %(organization)s on OpenHEXA"
        ) % {"organization": invitation.organization.name}
        send_mail(
            title=title,
            template_name="user_management/mails/invite_organization",
            template_variables={
                "organization": invitation.organization.name,
                "invited_by": invited_by_user,
                "url": action_url,
                "workspace_invitations": invitation.workspace_invitations.all(),
            },
            recipient_list=[invitation.email],
            attachments=get_email_attachments(),
        )

        track(
            request=None,
            event="emails.organization_invite_sent",
            properties={
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "organization": invitation.organization.name,
                "invitee_email": invitation.email,
                "invitee_role": invitation.role,
                "status": invitation.status,
            },
        )


def send_organization_add_user_email(
    invited_by,
    organization: Organization,
    invitee,
    role,
    workspace_invitations=None,
    new_account: bool = False,
):
    """
    Send email to a user added to an organization.

    ``new_account`` is for an owner whose account was just created for them (see ``createOrganization``).
    """
    if new_account:
        title = gettext_lazy(
            f"Your organization {organization.name} is ready on OpenHEXA"
        )
    else:
        title = gettext_lazy(
            f"You've been added to the organization {organization.name} on OpenHEXA"
        )
    action_url = f"{settings.NEW_FRONTEND_DOMAIN}/organizations/{organization.id}"
    invited_by = None if isinstance(invited_by, ServiceAccount) else invited_by

    with override(invitee.language):
        send_mail(
            title=title,
            template_name="user_management/mails/added_to_organization",
            template_variables={
                "organization": organization.name,
                "invited_by": invited_by,
                "invitee": invitee.display_name,
                "url": action_url,
                "workspace_invitations": workspace_invitations or [],
                "new_account": new_account,
                "has_password": invitee.has_usable_password(),
            },
            recipient_list=[invitee.email],
            attachments=get_email_attachments(),
        )

        track(
            request=None,
            event="emails.organization_add_user_sent",
            properties={
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "organization": organization.name,
                "invitee_email": invitee.email,
                "invitee_role": role,
            },
        )


def send_signup_email(signup_request):
    """Send verification email for self-registration signup request."""
    title = gettext_lazy("Complete your OpenHEXA registration")
    token = signup_request.generate_token()
    action_url = f"{settings.NEW_FRONTEND_DOMAIN}/register?{urlencode({'email': signup_request.email, 'token': token})}"

    send_mail(
        title=title,
        template_name="user_management/mails/signup_verification",
        template_variables={
            "email": signup_request.email,
            "url": action_url,
        },
        recipient_list=[signup_request.email],
        attachments=get_email_attachments(),
    )

    track(
        request=None,
        event="emails.signup_verification_sent",
        properties={
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "email": signup_request.email,
        },
    )


def _domain_matches(domain: str, domains: set[str]) -> bool:
    """Whether ``domain`` is one of ``domains`` or a subdomain of one of them."""
    labels = domain.split(".")
    return any(".".join(labels[i:]) in domains for i in range(len(labels)))


def is_signup_blocked(email: str) -> bool:
    """Whether the domain of this email is barred from getting an account, invited or not."""
    domain = email.strip().rpartition("@")[2].lower()
    if _domain_matches(domain, settings.SIGNUP_BLOCKED_EMAIL_DOMAINS):
        return True
    allowed = settings.SIGNUP_ALLOWED_EMAIL_DOMAINS
    return bool(allowed) and not _domain_matches(domain, allowed)


def has_pending_invitation(email: str) -> bool:
    """Whether a workspace or organization has invited ``email`` and is still waiting for an answer."""
    return (
        WorkspaceInvitation.objects.filter(
            email__iexact=email, status=WorkspaceInvitationStatus.PENDING
        ).exists()
        or OrganizationInvitation.objects.filter(
            email__iexact=email, status=OrganizationInvitationStatus.PENDING
        ).exists()
    )


def accept_pending_invitations(user: User):
    """Accept all pending invitations matching the user's email."""
    pending_invitations = chain(
        WorkspaceInvitation.objects.filter(
            email=user.email, status=WorkspaceInvitationStatus.PENDING
        ),
        OrganizationInvitation.objects.filter(
            email=user.email, status=OrganizationInvitationStatus.PENDING
        ),
        SignupRequest.objects.filter(
            email=user.email, status=SignupRequestStatus.PENDING
        ),
    )
    for invitation in pending_invitations:
        invitation.accept(user)
