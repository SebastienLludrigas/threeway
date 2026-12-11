"""The thirty suppliers on record, with what each one sells."""

import random
from dataclasses import dataclass
from decimal import Decimal

from stdnum import iban, luhn
from stdnum.fr import siren

from datagen.models import Seller, Supplier

BANKS = (("30004", "BNPAFRPP"), ("30003", "SOGEFRPP"), ("10278", "CMCIFR2A"), ("30002", "CRLYFRPP"))


# What goes with an order and is never ordered alone: a delivery, a fee, a certificate.
EXTRAS = frozenset(
    {
        "Transport et livraison",
        "Livraison",
        "Transport aller-retour",
        "Déplacement technicien",
        "Assurance bris de machine",
        "Bordereau de suivi",
        "Rapport d'essai certifié",
        "Certificat d'étalonnage",
        "Support de formation",
        "Location vaisselle",
        "Découpe sur mesure",
    }
)


@dataclass(frozen=True)
class Item:
    """Something a supplier sells, at its usual price before VAT, in the quantities one order
    usually asks for."""

    description: str
    unit_price: Decimal
    vat_rate: Decimal
    quantities: range

    @property
    def extra(self) -> bool:
        return self.description in EXTRAS


# name, street, postcode and city, prefix of its invoice numbers, and its items: description,
# price, VAT rate, and the least and the most one order asks for, with the pack size if any
_CATALOGUE = (
    (
        "Aciers du Rhône SA",
        "12 quai Perrache",
        "69002 Lyon",
        "FA-2026-",
        (
            ("Tôle acier S235 2 mm, 1000 × 2000", "48.50", "20", (5, 120)),
            ("Tube carré 40 × 40 × 2, 6 m", "31.90", "20", (5, 80)),
            ("Cornière 50 × 50 × 5, 6 m", "36.20", "20", (5, 60)),
            ("Fer plat 40 × 5, 6 m", "18.40", "20", (10, 120)),
            ("Transport et livraison", "220.00", "20", (1, 1)),
        ),
    ),
    (
        "Emballages Charpentier SAS",
        "8 rue de l'Industrie",
        "69800 Saint-Priest",
        "EC-7",
        (
            ("Carton double cannelure 600 × 400 × 400", "1.85", "20", (100, 1000, 50)),
            ("Film étirable 23 µm, bobine", "12.40", "20", (6, 60, 6)),
            ("Palette bois 800 × 1200", "9.60", "20", (10, 100, 5)),
            ("Ruban adhésif kraft, lot de 36", "41.50", "20", (1, 10)),
        ),
    ),
    (
        "Logiciels Mercier SAS",
        "21 avenue Tony Garnier",
        "69007 Lyon",
        "LM-INV-2026-",
        (
            ("Licence GPAO, poste annuel", "480.00", "20", (1, 20)),
            ("Maintenance annuelle GPAO", "1200.00", "20", (1, 1)),
            ("Formation utilisateur (jour)", "850.00", "20", (1, 5)),
            ("Paramétrage (heure)", "95.00", "20", (4, 40)),
        ),
    ),
    (
        "Café Bonnet Distribution",
        "5 rue Mercière",
        "69002 Lyon",
        "CBD-26-",
        (
            ("Café grains arabica 1 kg", "14.90", "5.5", (5, 40)),
            ("Thé noir, boîte de 100 sachets", "6.80", "5.5", (2, 20)),
            ("Sucre bûchettes, carton de 500", "7.50", "5.5", (1, 10)),
            ("Gobelets carton 20 cl, lot de 1000", "38.00", "20", (1, 6)),
            ("Entretien machine à café", "65.00", "20", (1, 3)),
        ),
    ),
    (
        "Quincaillerie Perrin",
        "34 cours Lafayette",
        "69003 Lyon",
        "QP-2026-",
        (
            ("Vis TH M8 × 40, boîte de 200", "18.60", "20", (2, 30)),
            ("Chevilles nylon 8 mm, boîte de 100", "7.20", "20", (5, 40)),
            ("Forets HSS, coffret 19 pièces", "32.50", "20", (1, 10)),
            ("Cadenas laiton 50 mm", "11.90", "20", (2, 24)),
            ("Gants de manutention, lot de 12 paires", "21.60", "20", (1, 20)),
        ),
    ),
    (
        "Textiles Arnaud SA",
        "17 rue de la République",
        "69120 Vaulx-en-Velin",
        "TA-26-",
        (
            ("Veste de travail", "38.00", "20", (5, 60)),
            ("Pantalon de travail", "29.50", "20", (5, 60)),
            ("Chiffons d'essuyage, carton 10 kg", "22.00", "20", (2, 30)),
            ("Bâche polyester 4 × 6 m", "64.00", "20", (1, 12)),
        ),
    ),
    (
        "Garage Rolland Utilitaires",
        "92 route de Vienne",
        "69008 Lyon",
        "GRU-",
        (
            ("Révision utilitaire", "285.00", "20", (1, 4)),
            ("Pneu utilitaire 215/65 R16", "118.00", "20", (2, 12, 2)),
            ("Plaquettes de frein, jeu avant", "74.00", "20", (1, 4)),
            ("Main-d'œuvre mécanique (heure)", "68.00", "20", (1, 16)),
        ),
    ),
    (
        "Laboratoire Faure Analyses",
        "3 allée des Sciences",
        "69100 Villeurbanne",
        "LFA-2026-",
        (
            ("Analyse métallographique", "180.00", "20", (1, 8)),
            ("Essai de traction", "95.00", "20", (2, 20)),
            ("Contrôle dimensionnel, lot", "240.00", "20", (1, 6)),
            ("Rapport d'essai certifié", "60.00", "20", (1, 8)),
        ),
    ),
    (
        "Électricité Vidal & Cie",
        "7 rue des Tanneurs",
        "69007 Lyon",
        "EV-2026-",
        (
            ("Remplacement tableau électrique, atelier B", "2180.00", "20", (1, 1)),
            ("Câble R2V 3G2,5, couronne 100 m", "89.00", "20", (1, 12)),
            ("Main-d'œuvre électricien (heures)", "45.00", "20", (4, 60)),
            ("Disjoncteur différentiel 40 A", "64.00", "20", (1, 20)),
        ),
    ),
    (
        "Bois & Panneaux Moreau",
        "55 chemin du Moulin",
        "69150 Décines-Charpieu",
        "BPM-1",
        (
            ("Panneau contreplaqué 18 mm, 2500 × 1250", "42.80", "20", (5, 60)),
            ("Tasseau sapin 40 × 40, 3 m", "4.60", "20", (20, 300, 10)),
            ("Panneau MDF 19 mm", "31.50", "20", (5, 60)),
            ("Palette de calage sur mesure", "16.90", "20", (5, 80, 5)),
        ),
    ),
    (
        "Nettoyage Azur Services",
        "26 rue Paul Bert",
        "69003 Lyon",
        "NAS-26-",
        (
            ("Nettoyage ateliers, forfait mensuel", "1450.00", "20", (1, 1)),
            ("Nettoyage bureaux, forfait mensuel", "750.00", "20", (1, 1)),
            ("Lavage vitres", "320.00", "20", (1, 2)),
            ("Consommables sanitaires, lot", "86.00", "20", (1, 8)),
        ),
    ),
    (
        "Transports Garnier SARL",
        "140 avenue Jean Jaurès",
        "69007 Lyon",
        "TG-2611-",
        (
            ("Transport palette Lyon–Paris", "92.00", "20", (1, 24)),
            ("Transport palette Lyon–Marseille", "78.00", "20", (1, 24)),
            ("Affrètement camion complet", "780.00", "20", (1, 3)),
            ("Livraison express colis", "34.00", "20", (1, 20)),
        ),
    ),
    (
        "Papeterie Lefèvre & Fils",
        "9 place Carnot",
        "69002 Lyon",
        "F-26-1",
        (
            ("Papier A4 80 g, carton de 5 ramettes", "19.80", "20", (2, 40)),
            ("Classeurs à levier, lot de 10", "23.50", "20", (1, 12)),
            ("Cartouche toner noir", "72.00", "20", (1, 10)),
            ("Stylos bille, boîte de 50", "11.40", "20", (4, 20)),
        ),
    ),
    (
        "Outillage Besson SA",
        "61 rue Marius Berliet",
        "69008 Lyon",
        "OB-4",
        (
            ("Fraise carbure Ø 10 mm", "36.40", "20", (2, 30)),
            ("Plaquettes de tournage, boîte de 10", "58.00", "20", (2, 30)),
            ("Mandrin de perçage 13 mm", "47.50", "20", (1, 8)),
            ("Jeu de clés mixtes", "39.90", "20", (1, 10)),
        ),
    ),
    (
        "Sécurité Lambert & Associés",
        "2 rue Garibaldi",
        "69006 Lyon",
        "SLA-2026-",
        (
            ("Gardiennage site, forfait mensuel", "2350.00", "20", (1, 3)),
            ("Télésurveillance, abonnement mensuel", "180.00", "20", (1, 3)),
            ("Vérification extincteurs", "12.50", "20", (10, 80)),
            ("Maintenance alarme intrusion", "260.00", "20", (1, 1)),
        ),
    ),
    (
        "Informatique Roussel SARL",
        "18 rue de Bonnel",
        "69003 Lyon",
        "IR-26-",
        (
            ("Ordinateur portable 14 pouces", "890.00", "20", (1, 12)),
            ("Écran 27 pouces", "229.00", "20", (1, 12)),
            ("Station d'accueil USB-C", "139.00", "20", (1, 12)),
            ("Installation et paramétrage (heure)", "75.00", "20", (1, 16)),
        ),
    ),
    (
        "Imprimerie Delorme SARL",
        "30 rue Francis de Pressensé",
        "69100 Villeurbanne",
        "ID-2026-",
        (
            ("Brochures A4 quadri 16 p.", "0.92", "20", (200, 3000, 100)),
            ("Dépliants 3 volets", "0.18", "20", (500, 10000, 500)),
            ("Affiches A2 quadri", "0.35", "20", (100, 2000, 100)),
            ("Cartes de visite, boîte de 250", "24.00", "20", (1, 12)),
        ),
    ),
    (
        "Chimie Dufour Industrie",
        "74 boulevard de l'Europe",
        "69310 Pierre-Bénite",
        "CDI-2",
        (
            ("Huile de coupe soluble, bidon 20 L", "86.00", "20", (1, 20)),
            ("Dégraissant industriel, bidon 5 L", "24.50", "20", (2, 40)),
            ("Lubrifiant chaîne, aérosol", "7.90", "20", (6, 72, 6)),
            ("Absorbant minéral, sac 20 kg", "13.80", "20", (5, 50, 5)),
        ),
    ),
    (
        "Maintenance Leroy Froid",
        "11 rue du Dauphiné",
        "69800 Saint-Priest",
        "MLF-2026-",
        (
            ("Entretien groupe froid", "640.00", "20", (1, 2)),
            ("Recharge fluide frigorigène (kg)", "58.00", "20", (2, 20)),
            ("Remplacement compresseur", "1980.00", "20", (1, 1)),
            ("Déplacement technicien", "95.00", "20", (1, 2)),
        ),
    ),
    (
        "Peintures Guérin SAS",
        "47 rue de Gerland",
        "69007 Lyon",
        "PG-26-",
        (
            ("Peinture époxy grise, pot 20 kg", "148.00", "20", (2, 24)),
            ("Diluant, bidon 5 L", "22.40", "20", (2, 40)),
            ("Apprêt antirouille, pot 5 kg", "54.00", "20", (2, 30)),
            ("Rouleaux et manchons, lot", "18.50", "20", (1, 12)),
        ),
    ),
    (
        "Location Marchand Matériel",
        "205 route de Lyon",
        "69200 Vénissieux",
        "LMM-3",
        (
            ("Location chariot élévateur (jour)", "145.00", "20", (1, 20)),
            ("Location nacelle 12 m (jour)", "210.00", "20", (1, 10)),
            ("Transport aller-retour", "180.00", "20", (1, 1)),
            ("Assurance bris de machine", "28.00", "20", (1, 20)),
        ),
    ),
    (
        "Soudure Henry Fournitures",
        "15 rue de l'Avenir",
        "69740 Genas",
        "SHF-26-",
        (
            ("Fil de soudage MIG 1 mm, bobine 15 kg", "46.00", "20", (2, 24)),
            ("Électrodes rutiles Ø 3,2, paquet", "27.50", "20", (2, 30)),
            ("Gaz argon, bouteille B50", "88.00", "20", (2, 40)),
            ("Masque de soudage automatique", "119.00", "20", (1, 6)),
        ),
    ),
    (
        "Restauration Colin Traiteur",
        "6 rue de la Charité",
        "69002 Lyon",
        "RCT-2026-",
        (
            ("Plateau-repas", "16.50", "10", (5, 60)),
            ("Buffet froid par personne", "24.00", "10", (10, 80)),
            ("Livraison", "35.00", "20", (1, 1)),
            ("Location vaisselle", "60.00", "20", (1, 2)),
        ),
    ),
    (
        "Formation Brunet Conseil",
        "88 rue Duguesclin",
        "69006 Lyon",
        "FBC-26-",
        (
            ("Formation sécurité CACES (jour)", "780.00", "20", (1, 5)),
            ("Formation habilitation électrique (jour)", "690.00", "20", (1, 5)),
            ("Support de formation", "18.00", "20", (4, 24)),
            ("Audit sécurité", "1250.00", "20", (1, 1)),
        ),
    ),
    (
        "Énergie Noël Gaz",
        "39 rue du Port",
        "69700 Givors",
        "ENG-5",
        (
            ("Propane, bouteille 35 kg", "82.00", "20", (2, 30)),
            ("Azote, cadre de bouteilles", "415.00", "20", (1, 4)),
            ("Location bouteilles (mois)", "12.00", "20", (2, 40)),
            ("Livraison", "48.00", "20", (1, 1)),
        ),
    ),
    (
        "Roulements Picard SA",
        "23 rue de la Soie",
        "69100 Villeurbanne",
        "RP-2026-",
        (
            ("Roulement à billes 6205", "6.40", "20", (10, 200, 10)),
            ("Roulement à rouleaux coniques 32008", "21.80", "20", (4, 60, 2)),
            ("Courroie trapézoïdale SPA 1500", "14.20", "20", (2, 40)),
            ("Palier à semelle UCP 205", "19.60", "20", (2, 40)),
        ),
    ),
    (
        "Déchets Renard Environnement",
        "310 avenue Charles de Gaulle",
        "69500 Bron",
        "DRE-26-",
        (
            ("Enlèvement benne 15 m³", "310.00", "20", (1, 6)),
            ("Traitement déchets industriels (tonne)", "165.00", "20", (1, 20)),
            ("Location benne (mois)", "95.00", "20", (1, 3)),
            ("Bordereau de suivi", "14.00", "20", (1, 6)),
        ),
    ),
    (
        "Plastiques Gaillard SAS",
        "52 rue des Frères Lumière",
        "69330 Meyzieu",
        "PGS-6",
        (
            ("Plaque PVC 5 mm, 2000 × 1000", "27.60", "20", (4, 60)),
            ("Jonc polyamide Ø 40, 1 m", "13.90", "20", (4, 60)),
            ("Plaque polycarbonate 4 mm", "52.00", "20", (2, 40)),
            ("Découpe sur mesure", "35.00", "20", (1, 10)),
        ),
    ),
    (
        "Métrologie Barbier Contrôle",
        "14 rue de l'Université",
        "69007 Lyon",
        "MBC-2026-",
        (
            ("Étalonnage pied à coulisse", "28.00", "20", (2, 30)),
            ("Étalonnage micromètre", "34.00", "20", (2, 30)),
            ("Étalonnage comparateur", "31.00", "20", (2, 20)),
            ("Certificat d'étalonnage", "45.00", "20", (1, 30)),
        ),
    ),
    (
        "Bureautique Huet Mobilier",
        "70 rue de Créqui",
        "69006 Lyon",
        "BHM-26-",
        (
            ("Bureau droit 160 cm", "289.00", "20", (1, 20)),
            ("Fauteuil de bureau ergonomique", "214.00", "20", (1, 20)),
            ("Armoire haute à rideaux", "365.00", "20", (1, 8)),
            ("Caisson mobile 3 tiroirs", "142.00", "20", (1, 20)),
        ),
    ),
)


