"""The seed, the reference date, and the fictional company with its three clerks."""

from datetime import date

from datagen.models import Clerk, Company

SEED = 20261202
REFERENCE_DATE = date(2026, 12, 2)

COMPANY = Company(
    name="Brévaux Industries SAS",
    siren="814275368",
    vat_number="FR38814275368",
    street="48 rue de la Villette",
    postcode="69003",
    city="Lyon",
    reference_date=REFERENCE_DATE,
    clerks=(
        Clerk("CLK-1", "Camille Morel"),
        Clerk("CLK-2", "Julien Fabre"),
        Clerk("CLK-3", "Inès Rousseau"),
    ),
)

RECEIVING_PLACES = ("Quai A, Vénissieux", "Quai B, Vénissieux", "Atelier B, Vénissieux")
