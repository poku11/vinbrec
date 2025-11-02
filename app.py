# app.py
# Assistant Revente Vinted — version avec accès payant manuel (25,99 €/mois)
# Copie-colle ce fichier dans ton repo GitHub, puis déploie sur Streamlit Cloud.

import streamlit as st
import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
from urllib.parse import urljoin, quote_plus

# -------------------- CONFIG --------------------
PRICE_TEXT = "25,99 €/mois"
MAX_CODES = 30  # nombre maximal de codes gérables (affichage seulement, gestion manuelle)
# Exemple de codes autorisés : remplace / ajoute les codes après paiement manuel
AUTHORIZED_CODES = {
    "azertylolo123@"  # exemple de code
}

# Lien PayPal / paiement — remplace par ton lien réel PayPal.me ou boutique
paypal_link = "https://www.paypal.com/paypalme/VOTRECOMPTE/25.99"

# HEADERS pour requests
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0 Safari/537.36'
}

# -------------------- HELPERS / SCRAPING --------------------
@st.cache_data(ttl=600)
def search_vinted(query: str, max_pages: int = 2, pause: float = 1.0):
    """Scrape basic listing data from Vinted.fr for a given query."""
    results = []
    encoded = quote_plus(query)

    for page in range(1, max_pages + 1):
        url = f"https://www.vinted.fr/catalog?search_text={encoded}&page={page}"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=10)
        except requests.RequestException:
            continue

        if resp.status_code != 200:
            continue

        soup = BeautifulSoup(resp.text, "html.parser")
        items = soup.select(".feed-grid__item") or soup.select(".catalog-item") or soup.select(".tile") or []

        for item in items:
            title_tag = item.select_one(".feed-grid__item-title") or item.select_one(".title") or item.select_one("h3")
            price_tag = item.select_one(".feed-grid__item-price") or item.select_one(".price") or item.select_one("span[data-testid='price']")
            link_tag = item.find('a', href=True)

            if not (title_tag and price_tag and link_tag):
                continue

            title = title_tag.get_text().strip()
            price_text = price_tag.get_text().replace("€", "").replace('\u20ac', '').replace(',', '.').strip()
            cleaned = ''.join(ch for ch in price_text if (ch.isdigit() or ch == '.'))
            try:
                price = float(cleaned) if cleaned else None
            except Exception:
                price = None

            if price is None:
                continue

            link = urljoin("https://www.vinted.fr", link_tag['href'])
            results.append({'title': title, 'price': price, 'link': link})

        time.sleep(pause)

    return results

def analyze_prices(items):
    if not items:
        return None
    prices = [it['price'] for it in items if isinstance(it.get('price'), (int, float))]
    if not prices:
        return None
    return {
        'avg_price': sum(prices) / len(prices),
        'max_price': max(prices),
        'min_price': min(prices),
        'count': len(prices)
    }

def estimate_profit(item_price: float, multiplier: float = 2.0):
    return item_price * (multiplier - 1)

def check_niche_saturation(count: int):
    if count < 10:
        return "Peu saturée"
    elif count < 30:
        return "Moyennement saturée"
    else:
        return "Très saturée"

def generate_description_from_photo(photo_name: str):
    return f"Belle pièce ({photo_name}) en excellent état — taille standard. À vérifier avant mise en vente."

# -------------------- STREAMLIT UI --------------------
st.set_page_config(page_title="Assistant Revente Vinted", layout="wide")

# --- Accueil / info accès payant ---
st.title("Assistant Revente Vinted — Accès restreint")

col_top_left, col_top_right = st.columns([3, 1])

with col_top_left:
    st.markdown(
        "Bienvenue — cet outil analyse les annonces Vinted pour t'aider à revendre.\n\n"
        f"**Accès payant : {PRICE_TEXT}**. Après paiement, tu recevras un code d'accès unique.\n\n"
        "Procédure (manuelle) :\n"
        "1. Clique sur le lien de paiement ci-dessous.  \n"
        "2. Après paiement, contacte le vendeur / l'admin pour recevoir ton **code d'accès**.  \n"
        "3. Entre ton code dans le champ ci-dessous pour accéder à l'application."
    )
    st.markdown(f"[💳 Payer {PRICE_TEXT} via PayPal]({paypal_link})")