def new_siren(rng: random.Random) -> str:
    """A SIREN that passes its check digit."""
    digits = str(rng.randrange(30_000_000, 90_000_000))
    return digits + luhn.calc_check_digit(digits)


def vat_number(siren_number: str) -> str:
    """The French VAT number that goes with a SIREN."""
    return "FR" + siren.to_tva(siren_number)


def new_bank_details(rng: random.Random) -> tuple[str, str]:
    """An IBAN that passes its check digits, and the BIC of its bank."""
    bank, bic = rng.choice(BANKS)
    account = f"{bank}{rng.randrange(10**5):05d}{rng.randrange(10**11):011d}"
    key = 97 - (89 * int(account[:5]) + 15 * int(account[5:10]) + 3 * int(account[10:])) % 97
    bban = f"{account}{key:02d}"
    return "FR" + iban.calc_check_digits("FR00" + bban) + bban, bic


def new_seller(rng: random.Random, name: str, street: str, postcode: str, city: str) -> Seller:
    """A seller with fresh identifiers and bank details."""
    siren_number = new_siren(rng)
    account, bic = new_bank_details(rng)
    return Seller(
        name, siren_number, vat_number(siren_number), street, postcode, city, account, bic
    )


def _item(description: str, price: str, vat_rate: str, usual: tuple[int, ...]) -> Item:
    least, most, *pack = usual
    return Item(description, Decimal(price), Decimal(vat_rate), range(least, most + 1, *pack))


ITEMS = {
    f"SUP-{rank:03d}": tuple(_item(*line) for line in lines)
    for rank, (*_, lines) in enumerate(_CATALOGUE, start=1)
}
INVOICE_PREFIXES = {
    f"SUP-{rank:03d}": prefix for rank, (*_, prefix, _) in enumerate(_CATALOGUE, start=1)
}


def on_record(seed: object) -> tuple[Supplier, ...]:
    """The thirty suppliers, with the identifiers and bank details the seed gives them."""
    rng = random.Random(f"{seed}/suppliers")
    suppliers = []
    for rank, (name, street, town, _, _) in enumerate(_CATALOGUE, start=1):
        postcode, city = town.split(" ", 1)
        seller = new_seller(rng, name, street, postcode, city)
        suppliers.append(Supplier(**vars(seller), id=f"SUP-{rank:03d}"))
    return tuple(suppliers)
