"""Per-member UI localization for PolyLizard.

Discord's interaction locale is preferred. English is the fallback for
unsupported or unavailable locales.
"""

import re

SUPPORTED_UI_LANGUAGES = {"en", "ru", "de", "fr", "it", "nl", "es", "pt"}


def get_user_language(interaction) -> str:
    locale = getattr(interaction, "locale", None)
    value = getattr(locale, "value", locale)
    if not value:
        return "en"
    language = re.split(r"[-_]", str(value).lower(), maxsplit=1)[0]
    return language if language in SUPPORTED_UI_LANGUAGES else "en"


UI_TEXT = {
    "balance": {
        "en": "Balance", "ru": "Баланс", "de": "Guthaben", "fr": "Solde",
        "it": "Saldo", "nl": "Saldo", "es": "Saldo", "pt": "Saldo",
    },
    "choose_section": {
        "en": "Choose a section using the buttons below.",
        "ru": "Выбери раздел кнопками ниже.",
        "de": "Wähle unten einen Bereich aus.",
        "fr": "Choisis une section avec les boutons ci-dessous.",
        "it": "Scegli una sezione con i pulsanti qui sotto.",
        "nl": "Kies hieronder een onderdeel met de knoppen.",
        "es": "Elige una sección con los botones de abajo.",
        "pt": "Escolha uma seção usando os botões abaixo.",
    },
    "shop": {
        "en": "Shop", "ru": "Магазин", "de": "Shop", "fr": "Boutique",
        "it": "Negozio", "nl": "Winkel", "es": "Tienda", "pt": "Loja",
    },
    "collection": {
        "en": "Gecko Collection", "ru": "Коллекция гекконов",
        "de": "Gecko-Sammlung", "fr": "Collection de geckos",
        "it": "Collezione di gechi", "nl": "Geckoverzameling",
        "es": "Colección de geckos", "pt": "Coleção de lagartixas",
    },
    "achievements": {
        "en": "Achievements", "ru": "Достижения", "de": "Erfolge",
        "fr": "Succès", "it": "Obiettivi", "nl": "Prestaties",
        "es": "Logros", "pt": "Conquistas",
    },
    "home": {
        "en": "Home", "ru": "Главное меню", "de": "Hauptmenü",
        "fr": "Menu principal", "it": "Menu principale",
        "nl": "Hoofdmenu", "es": "Menú principal", "pt": "Menu principal",
    },
    "shop_intro": {
        "en": "Choose a category below:", "ru": "Выбери категорию в меню ниже:",
        "de": "Wähle unten eine Kategorie:", "fr": "Choisis une catégorie ci-dessous :",
        "it": "Scegli una categoria qui sotto:", "nl": "Kies hieronder een categorie:",
        "es": "Elige una categoría abajo:", "pt": "Escolha uma categoria abaixo:",
    },
    "accessories": {
        "en": "Accessories", "ru": "Аксессуары", "de": "Accessoires",
        "fr": "Accessoires", "it": "Accessori", "nl": "Accessoires",
        "es": "Accesorios", "pt": "Acessórios",
    },
    "appearance": {
        "en": "Appearance", "ru": "Внешний вид", "de": "Aussehen",
        "fr": "Apparence", "it": "Aspetto", "nl": "Uiterlijk",
        "es": "Apariencia", "pt": "Aparência",
    },
    "home_items": {
        "en": "Homes & beds", "ru": "Домики и лежанки", "de": "Häuser & Betten",
        "fr": "Maisons et paniers", "it": "Case e cucce", "nl": "Huisjes en manden",
        "es": "Casitas y camas", "pt": "Casas e caminhas",
    },
    "toys": {
        "en": "Toys", "ru": "Игрушки", "de": "Spielzeug", "fr": "Jouets",
        "it": "Giocattoli", "nl": "Speelgoed", "es": "Juguetes", "pt": "Brinquedos",
    },
    "special": {
        "en": "Special items", "ru": "Особые предметы", "de": "Besondere Gegenstände",
        "fr": "Objets spéciaux", "it": "Oggetti speciali", "nl": "Speciale voorwerpen",
        "es": "Objetos especiales", "pt": "Itens especiais",
    },
    "accessories_desc": {
        "en": "Decorations and accessories for your virtual pet.",
        "ru": "Украшения и аксессуары для виртуальной кошки.",
        "de": "Dekorationen und Accessoires für dein virtuelles Haustier.",
        "fr": "Décorations et accessoires pour ton animal virtuel.",
        "it": "Decorazioni e accessori per il tuo animale virtuale.",
        "nl": "Versieringen en accessoires voor je virtuele huisdier.",
        "es": "Decoraciones y accesorios para tu mascota virtual.",
        "pt": "Decorações e acessórios para seu animal virtual.",
    },
    "appearance_desc": {
        "en": "Fur color and length.", "ru": "Цвет шерсти и её длина.",
        "de": "Fellfarbe und -länge.", "fr": "Couleur et longueur du pelage.",
        "it": "Colore e lunghezza del pelo.", "nl": "Vachtkleur en -lengte.",
        "es": "Color y longitud del pelaje.", "pt": "Cor e comprimento do pelo.",
    },
    "home_desc": {
        "en": "Houses, beds and cozy places.", "ru": "Домики, лежанки и уютные места.",
        "de": "Häuser, Betten und gemütliche Plätze.", "fr": "Maisons, paniers et endroits douillets.",
        "it": "Case, cucce e angoli accoglienti.", "nl": "Huisjes, manden en knusse plekjes.",
        "es": "Casitas, camas y rincones acogedores.", "pt": "Casas, caminhas e lugares aconchegantes.",
    },
    "toys_desc": {
        "en": "Toys and items to interact with your pet.",
        "ru": "Игрушки и предметы для взаимодействия с питомцем.",
        "de": "Spielzeug und Dinge zur Beschäftigung deines Haustiers.",
        "fr": "Jouets et objets pour interagir avec ton animal.",
        "it": "Giochi e oggetti per interagire con il tuo animale.",
        "nl": "Speelgoed en spullen om met je huisdier te spelen.",
        "es": "Juguetes y objetos para interactuar con tu mascota.",
        "pt": "Brinquedos e itens para interagir com seu animal.",
    },
    "special_desc": {
        "en": "Rare and themed items.", "ru": "Редкие и тематические предметы.",
        "de": "Seltene und thematische Gegenstände.", "fr": "Objets rares et thématiques.",
        "it": "Oggetti rari e a tema.", "nl": "Zeldzame en thematische voorwerpen.",
        "es": "Objetos raros y temáticos.", "pt": "Itens raros e temáticos.",
    },
    "catalog_pending": {
        "en": "The catalog and prices are not ready yet. Purchases do not spend Catnip.",
        "ru": "Каталог и цены ещё не утверждены. Покупки пока не списывают Catnip.",
        "de": "Katalog und Preise stehen noch nicht fest. Käufe geben noch kein Catnip aus.",
        "fr": "Le catalogue et les prix ne sont pas encore prêts. Aucun Catnip n'est dépensé.",
        "it": "Catalogo e prezzi non sono ancora pronti. Gli acquisti non consumano Catnip.",
        "nl": "De catalogus en prijzen zijn nog niet klaar. Aankopen kosten nog geen Catnip.",
        "es": "El catálogo y los precios aún no están listos. Las compras no gastan Catnip.",
        "pt": "O catálogo e os preços ainda não estão prontos. Compras não gastam Catnip.",
    },
    "total_caught": {
        "en": "Total caught", "ru": "Всего поймано", "de": "Insgesamt gefangen",
        "fr": "Total capturé", "it": "Totale catturato", "nl": "Totaal gevangen",
        "es": "Total capturado", "pt": "Total capturado",
    },
    "species": {
        "en": "Species", "ru": "Видов", "de": "Arten", "fr": "Espèces",
        "it": "Specie", "nl": "Soorten", "es": "Especies", "pt": "Espécies",
    },
    "in_collection": {
        "en": "In collection", "ru": "В коллекции", "de": "In der Sammlung",
        "fr": "Dans la collection", "it": "Nella collezione", "nl": "In verzameling",
        "es": "En la colección", "pt": "Na coleção",
    },
    "catch_reward": {
        "en": "Catch reward", "ru": "Награда за поимку", "de": "Fangbelohnung",
        "fr": "Récompense de capture", "it": "Ricompensa cattura",
        "nl": "Vangstbeloning", "es": "Recompensa de captura", "pt": "Recompensa de captura",
    },
    "collection_empty": {
        "en": "Your collection is empty. Go on a hunt!",
        "ru": "Коллекция пока пуста. Отправляйся на охоту!",
        "de": "Deine Sammlung ist leer. Geh auf die Jagd!",
        "fr": "Ta collection est vide. Pars à la chasse !",
        "it": "La tua collezione è vuota. Vai a caccia!",
        "nl": "Je verzameling is leeg. Ga op jacht!",
        "es": "Tu colección está vacía. ¡Sal de caza!",
        "pt": "Sua coleção está vazia. Vá caçar!",
    },
    "unlocked_count": {
        "en": "Achievements unlocked", "ru": "Получено достижений",
        "de": "Erfolge freigeschaltet", "fr": "Succès débloqués",
        "it": "Obiettivi sbloccati", "nl": "Prestaties ontgrendeld",
        "es": "Logros desbloqueados", "pt": "Conquistas desbloqueadas",
    },
    "your_rewards": {
        "en": "Your rewards", "ru": "Твои награды", "de": "Deine Belohnungen",
        "fr": "Tes récompenses", "it": "Le tue ricompense", "nl": "Jouw beloningen",
        "es": "Tus recompensas", "pt": "Suas recompensas",
    },
    "no_achievements": {
        "en": "No achievements yet", "ru": "Пока нет достижений",
        "de": "Noch keine Erfolge", "fr": "Pas encore de succès",
        "it": "Nessun obiettivo ancora", "nl": "Nog geen prestaties",
        "es": "Aún no hay logros", "pt": "Ainda não há conquistas",
    },
    "achievement_hint": {
        "en": "Catch geckos and grow your collection to earn rewards.",
        "ru": "Лови гекконов и развивай коллекцию, чтобы получать награды.",
        "de": "Fange Geckos und erweitere deine Sammlung, um Belohnungen zu erhalten.",
        "fr": "Attrape des geckos et agrandis ta collection pour gagner des récompenses.",
        "it": "Cattura gechi e amplia la collezione per ottenere ricompense.",
        "nl": "Vang gekko's en breid je verzameling uit om beloningen te verdienen.",
        "es": "Atrapa geckos y amplía tu colección para conseguir recompensas.",
        "pt": "Capture lagartixas e amplie sua coleção para ganhar recompensas.",
    },
}


def ui_text(interaction, key: str) -> str:
    language = get_user_language(interaction)
    translations = UI_TEXT.get(key, {})
    return translations.get(language) or translations.get("en") or key