with col_top_right:
    st.info(f"Codes créés : {len(AUTHORIZED_CODES)} / {MAX_CODES}\n\n"
            f"Exemples de codes (ne publie pas les vrais codes !)")

st.markdown("---")

# --- Champ pour entrer le code d'accès ---
access_code_input = st.text_input("Entrez le code d'accès fourni après paiement :", type="password")

if access_code_input.strip() == "":
    st.warning("Entrez votre code d'accès pour continuer, ou procédez au paiement.")
    st.stop()

if access_code_input not in AUTHORIZED_CODES:
    st.error("⛔ Accès refusé — code inconnu. Après paiement, contacte l'admin pour recevoir le code.")
    st.stop()

# Si on arrive ici, l'utilisateur est autorisé
st.success("✅ Accès accepté — bienvenue !")

# -------------------- Application principale --------------------
st.write("")  # petit espace
st.title("Assistant Revente Vinted — Outils")

col1, col2 = st.columns([2, 1])
with col1:
    query = st.text_input("Marque ou catégorie (ex: 'nike', 'veste en cuir')")
    max_pages = st.slider("Nombre de pages à scrapper", min_value=1, max_value=5, value=2)
    pause = st.slider("Pause entre pages (secondes)", min_value=0.5, max_value=5.0, value=1.0, step=0.5)
    photo = st.file_uploader("Photo de l'article (optionnel)", type=['png', 'jpg', 'jpeg'])
    multiplier = st.selectbox("Calcul du profit — multiplier le prix par :", options=[2, 2.5, 3], index=0)
    run = st.button("Lancer la recherche")

with col2:
    st.write("### Aide rapide")
    st.write("- Entrez une marque ou une courte description de l'article.")
    st.write("- Commencez par 1 ou 2 pages, augmentez si besoin.")
    st.write("- Ajoutez une photo pour générer une description automatique.")

if run:
    if not query:
        st.error("Veuillez entrer une marque ou une catégorie.")
    else:
        try:
            with st.spinner("Recherche en cours sur Vinted..."):
                items = search_vinted(query, max_pages=max_pages, pause=pause)
        except Exception as e:
            st.error(f"Erreur lors de la recherche : {e}")
            items = []

        if not items:
            st.warning("Aucun produit trouvé ou impossible de récupérer les pages. Essaye moins de pages ou vérifie la connexion.")
        else:
            analysis = analyze_prices(items)
            if not analysis:
                st.warning("Impossible d'analyser les prix (format inattendu).")
            else:
                saturation = check_niche_saturation(analysis['count'])
                st.subheader(f"Analyse de la niche '{query}'")
                st.metric("Produits analysés", value=analysis['count'])
                st.write(f"- Saturation: **{saturation}**")
                st.write(f"- Prix moyen: **{analysis['avg_price']:.2f} €** (min {analysis['min_price']:.2f} €, max {analysis['max_price']:.2f} €)")

            try:
                df = pd.DataFrame(items)
            except Exception:
                df = pd.DataFrame(columns=['title', 'price', 'link'])

            if not df.empty:
                df[f'Profit x{int(multiplier)}'] = df['price'].apply(lambda x: estimate_profit(x, multiplier))
                df['Profit x2'] = df['price'].apply(lambda x: estimate_profit(x, 2))
                df['Profit x3'] = df['price'].apply(lambda x: estimate_profit(x, 3))

                st.write("### Produits")
                st.dataframe(df)

                csv_bytes = df.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="Télécharger les produits en CSV",
                    data=csv_bytes,
                    file_name='vinted_products.csv',
                    mime='text/csv'
                )
            else:
                st.info("Pas de produits valides à afficher.")

            if photo:
                st.subheader("Description automatique gratuite")
                description = generate_description_from_photo(photo.name)
                st.write(description)

            st.success(f"Terminé — {len(items)} produits récupérés.")

st.markdown("---")
st.markdown(
    "**Remarques :**\n"
    "- Ce script utilise du scraping simple. Si Vinted change sa structure HTML, les sélecteurs peuvent ne plus fonctionner.\n"
    "- Pour un usage fréquent ou commercial, privilégie une API officielle et respecte les conditions d'utilisation.\n"
)
