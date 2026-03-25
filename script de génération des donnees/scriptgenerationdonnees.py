import random
from faker import Faker

fake = Faker('fr_FR')

# --- CONFIGURATION ---
NUM_CLUBS    = 50
NUM_MEMBRES  = 500
NUM_MACHINES = 60
NUM_PLATS    = 40
NUM_RDV      = 100
OUTPUT_FILE  = "data_final.sql"

def clean(s):
    return str(s).replace("'", "''")

def generate_data():
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("-- Generation for Tenrac Club Project (Updated Schema)\n")
        f.write("SET DEFINE OFF;\n\n")

        # 1. STATIC LOOKUP TABLES
        def write_lookup(table, values):
            for i, v in enumerate(values, 1):
                f.write(f"INSERT INTO {table} VALUES ({i}, '{clean(v)}');\n")
            f.write("\n")

        write_lookup("RANG", ["Novice", "Compagnon"])
        write_lookup("DIGNITE", ["Maître", "Grand Chancelier", "Grand Maître", "Vénérable"])
        write_lookup("TITRE", ["Philanthrope", "Protecteur", "Honorable"])
        write_lookup("GRADE", ["Affilié", "Sympathisant", "Adhérent", "Chevalier", "Dame", "Commandeur", "Grand Croix"])
        write_lookup("GENRE", ["Homme", "Femme", "Autre"])
        write_lookup("FONCTION", ["Entretien", "Logistique", "Sécurité", "Administration"])

        # 2. DIETARY & BELIEF TABLES
        allergenes = ["Gluten", "Lactose", "Arachide", "Soja", "Œuf"]
        write_lookup("ALLERGIES", allergenes)
        
        croyances = ["Christianisme", "Islam", "Judaïsme", "Bouddhisme", "Athéisme"]
        write_lookup("CROYANCE", croyances)

        convictions = ["Vegan", "Sans Gluten", "Anti-Ananas", "Végétarien"]
        write_lookup("CONVICTION", convictions)

        # 3. ORGANIZATIONS
        # All Clubs and the Order are Organismes
        for i in range(1, NUM_CLUBS + 2):
            f.write(f"INSERT INTO ORGANISME VALUES ({i});\n")
        
        f.write(f"\nINSERT INTO ORDRE VALUES (1, TO_DATE('2010-01-15','YYYY-MM-DD'));\n")
        
        for i in range(2, NUM_CLUBS + 2):
            f.write(f"INSERT INTO CLUB VALUES ({i}, 'Club {clean(fake.city())}', 1);\n")

        # Entreprises (14-digit SIRET required )
        for i in range(1, 21):
            siret = "".join([str(random.randint(0, 9)) for _ in range(14)])
            f.write(f"INSERT INTO ENTREPRISE VALUES ({i}, '{clean(fake.company())}', '{siret}');\n")
        f.write("\n")

        # 4. TENRAC MEMBERS
        membres = []
        maitres = [] # Track members with Dignity 1 (Maître) for maintenance
        chevaliers = [] # Track members with Grade 4/5 (Chevalier/Dame) for RDV 

        for i in range(1, NUM_MEMBRES + 1):
            org_id = random.randint(1, NUM_CLUBS + 1)
            dignite = random.randint(1, 4)
            grade = random.randint(1, 7)
            
            f.write(
                f"INSERT INTO TENRAC VALUES ("
                f"{org_id}, {i}, '{clean(fake.last_name())}', '{clean(fake.first_name())}', "
                f"'{clean(fake.email())}', '{clean(fake.street_address())}', '{fake.phone_number()[:20]}', "
                f"{random.randint(1, 3)}, {random.randint(1, 3)}, {random.randint(1, 2)}, "
                f"{dignite}, {grade});\n"
            )
            membres.append((org_id, i))
            if dignite == 1: maitres.append((org_id, i))
            if grade in [4, 5]: chevaliers.append((org_id, i))

        # 5. CARDS (RFID PK)
        for i, (org, mid) in enumerate(membres[:300], 1):
            rfid = f"RFID-{org:02d}-{mid:04d}-{random.randint(1000,9999)}"
            f.write(f"INSERT INTO CARTE VALUES ('{rfid}', {org}, {mid}, {random.randint(1, 20)});\n")

        # 6. LOGISTICS
        for i in range(1, 21):
            f.write(f"INSERT INTO ADRESSE_PARTENAIRE VALUES ({i}, '{clean(fake.company())} SECRET', '{clean(fake.address())}');\n")

        # RDV (Requires a Chevalier/Dame )
        for i in range(1, NUM_RDV + 1):
            chev_org, chev_id = random.choice(chevaliers if chevaliers else membres)
            f.write(
                f"INSERT INTO RDV VALUES ({i}, TO_DATE('{fake.date_this_year()}','YYYY-MM-DD'), "
                f"{random.randint(1, 20)}, {random.randint(1, NUM_CLUBS+1)}, {chev_org}, {chev_id});\n"
            )

        # 7. MAINTENANCE & MACHINES
        write_lookup("TYPE_ENTRETIEN", ["Standard", "Approfondi", "Sécurité", "Nettoyage"])
        # Update Type Table with Periodicity (Manual step as it's a new column)
        for i in range(1, 5):
            f.write(f"UPDATE TYPE_ENTRETIEN SET PERIODICITE_JOURS = {i*90} WHERE ID_TYPE_ENTRETIEN = {i};\n")

        for i in range(1, NUM_MACHINES + 1):
            f.write(f"INSERT INTO MACHINE VALUES ({i}, 'Machine {i}', {random.randint(1, NUM_CLUBS+1)});\n")
            
            # Maintenance Certificate (Must be signed by a Maître )
            m_org, m_id = random.choice(maitres if maitres else membres)
            cert_id = f"CERT-2026-{i:03d}"
            f.write(
                f"INSERT INTO CERTIFICATION_ENTRETIEN VALUES "
                f"('{cert_id}', TO_DATE('2026-01-10','YYYY-MM-DD'), {i}, {random.randint(1,4)}, {m_org}, {m_id});\n"
            )
            # Register history
            f.write(f"INSERT INTO REGISTRE VALUES ({m_org}, '{cert_id}');\n")

        # 8. FOOD LOGIC (Ingredients for Sauces)
        ingredients = ["Beurre", "Farine", "Lait", "Tenders", "Raclette", "Sel", "Poivre", "Ail", "Oignon", "Carotte"]
        for i, name in enumerate(ingredients, 1):
            is_legume = "TRUE" if i > 8 else "FALSE" # Simple flag for vegetables 
            f.write(f"INSERT INTO INGREDIENT VALUES ({i}, '{name}', {is_legume});\n")

        sauces = ["Béchamel", "Sauce Blanche", "Moutarde", "Ketchup"]
        for i, name in enumerate(sauces, 1):
            f.write(f"INSERT INTO SAUCE VALUES ({i}, '{name}');\n")
        
        # LINK: Béchamel (ID 1) = Beurre (1), Farine (2), Lait (3)
        bechamel_ings = [1, 2, 3]
        for ing_id in bechamel_ings:
            f.write(f"INSERT INTO CONSTITUE VALUES (1, {ing_id});\n")

        # 9. PLATS & ACCOMPAGNE
        for i in range(1, NUM_PLATS + 1):
            f.write(f"INSERT INTO PLAT VALUES ({i}, 'Plat Tenrac {i}');\n")
            f.write(f"INSERT INTO ACCOMPAGNE VALUES ({i}, {random.randint(1, 4)});\n")
            f.write(f"INSERT INTO COMPOSE VALUES ({i}, {random.randint(4, 5)});\n") # Tenders or Raclette

        # 10. DIETARY LINKS
        for i in range(1, 51): # 50 random member allergies
            org, mid = random.choice(membres)
            f.write(f"INSERT INTO ALLERGIQUE_A_ VALUES ({org}, {mid}, {random.randint(1, 5)});\n")

        f.write("\nCOMMIT;\n")

    print(f"File '{OUTPUT_FILE}' created with project-specific logic.")

if __name__ == "__main__":
    generate_data()