"""Composition of collaboration HTTP endpoints."""

from src.contexts.collaboration.presentation.activity.listing.endpoint import (
    activity_listing,
)
from src.contexts.collaboration.presentation.collections.assets.endpoint import (
    collection_assets,
)
from src.contexts.collaboration.presentation.collections.creation.endpoint import (
    collections_creation,
)
from src.contexts.collaboration.presentation.collections.listing.endpoint import (
    collections_listing,
)
from src.contexts.collaboration.presentation.creation.endpoint import creation
from src.contexts.collaboration.presentation.invitations.acceptance.endpoint import (
    invitations_acceptance,
)
from src.contexts.collaboration.presentation.invitations.creation.endpoint import (
    invitations_creation,
)
from src.contexts.collaboration.presentation.invitations.listing.endpoint import (
    invitations_listing,
)
from src.contexts.collaboration.presentation.invitations.revocation.endpoint import (
    invitations_revocation,
)
from src.contexts.collaboration.presentation.listing.endpoint import listing
from src.contexts.collaboration.presentation.members.assignment.endpoint import (
    members_assignment,
)
from src.contexts.collaboration.presentation.members.listing.endpoint import (
    members_listing,
)

ROUTES = [
    activity_listing,
    collection_assets,
    listing,
    creation,
    collections_listing,
    collections_creation,
    members_listing,
    members_assignment,
    invitations_creation,
    invitations_listing,
    invitations_revocation,
    invitations_acceptance,
]
